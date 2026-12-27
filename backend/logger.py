import logging
import os
import threading
import time
from collections import deque
from logging.handlers import RotatingFileHandler

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOGS_DIR, "smartstream.log")

os.makedirs(LOGS_DIR, exist_ok=True)

_lock = threading.Lock()
_buffer: deque[dict] = deque(maxlen=600)
_seq = 0

_file_logger = logging.getLogger("smartstream")
_file_logger.setLevel(logging.INFO)
_file_logger.propagate = False

if not _file_logger.handlers:
    handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    handler.setFormatter(formatter)
    _file_logger.addHandler(handler)


def log_event(category: str, message: str, level: str = "INFO", details: dict | None = None):
    global _seq
    lvl = level.upper()
    cat = category.upper()
    ts = time.time()
    time_str = time.strftime("%H:%M:%S", time.localtime(ts))

    detail_str = ""
    if details:
        parts = [f"{k}={v}" for k, v in details.items() if v is not None]
        if parts:
            detail_str = " | " + ", ".join(parts)

    line = f"[{cat}] {message}{detail_str}"

    with _lock:
        _seq += 1
        entry = {
            "id": _seq,
            "timestamp": ts,
            "time": time_str,
            "level": lvl,
            "category": cat,
            "message": message,
            "details": details or {},
        }
        _buffer.append(entry)

    if lvl == "ERROR":
        _file_logger.error(line)
    elif lvl == "WARN":
        _file_logger.warning(line)
    else:
        _file_logger.info(line)


def get_logs(limit: int = 200, category: str = "") -> list[dict]:
    cat = category.strip().upper()
    with _lock:
        items = list(_buffer)
    if cat and cat != "ALL":
        items = [x for x in items if x["category"] == cat]
    return items[-limit:]


def clear_logs():
    with _lock:
        _buffer.clear()
    log_event("SYSTEM", "Буфер логов очищен")
