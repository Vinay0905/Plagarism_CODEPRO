"""
Logging configuration for the plagiarism detector.

Provides a centralized logging system with both file and console handlers.
"""

import logging
import sys
from pathlib import Path
from typing import Optional


# Default log configuration
DEFAULT_LOG_FILE = "plagiarism.log"
DEFAULT_LOG_LEVEL = logging.INFO
DEFAULT_LOG_FORMAT = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(
    log_file: str = DEFAULT_LOG_FILE,
    log_level: int = DEFAULT_LOG_LEVEL,
    log_format: str = DEFAULT_LOG_FORMAT,
    date_format: str = DEFAULT_DATE_FORMAT,
    console_output: bool = True,
) -> None:
    """
    Configure the root logger with file and console handlers.
    
    This should be called once at the start of the application.
    
    Args:
        log_file: Path to the log file (default: "plagiarism.log")
        log_level: Logging level (default: logging.INFO)
        log_format: Format string for log messages
        date_format: Format string for timestamps
        console_output: Whether to also log to console (default: True)
    """
    # Create formatter
    formatter = logging.Formatter(log_format, datefmt=date_format)
    
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove existing handlers to avoid duplicates
    root_logger.handlers.clear()
    
    # File handler
    file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # Console handler (optional)
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    # Log the setup
    root_logger.info("=" * 80)
    root_logger.info("Logging system initialized")
    root_logger.info(f"Log file: {log_file}")
    root_logger.info(f"Log level: {logging.getLevelName(log_level)}")
    root_logger.info("=" * 80)


def get_logger(name: str = "plagiarism_detector") -> logging.Logger:
    """
    Get a logger instance with the specified name.
    
    Args:
        name: Name for the logger (typically __name__ or a module name)
    
    Returns:
        Configured logger instance
    
    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("Processing submission...")
    """
    return logging.getLogger(name)


def set_log_level(level: int) -> None:
    """
    Change the log level for all handlers.
    
    Args:
        level: New log level (e.g., logging.DEBUG, logging.INFO)
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    for handler in root_logger.handlers:
        handler.setLevel(level)
    
    root_logger.info(f"Log level changed to: {logging.getLevelName(level)}")


def log_progress(logger: logging.Logger, current: int, total: int, prefix: str = "Progress") -> None:
    """
    Log progress information.
    
    Args:
        logger: Logger instance
        current: Current item number
        total: Total number of items
        prefix: Prefix for the log message
    """
    percentage = (current / total * 100) if total > 0 else 0
    logger.info(f"{prefix}: {current}/{total} ({percentage:.1f}%)")


# Example usage
if __name__ == "__main__":
    # Setup logging
    setup_logging(log_file="test_plagiarism.log")
    
    # Get logger
    logger = get_logger("test_module")
    
    # Test logging at different levels
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    
    # Test progress logging
    for i in range(1, 6):
        log_progress(logger, i, 5, "Processing")
    
    print(f"\nCheck 'test_plagiarism.log' for output!")
