import asyncio
import logging
from abc import ABCMeta, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Generic, Type, TypeVar, Union

from fastapi import HTTPException, status

from ..bizlogic.worker_bizlogic import WorkerBizLogic
from ..common.base_class import BaseClass
from ..common.logger import get_logger
from ..common.utils import add_second, create_error_detail
from ..schemas import BaseDataSchema
from ..settings import WebAppSettings
from ..types import ResponseTimeout, WorkingStatus

TDATA = TypeVar("TDATA", bound=BaseDataSchema)

logger = get_logger(__name__)


@dataclass
class ResponseSync(Generic[TDATA], BaseClass, metaclass=ABCMeta):
    clsDataSchema: Type[TDATA] = field(init=False)
    settings: WebAppSettings
    worker_bizlogic: WorkerBizLogic

    def __init_subclass__(cls) -> None:
        base = getattr(cls, "__orig_bases__", None)
        if base:
            base = base[0]
            if hasattr(base, "__args__"):
                _schema = base.__args__[0]
                cls.clsDataSchema = _schema
        return super().__init_subclass__()

    @abstractmethod
    async def get_result(self, request_id: str) -> Union[TDATA, None]:
        result = await self.worker_bizlogic.get_info_by_request_id(self.clsDataSchema, request_id)
        return result

    def check_status(self, data: TDATA) -> bool:
        if data.status == WorkingStatus.MAX_RETRY:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=create_error_detail(data.model_dump()),
            )
        elif data.status == WorkingStatus.NORETRY_ERROR:
            raise HTTPException(
                status_code=status.HTTP_412_PRECONDITION_FAILED,
                detail=create_error_detail(data.model_dump()),
            )
        elif data.status == WorkingStatus.ENDED and not data.Y:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="system error")

        return True

    def check_timeout(self, start_time: datetime, timeout: float) -> bool:
        if timeout == ResponseTimeout.ONCE:
            raise HTTPException(status_code=status.HTTP_102_PROCESSING, detail="in progress")
            return False
        elif timeout == ResponseTimeout.FOREVER:
            return True
        elif timeout > ResponseTimeout.FOREVER and add_second(start_time, timeout) < datetime.now().timestamp():
            raise HTTPException(status_code=status.HTTP_408_REQUEST_TIMEOUT, detail="timeout")
            return False

        return True

    async def response_sync_impl(self, request_id: str, timeout: float) -> Union[TDATA, None]:
        start_time = datetime.now()
        while True:
            data = await self.get_result(request_id)

            if not data:
                if add_second(start_time, self.settings.sleep_response_sync) > datetime.now().timestamp():
                    await asyncio.sleep(self.settings.sleep_response_sync)
                    continue

                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="data not found")

            if data and data.status == WorkingStatus.ENDED and data.Y:
                return data

            if not self.check_status(data):
                break

            if not self.check_timeout(start_time, timeout):
                break

            await asyncio.sleep(self.settings.sleep_response_sync)

    async def __call__(self, request_id: str, timeout: float) -> TDATA:
        data = await self.response_sync_impl(request_id, timeout)
        if data is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="data not found")

        return data
