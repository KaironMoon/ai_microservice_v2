import json
import logging
import os
from logging.handlers import TimedRotatingFileHandler
from typing import Optional, Union

from ..settings import FileLoggerSetting
from ..settings.settings import LoggerSettings


class JsonFormatter(logging.Formatter):
    def format(self, record) -> str:
        # 로그 레코드를 JSON 형식으로 변환
        log_message = record.__dict__.copy()
        if "msg" in log_message:
            log_message["message"] = log_message.pop("msg")
        return json.dumps(log_message, default=str, ensure_ascii=False)


class TextFormatter(logging.Formatter):
    def format(self, record) -> str:
        default_attrs = vars(
            logging.LogRecord(None, None, None, None, None, None, None)  # type: ignore
        ).keys()  # type: ignore
        extras = set(record.__dict__.keys()) - set(default_attrs)

        extra_data = {k: v for k, v in record.__dict__.items() if k in extras}
        extra_text = " ".join([f"{k}={v}" for k, v in extra_data.items()])

        record.extra = extra_text

        return super().format(record)


def get_logger(setting: Optional[Union[FileLoggerSetting, str]] = None) -> logging.Logger:
    logger_settings = LoggerSettings()
    if logger_settings.logger.log_name is None and setting is not None:
        if isinstance(setting, str):
            logger = get_console_logger(setting)
            return logger
        else:
            logger = logging.getLogger(setting.log_name)
    else:
        setting = logger_settings.logger
        logger = logging.getLogger(setting.log_name)

    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)
    if setting.log_path:
        os.makedirs(os.path.dirname(setting.log_path), exist_ok=True)
        formatter = JsonFormatter()
        fh = TimedRotatingFileHandler(
            setting.log_path,
            when="MIDNIGHT",
            interval=1,
            backupCount=setting.backup_count,
        )
        fh.setLevel(logging.INFO)
        fh.setFormatter(formatter)
        logger.addHandler(fh)

    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    ch.setFormatter(TextFormatter("%(asctime)s - %(filename)s[%(levelname)s]: %(message)s      %(extra)s"))
    logger.addHandler(ch)
    logger.propagate = False

    return logger


def get_console_logger(log_name: str) -> logging.Logger:
    logger = logging.getLogger(log_name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)
    formatter = logging.Formatter("%(asctime)s - %(filename)s[%(levelname)s]: %(message)s")

    ch = logging.StreamHandler()
    ch.setFormatter(formatter)
    ch.setLevel(logging.DEBUG)
    logger.addHandler(ch)
    logger.propagate = False

    return logger
