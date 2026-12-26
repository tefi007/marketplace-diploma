"""Настройка логирования для скриптов загрузки.

Логи пишутся и в консоль, и в файл logs/pipeline.log — по ним можно
смотреть, что произошло при ежедневных автоматических запусках.
"""

import logging
import os

LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:  # настройка уже применена
        return logger

    logger.setLevel(logging.INFO)
    fmt = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S")

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    logger.addHandler(console)

    os.makedirs(LOG_DIR, exist_ok=True)
    file_handler = logging.FileHandler(
        os.path.join(LOG_DIR, "pipeline.log"), encoding="utf-8")
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    return logger
