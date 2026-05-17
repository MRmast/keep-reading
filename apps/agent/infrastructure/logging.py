"""Structured logging setup"""
import logging
import sys


_default_setup_done = False


def setup_logging(level: int = logging.INFO) -> None:
    global _default_setup_done
    if _default_setup_done:
        return
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    _default_setup_done = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
