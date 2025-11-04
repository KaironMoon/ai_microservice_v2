import logging
import traceback
from abc import ABCMeta, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Generic, List, Type, TypeVar, Union

from ..bizlogic.worker_bizlogic import WorkerBizLogic
from ..common.base_class import BaseClass
from ..common.logger import get_logger
from ..common.utils import notify_callback_url
from ..exceptions import NotifyError
from ..schemas import BaseDataSchema, BaseRequestDataSchema
from ..settings import WebAppSettings
from ..types import WorkingStatus

TDATA = TypeVar("TDATA", bound=BaseDataSchema)

logger = get_logger(__name__)


@dataclass
class RequestAsync(Generic[TDATA], BaseClass, metaclass=ABCMeta):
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
    async def make_request_data(self, **kwargs: Any) -> Any:
        raise NotImplementedError

    async def same_data(self, request_data: BaseRequestDataSchema) -> Union[TDATA, None]:
        if request_data.X_key is None:
            return None

        data = await self.worker_bizlogic.get_info_by_X_key(self.clsDataSchema, request_data.X_key)
        if data is not None:
            return data

        return None

    @abstractmethod
    async def make_worker_data(self, request_data: BaseRequestDataSchema) -> TDATA:
        raise NotImplementedError

    async def add_worker_data(self, data: TDATA) -> None:
        await self.worker_bizlogic.add_data(data)

    async def notify_callback(self, data: TDATA) -> Union[Dict, List, None]:
        try:
            return await notify_callback_url(data.model_dump())
        except Exception:
            raise NotifyError("notify callback failed")

    async def add_error_logs(self, data: TDATA, e: NotifyError) -> None:
        logger.error("error", extra={"request_id": data.request_id})

        copy_data = data.model_copy(deep=True)
        copy_data.status = WorkingStatus.ERROR

        copy_data.error = e.get_error_info()
        await self.worker_bizlogic.add_error_logs(copy_data)

    async def request_async_impl(self, **kwargs: Any) -> TDATA:
        request_data = await self.make_request_data(**kwargs)

        data = await self.same_data(request_data)
        if data:
            try:
                await self.notify_callback(data)
            except NotifyError as e:
                await self.add_error_logs(data, e)

            return data

        data = await self.make_worker_data(request_data)
        await self.add_worker_data(data)

        return data

    async def __call__(self, **kwargs: Any) -> TDATA:
        return await self.request_async_impl(**kwargs)
