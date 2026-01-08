"""
Logging configuration using Loguru.
Provides structured logging for the Investment Agent.
"""

import sys
from pathlib import Path
from loguru import logger
from config.settings import settings, get_project_root


def setup_logging():
    """
    Configure loguru logger with file and console output.
    """
    # Remove default handler
    logger.remove()

    # Get log level from settings
    log_level = settings.log_level

    # Console handler with colors
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=log_level,
        colorize=True,
    )

    # File handler for all logs
    log_dir = get_project_root() / "logs"
    log_dir.mkdir(exist_ok=True)

    logger.add(
        log_dir / "investment_agent.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",  # Log everything to file
        rotation="10 MB",  # Rotate after 10MB
        retention="30 days",  # Keep logs for 30 days
        compression="zip",  # Compress rotated logs
    )

    # Error-only handler
    logger.add(
        log_dir / "errors.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}\n{exception}",
        level="ERROR",
        rotation="10 MB",
        retention="90 days",
        compression="zip",
    )

    logger.info(f"Logging initialized at level: {log_level}")
    logger.debug(f"Project root: {get_project_root()}")

    return logger


# Initialize logger when module is imported
setup_logging()


def get_logger(name: str = None):
    """
    Get a logger instance.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Logger instance
    """
    if name:
        return logger.bind(name=name)
    return logger
