import sys
import traceback


class ErrorType:
    NONE: str = "none"
    UPDATE_ERROR: str = "update_error"
    NOTIFY_ERROR: str = "notify_error"
    MAX_RETRY_ERROR: str = "max_retry_error"
    DATABASE_SAVE_ERROR: str = "database_save_error"
    PROCESS_ERROR: str = "process_error"
    NO_RETRY_ERROR: str = "no_retry_error"


class WorkerError(Exception):
    def __init__(self, error_type: str, default_message: str):
        exc_type, exc_value, exc_tb = sys.exc_info()
        exception_message = traceback.format_exception_only(exc_type, exc_value)
        error_message = len(exception_message) > 0 and exception_message[0] or default_message
        error_traceback = "\n".join(traceback.format_tb(exc_tb, limit=5))

        super().__init__(error_message)

        self.error_type = error_type
        self.error_traceback = error_traceback
        self.error_message = error_message
        self.error_default_message = default_message

    def get_error_info(self) -> dict:
        return {
            "error_type": self.error_type,
            "error_name": self.__class__.__name__,
            "error_default_message": self.error_default_message,
            "error_message": self.error_message,
            "error_traceback": self.error_traceback,
        }


class UpdateError(WorkerError):
    def __init__(self, default_message: str):
        super().__init__(ErrorType.UPDATE_ERROR, default_message)


class NotifyError(WorkerError):
    def __init__(self, default_message: str):
        super().__init__(ErrorType.NOTIFY_ERROR, default_message)


class MaxRetryError(WorkerError):
    def __init__(self, default_message: str):
        super().__init__(ErrorType.MAX_RETRY_ERROR, default_message)


class DatabaseSaveError(WorkerError):
    def __init__(self, default_message: str):
        super().__init__(ErrorType.DATABASE_SAVE_ERROR, default_message)


class ProcessError(WorkerError):
    def __init__(self, default_message: str):
        super().__init__(ErrorType.PROCESS_ERROR, default_message)


class NoRetryError(WorkerError):
    def __init__(self, default_message: str):
        super().__init__(ErrorType.NO_RETRY_ERROR, default_message)
