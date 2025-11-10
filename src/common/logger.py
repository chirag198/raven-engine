"""Logging configuration for the RAVEN system."""

import logging
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path


class Logger:
    """Centralized logging configuration with file and console output."""

    _loggers = {}
    _file_handler = None
    _console_handler = None
    _log_file_path = None

    @classmethod
    def setup_logging(
        cls,
        log_level: str = "INFO",
        log_file: str | None = None,
        log_dir: str | None = None,
    ) -> None:
        """Set up logging configuration with file and console handlers.

        Args:
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_file: Custom log file name (defaults to 'code_modernizer.log')
            log_dir: Custom log directory (defaults to 'logs' in project root)
        """
        # Set up log directory and file
        if log_dir is None:
            # Default to logs directory in project root
            project_root = Path(__file__).parent.parent.parent
            log_dir = project_root / "logs"  # type: ignore
        else:
            log_dir = Path(log_dir)  # type: ignore

        log_dir.mkdir(exist_ok=True)  # type: ignore

        if log_file is None:
            # Generate log file name with IST date
            # IST is UTC+5:30
            utc_now = datetime.now(UTC)
            ist_offset = timedelta(hours=5, minutes=30)
            ist_now = utc_now + ist_offset
            date_str = ist_now.strftime("%Y-%m-%d")
            log_file = f"code_modernizer_{date_str}.log"

        cls._log_file_path = log_dir / log_file  # type: ignore

        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, log_level.upper()))

        # Clear existing handlers
        root_logger.handlers.clear()

        # Create formatters
        detailed_formatter = logging.Formatter(
            fmt=(
                "%(asctime)s - %(name)s - %(levelname)s - "
                "%(funcName)s:%(lineno)d - %(message)s"
            ),
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        console_formatter = logging.Formatter(
            fmt="%(levelname)s - %(name)s - %(message)s"
        )

        # File handler
        cls._file_handler = logging.FileHandler(
            cls._log_file_path, mode="a", encoding="utf-8"
        )
        cls._file_handler.setLevel(logging.DEBUG)
        cls._file_handler.setFormatter(detailed_formatter)

        # Console handler
        cls._console_handler = logging.StreamHandler(sys.stdout)
        cls._console_handler.setLevel(getattr(logging, log_level.upper()))
        cls._console_handler.setFormatter(console_formatter)

        # Add handlers to root logger
        root_logger.addHandler(cls._file_handler)
        root_logger.addHandler(cls._console_handler)

    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """Get a logger instance for the given name.

        Args:
            name: Logger name (typically __name__ from the calling module)

        Returns:
            Logger instance configured with file and console output
        """
        if name not in cls._loggers:
            logger = logging.getLogger(name)
            cls._loggers[name] = logger

        return cls._loggers[name]

    @classmethod
    def set_log_level(cls, level: str) -> None:
        """Change the logging level for console output.

        Args:
            level: New logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        if cls._console_handler:
            cls._console_handler.setLevel(getattr(logging, level.upper()))

    @classmethod
    def get_log_file_path(cls) -> Path | None:
        """Get the current log file path.

        Returns:
            Path to the log file or None if logging not set up
        """
        return cls._log_file_path

    @classmethod
    def close_handlers(cls) -> None:
        """Close and cleanup logging handlers."""
        if cls._file_handler:
            cls._file_handler.close()
        if cls._console_handler:
            cls._console_handler.close()


# Convenience function for quick setup
def setup_logging(log_level: str = "INFO", log_file: str | None = None) -> None:
    """Quick setup function for logging configuration."""
    Logger.setup_logging(log_level=log_level, log_file=log_file)


# Convenience function to get logger
def get_logger(name: str) -> logging.Logger:
    """Get a logger instance."""
    return Logger.get_logger(name)
