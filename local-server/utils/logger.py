"""
Logging configuration for Context Studio.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from config import Settings

try:
    # Try to import from config if available
    from config import get_settings
except ImportError:
    # Fallback: use an empty settings-like object with defaults
    class _DefaultLogLevel:
        value = "INFO"

    class _DefaultSettings:
        class Logging:
            log_level = _DefaultLogLevel()
            max_bytes = 10485760  # 10MB
            backup_count = 5

        logging = Logging()

    def get_settings() -> "Settings":
        return _DefaultSettings()  # type: ignore[return-value]


_file_handler: logging.Handler | None = None
_otlp_handler: Optional[logging.Handler] = None
_handler_init_attempted = False
# Where the log file goes; None means the logs/ folder beside the source
_log_dir: Path | None = None


def set_log_dir(log_dir: Path) -> None:
    """
    Write the log file to this folder instead of the logs/ folder beside the source.

    A signed app bundle can't be written to, so the desktop entry point sets the
    user's log folder. Call it before the first logger is created: the file
    handler is made once and is shared by every logger.

    Raises:
        RuntimeError: A logger has already made the file handler
    """
    global _log_dir
    if _handler_init_attempted:
        raise RuntimeError("set_log_dir must be called before the first logger is created")
    _log_dir = Path(log_dir)


def _get_handler() -> logging.Handler:
    """
    Initialize and return a shared handler for all loggers.

    The handler is created once on first call. If file handler setup fails,
    falls back to stderr handler.

    Returns:
        A logging.Handler instance (either RotatingFileHandler or StreamHandler)
    """
    global _file_handler, _handler_init_attempted
    if _handler_init_attempted:
        # _file_handler is guaranteed to be non-None after initialization
        assert _file_handler is not None
        return _file_handler

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    try:
        settings = get_settings()
        logging_config = settings.logging

        log_level = getattr(logging, logging_config.log_level.value)

        log_dir = _log_dir or Path(__file__).parent.parent / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        log_file = log_dir / "context_studio.log"

        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=logging_config.max_bytes,
            backupCount=logging_config.backup_count,
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)

        _file_handler = file_handler
    except Exception as e:
        # If any error occurs during file handler setup, fall back to stderr.
        # This handles OSError (e.g., read-only filesystem), configuration errors,
        # or any other unexpected failures.
        print(f"Warning: Could not set up file logging: {e}", file=sys.stderr)
        fallback_handler = logging.StreamHandler(sys.stderr)
        fallback_handler.setFormatter(formatter)
        fallback_handler.setLevel(logging.INFO)
        _file_handler = fallback_handler
    finally:
        _handler_init_attempted = True

    return _file_handler


def register_otlp_handler(handler: logging.Handler) -> None:
    """
    Register an OTLP log handler for all loggers.

    This function is called from app.py lifespan after telemetry setup.
    Attaches the handler to the root logger; all child loggers inherit it via propagation.

    Args:
        handler: The OTLP log handler to register
    """
    global _otlp_handler
    _otlp_handler = handler

    # Attach to root logger so all loggers inherit it via propagation
    root_logger = logging.getLogger()
    if handler not in root_logger.handlers:
        root_logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """
    Get a configured logger instance.

    Logger handlers are initialized lazily on first use to avoid
    filesystem access during test collection. OTLP handler is registered
    separately via register_otlp_handler() and inherited via propagation.

    Args:
        name: The name of the logger, typically __name__

    Returns:
        A configured logging.Logger instance with file handler attached
    """
    logger = logging.getLogger(name)

    # Attach file handler if logger doesn't already have one
    if not logger.handlers:
        handler = _get_handler()
        if handler:
            logger.addHandler(handler)
            logger.setLevel(handler.level)

    return logger
