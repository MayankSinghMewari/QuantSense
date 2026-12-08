import logging
import os
from logging.handlers import TimedRotatingFileHandler

logger = logging.getLogger("quantsense")
logger.setLevel(logging.INFO)
logger.propagate = False

formatter = logging.Formatter(
    fmt="%(asctime)s | %(levelname)-8s | %(module)s:%(lineno)d | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)


def _add_file_handler() -> None:
    """
    Log to a rotating file when there is somewhere to write one.

    This module used to create "logs/" at import time, which is fine on a
    laptop and fatal on a serverless host: everything outside /tmp is
    read-only there, so the makedirs raised OSError, the import of this
    module failed, and every request died with FUNCTION_INVOCATION_FAILED
    before any route ran. The file is a convenience, not a requirement —
    the stream handler already covers the platforms that collect stdout —
    so a read-only filesystem now just means no file.

    QUANTSENSE_LOG_DIR overrides the location (use /tmp/logs on a host that
    gives you a writable scratch directory).
    """
    log_dir = os.getenv("QUANTSENSE_LOG_DIR", "logs")
    try:
        os.makedirs(log_dir, exist_ok=True)
        handler = TimedRotatingFileHandler(
            filename=os.path.join(log_dir, "quantsense.log"),
            when="midnight",
            interval=1,
            backupCount=30,
            encoding="utf-8"
        )
    except OSError as exc:
        logger.debug(f"File logging disabled ({log_dir} is not writable: {exc})")
        return
    handler.setFormatter(formatter)
    logger.addHandler(handler)


if not logger.handlers:
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    _add_file_handler()

# Silence noisy libraries
logging.getLogger("yfinance").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("pymongo").setLevel(logging.WARNING)
