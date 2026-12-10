import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.logging import configure_logging
from app.routers import comments, labels, projects, tasks, users

configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("API started")
    yield
    logger.info("API stopped")


app = FastAPI(title="Team Tasks API", lifespan=lifespan)

app.include_router(users.router)
app.include_router(projects.router)
app.include_router(labels.router)
app.include_router(tasks.router)
app.include_router(comments.router)


@app.middleware("http")
async def log_request(request: Request, call_next):
    response = await call_next(request)
    logger.info("HTTP %s %s %s", request.method, request.url.path, response.status_code)
    return response


MESSAGES = {
    "23505": "Запись с таким уникальным значением уже существует",
    "23503": "Нарушена связь между записями: указанная запись не существует "
    "или на неё ссылаются другие записи",
}


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    code = getattr(exc.orig, "sqlstate", None)
    logger.warning(
        "Database constraint violation on %s %s: %s",
        request.method,
        request.url.path,
        code,
    )
    detail = MESSAGES.get(code, "Нарушено ограничение целостности данных")
    return JSONResponse(status_code=409, content={"detail": detail})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    logger.error(
        "Unhandled error on %s %s",
        request.method,
        request.url.path,
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health(db: Session = Depends(get_db)):
    logger.debug("Checking database health")
    try:
        db.execute(select(1))
    except Exception:
        logger.critical("Database unavailable during health check", exc_info=True)
        raise HTTPException(503, "База данных недоступна")
    return {"status": "ok"}
