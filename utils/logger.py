import logging
from datetime import datetime
from pathlib import Path


class FrameworkLogger:
    """Creates a reusable named logger with console and file output."""

    @staticmethod
    def get_level(level_name: str) -> int:
        return getattr(logging, level_name.upper(), logging.INFO)

    @classmethod
    def configure(
        cls,
        log_dir: str | Path,
        level: str = "INFO",
        console: bool = True,
    ) -> logging.Logger:
        log_root = Path(log_dir)
        log_root.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        logger = logging.getLogger("playwright_framework")
        logger.setLevel(cls.get_level(level))
        logger.propagate = False

        if logger.handlers:
            return logger

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        if console:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)

        file_handler = logging.FileHandler(
            log_root / f"framework-{timestamp}.log",
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        return logger

    @staticmethod
    def get_logger() -> logging.Logger:
        return logging.getLogger("playwright_framework")
