"""JSON-lines diagnostics and timing with preserved function metadata."""
from functools import wraps
import json
import logging
from time import perf_counter


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({"level": record.levelname, "event": record.msg,
                           **getattr(record, "details", {})}, ensure_ascii=False)


def timed(func):
    @wraps(func)
    def measured(*args, **kwargs):
        start = perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            kwargs["logger"].info("elapsed", extra={"details": {
                "function": func.__name__, "seconds": perf_counter() - start}})
    return measured
