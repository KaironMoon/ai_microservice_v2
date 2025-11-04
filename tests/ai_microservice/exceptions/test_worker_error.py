import pytest

from ai_microservice.exceptions.worker_error import (
    DatabaseSaveError,
    ErrorType,
    MaxRetryError,
    NoRetryError,
    NotifyError,
    ProcessError,
    UpdateError,
    WorkerError,
)


def test_error_type_constants():
    assert ErrorType.NONE == "none"
    assert ErrorType.UPDATE_ERROR == "update_error"
    assert ErrorType.NOTIFY_ERROR == "notify_error"
    assert ErrorType.MAX_RETRY_ERROR == "max_retry_error"
    assert ErrorType.DATABASE_SAVE_ERROR == "database_save_error"
    assert ErrorType.PROCESS_ERROR == "process_error"


def test_worker_error():
    message = "테스트 에러 메시지"
    error_type = "test_error"
    error_traceback = "테스트 트레이스백"

    error = WorkerError(message, error_type, error_traceback)

    assert str(error) == message
    assert error.error_type == error_type
    assert error.error_traceback == error_traceback


@pytest.mark.parametrize(
    "error_class,expected_error_type",
    [
        (UpdateError, ErrorType.UPDATE_ERROR),
        (NotifyError, ErrorType.NOTIFY_ERROR),
        (MaxRetryError, ErrorType.MAX_RETRY_ERROR),
        (DatabaseSaveError, ErrorType.DATABASE_SAVE_ERROR),
        (ProcessError, ErrorType.PROCESS_ERROR),
    ],
)
def test_specific_worker_errors(error_class, expected_error_type):
    message = "테스트 에러 메시지"
    error_traceback = "테스트 트레이스백"

    error = error_class(message, error_traceback)

    assert str(error) == message
    assert error.error_type == expected_error_type
    assert error.error_traceback == error_traceback


def test_no_retry_error():
    message = "재시도 불가 에러"
    error_traceback = "테스트 트레이스백"

    error = NoRetryError(message)

    assert str(error) == message
    assert error.error_traceback == error_traceback
