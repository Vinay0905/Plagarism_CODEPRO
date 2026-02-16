"""
Core package for plagiarism detection.
"""

from .logs import setup_logging, get_logger, set_log_level, log_progress

__all__ = [
    'setup_logging',
    'get_logger',
    'set_log_level',
    'log_progress',
]
