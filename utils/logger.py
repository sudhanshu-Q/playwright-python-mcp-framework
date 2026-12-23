import logging
import re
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
        test_name: str | None = None,
    ) -> logging.Logger:
        log_root = Path(log_dir)
        log_root.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        logger = logging.getLogger("playwright_framework")
        logger.setLevel(cls.get_level(level))
        logger.propagate = False

        if logger.handlers and test_name is None:
            return logger

        if test_name is not None:
            for handler in logger.handlers[:]:
                logger.removeHandler(handler)
                handler.close()

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        if console:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)

        if test_name:
            safe_test_name = re.sub(r"[^A-Za-z0-9_.-]+", "-", test_name).strip("-.")
            safe_test_name = safe_test_name or "test"
            log_file_name = f"{safe_test_name}-{timestamp}.log"
        else:
            log_file_name = f"framework-{timestamp}.log"

        file_handler = logging.FileHandler(
            log_root / log_file_name,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        return logger

    @staticmethod
    def get_logger() -> logging.Logger:
        return logging.getLogger("playwright_framework")
