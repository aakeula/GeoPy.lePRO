"""Local rotating startup diagnostics; never project activities or evidence."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def startup_logger(local_root: Path):
    path = local_root / "logs" / "startup.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.Logger("geopy_lepro.startup")
    handler = RotatingFileHandler(path, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    return logger, path
