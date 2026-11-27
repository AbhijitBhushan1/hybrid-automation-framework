import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler
httpx_logger = logging.getLogger("httpx")
httpx_logger.setLevel(logging.WARNING)

def get_logger(name:str)->logging.Logger:

    log_directory=Path("logs")
    log_directory.mkdir(parents=True,exist_ok=True)
    logger=logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    if not logger.handlers:
        file_handler=RotatingFileHandler(
            filename=log_directory/"automation.log",
            maxBytes=5*1024*1024,
            backupCount=5,
            encoding="utf-8"
        )
        formatter=logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        console_handler=logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger    
