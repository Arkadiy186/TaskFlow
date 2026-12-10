import logging

from app.logging import configure_logging


def main() -> None:
    configure_logging("DEBUG")
    logger = logging.getLogger("app.demo")
    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")
    logger.critical("Critical message")


if __name__ == "__main__":
    main()
