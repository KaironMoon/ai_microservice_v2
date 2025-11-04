import json
import logging
import os
from logging.handlers import TimedRotatingFileHandler

import pytest

from ai_microservice.common.logger import JsonFormatter, TextFormatter, get_console_logger, get_logger
from ai_microservice.settings import FileLoggerSetting


@pytest.fixture
def temp_log_file(tmp_path):
    log_file = tmp_path / "test.log"
    return str(log_file)


def test_json_formatter():
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg="테스트 메시지",
        args=(),
        exc_info=None,
    )

    formatted = formatter.format(record)
    parsed = json.loads(formatted)

    assert "message" in parsed
    assert parsed["message"] == "테스트 메시지"
    assert parsed["levelname"] == "INFO"


def test_text_formatter():
    formatter = TextFormatter("%(message)s %(extra)s")
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg="테스트 메시지",
        args=(),
        exc_info=None,
    )
    record.custom_field = "추가 데이터"

    formatted = formatter.format(record)
    assert "테스트 메시지" in formatted
    assert "custom_field=추가 데이터" in formatted


def test_get_logger(temp_log_file):
    settings = FileLoggerSetting(log_name="test_logger", log_path=temp_log_file, backup_count=3)

    logger = get_logger(settings)

    assert logger.name == "test_logger"
    assert len(logger.handlers) == 2  # 파일 핸들러와 콘솔 핸들러

    # 파일 핸들러 검증
    file_handler = next(h for h in logger.handlers if isinstance(h, TimedRotatingFileHandler))
    assert isinstance(file_handler.formatter, JsonFormatter)
    assert file_handler.level == logging.INFO

    # 콘솔 핸들러 검증
    console_handler = next(h for h in logger.handlers if isinstance(h, logging.StreamHandler))
    assert isinstance(console_handler.formatter, JsonFormatter)
    assert console_handler.level == logging.INFO


def test_get_console_logger():
    logger = get_console_logger("test_console_logger")

    assert logger.name == "test_console_logger"
    assert len(logger.handlers) == 1  # 콘솔 핸들러만

    handler = logger.handlers[0]
    assert isinstance(handler, logging.StreamHandler)
    assert handler.level == logging.DEBUG
    assert isinstance(handler.formatter, logging.Formatter)


def test_logger_singleton_behavior():
    """로거 인스턴스가 싱글톤처럼 동작하는지 테스트"""
    logger1 = get_console_logger("test_logger_singleton")
    logger2 = get_console_logger("test_logger_singleton")

    assert logger1 is logger2
    assert len(logger1.handlers) == 1  # 핸들러가 중복 추가되지 않아야 함
