import asyncio
import logging
import traceback
from abc import ABCMeta, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterable, Generic, List, Type, TypeVar

from ..bizlogic.worker_bizlogic import WorkerBizLogic
from ..common.base_class import BaseClass
from ..schemas import BaseDataSchema
from ..settings import PersistanceSettings
from ..types import WorkingStatus

TDATA = TypeVar("TDATA", bound=BaseDataSchema)


@dataclass(kw_only=True)
class BasePersistance(Generic[TDATA], BaseClass, metaclass=ABCMeta):
    settings: PersistanceSettings
    logger: logging.Logger
    worker_bizlogic: WorkerBizLogic

    clsDataSchema: Type[TDATA] = field(init=False)

    def __post_init__(self):
        super().__post_init__()

    def __init_subclass__(cls) -> None:
        base = getattr(cls, "__orig_bases__", None)
        if base:
            base = base[0]
            if hasattr(base, "__args__"):
                _clsDataSchema = base.__args__[0]
                cls.clsDataSchema = _clsDataSchema

        return super().__init_subclass__()

    async def startup(self) -> None:
        await self.worker_bizlogic.create_index()

    async def get_worker_data(self) -> List[TDATA]:
        data = await self.worker_bizlogic.get_list_by_status(
            clsDataSchema=self.clsDataSchema,
            status=[WorkingStatus.ENDED, WorkingStatus.MAX_RETRY, WorkingStatus.NORETRY_ERROR],
            page_size=self.settings.process.page_size,
        )

        return data

    async def insert_result_logs(self, data_list: List[TDATA]) -> int:
        count = await self.worker_bizlogic.insert_result_logs(data_list)

        return count

    @abstractmethod
    async def insert_error_logs(self) -> None:
        raise NotImplementedError

    async def process(self) -> List[TDATA]:
        data = await self.get_worker_data()

        if len(data) > 0:
            insert_logs_count = await self.insert_result_logs(data)
            if insert_logs_count != len(data):
                self.logger.warning(
                    "insert logs count is not equal to remove logs count",
                    extra={"insert_logs_count": insert_logs_count, "remove_logs_count": len(data)},
                )
        await self.insert_error_logs()

        return data

    async def _start_server(self) -> AsyncIterable:
        self.logger.info("start Persistance")
        self.logger.info("env", extra={"env": self.settings.env})
        self.logger.info("interval", extra={"seconds": self.settings.persistance_interval})

        await self.startup()

        while True:
            try:
                await self.process()
            except Exception:
                pass
            await asyncio.sleep(self.settings.persistance_interval)

    def start(self):
        event_loop = asyncio.new_event_loop()
        try:
            task = event_loop.create_task(self._start_server())
            event_loop.run_until_complete(task)
        except Exception as e:
            self.logger.error("start server failed", extra={"error": traceback.format_exc()})
            raise e
        finally:
            if task:
                task.cancel()
            event_loop.run_until_complete(event_loop.shutdown_asyncgens())
            event_loop.close()
