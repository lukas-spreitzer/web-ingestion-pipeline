import logging
import sys
from pathlib import Path
from typing import Optional


def setup_logger(
    name: str = "pipeline",
    log_file: Optional[str] = None,
    log_level: str = "INFO"
) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))

    # Prevent duplicate handlers
    if logger.handlers:
        return logger

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


# Global logger instance
logger = None


def get_logger():
    global logger
    if logger is None:
        from .config_loader import config
        log_file = Path(__file__).parent.parent / config.get('log_file', './logs/pipeline.log')
        log_level = config.get('log_level', 'INFO')
        logger = setup_logger(log_file=str(log_file), log_level=log_level)
    return logger
