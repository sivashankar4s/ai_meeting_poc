import json
import logging
from datetime import UTC, datetime

logger = logging.getLogger("interview")


def setup_logging() -> None:
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False


def log(event: str, session_id: object = None, **fields: object) -> None:
    """One JSON line per event. Never pass tokens or keys."""
    record = {"time": datetime.now(UTC).isoformat(), "event": event,
              "session_id": str(session_id) if session_id else None, **fields}
    logger.info(json.dumps(record, default=str))
