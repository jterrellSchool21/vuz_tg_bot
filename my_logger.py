import logging
from logging.handlers import TimedRotatingFileHandler

try:
    import colorlog

    use_colorlog = True
except ImportError:
    use_colorlog = False

LEVEL_NAMES_RU = {
    "DEBUG": "ОТЛАДКА",
    "INFO": "ИНФО",
    "WARNING": "ПРЕДУПРЕЖДЕНИЕ",
    "ERROR": "ОШИБКА",
    "CRITICAL": "КРИТИЧНО",
}


class RussianLevelFormatter(logging.Formatter):
    def format(self, record):
        original_levelname = record.levelname
        record.levelname = LEVEL_NAMES_RU.get(record.levelname, record.levelname)
        s = super().format(record)
        record.levelname = original_levelname
        return s


logger = logging.getLogger("user_flow")
logger.setLevel(logging.INFO)

file_handler = TimedRotatingFileHandler(
    "user_flow.log", when="midnight", backupCount=7, encoding="utf-8"
)
file_formatter = RussianLevelFormatter(
    "%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
)
file_handler.setFormatter(file_formatter)

if use_colorlog:

    class RussianColorFormatter(colorlog.ColoredFormatter):
        def format(self, record):
            original_levelname = record.levelname
            record.levelname = LEVEL_NAMES_RU.get(record.levelname, record.levelname)
            s = super().format(record)
            record.levelname = original_levelname
            return s

    color_formatter = RussianColorFormatter(
        "%(log_color)s%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        log_colors={
            "DEBUG": "cyan",
            "INFO": "green",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "bold_red",
        },
    )
    console_handler = colorlog.StreamHandler()
    console_handler.setFormatter(color_formatter)
else:
    console_handler = logging.StreamHandler()
    console_formatter = RussianLevelFormatter(
        "%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_handler.setFormatter(console_formatter)

if not logger.hasHandlers():
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
