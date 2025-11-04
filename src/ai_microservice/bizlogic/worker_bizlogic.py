from dataclasses import dataclass
from typing import List, Optional, Type, TypeVar

from ..common.base_class import singleton
from ..dao import WorkerDao
from ..schemas import BaseDataSchema
from ..types import WorkingStatus
from .base import BaseBizLogic

TDATA = TypeVar("TDATA", bound=BaseDataSchema)


@dataclass(kw_only=True)
class WorkerBizLogic(BaseBizLogic):
    worker_dao: WorkerDao

    async def create_index(self) -> None:
        await self.worker_dao.create_index()

    async def get_status(self, request_id: str) -> Optional[str]:
        return await self.worker_dao.get_status(request_id)

    async def set_status(self, data: BaseDataSchema) -> None:
        await self.worker_dao.set_status(data)

    async def get_list_by_status(self, clsDataSchema: Type[TDATA], status: List[str], page_size: int) -> List[TDATA]:
        return await self.worker_dao.get_list_by_status(clsDataSchema, status, page_size)

    async def get_list_for_working(
        self,
        clsDataSchema: Type[TDATA],
        page_size: int,
        status: List[str] = [WorkingStatus.REQUEST, WorkingStatus.WORKING, WorkingStatus.ERROR],
    ) -> List[TDATA]:
        return await self.worker_dao.get_list_for_working(clsDataSchema, page_size, status)

    async def get_worker_data_list(self, clsDataSchema: Type[TDATA], page_size: int) -> List[TDATA]:
        return await self.worker_dao.get_list_for_working(clsDataSchema, page_size)

    async def lock(self, request_id: str) -> bool:
        return await self.worker_dao.lock(request_id)

    async def unlock(self, request_id: str) -> None:
        await self.worker_dao.unlock(request_id)

    async def get_info_by_request_id(self, clsDataSchema: Type[TDATA], request_id: str) -> Optional[TDATA]:
        return await self.worker_dao.get_info_by_request_id(clsDataSchema, request_id)

    async def get_info_by_X_key(self, clsDataSchema: Type[TDATA], X_key: str) -> Optional[TDATA]:
        return await self.worker_dao.get_info_by_X_key(clsDataSchema, X_key)

    async def set_X(self, data: BaseDataSchema) -> None:
        await self.worker_dao.set_X(data)

    async def set_Y(self, data: BaseDataSchema) -> None:
        await self.worker_dao.set_Y(data)

    async def add_data(self, data: BaseDataSchema) -> None:
        await self.worker_dao.add_data(data)

    async def set_error(self, data: BaseDataSchema) -> None:
        await self.worker_dao.set_error(data)

    async def add_error_logs(self, data: BaseDataSchema) -> None:
        await self.worker_dao.add_error_logs(data)

    async def insert_result_logs(self, data_list: List[TDATA]) -> int:
        raise NotImplementedError

    async def remove_worker_data(self, data_list: List[TDATA]) -> int:
        raise NotImplementedError

    async def insert_error_logs(self) -> None:
        raise NotImplementedError
