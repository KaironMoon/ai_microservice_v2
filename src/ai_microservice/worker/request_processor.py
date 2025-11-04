import asyncio
import logging
import traceback
from abc import ABCMeta, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import AsyncIterable, Dict, Generic, List, Type, TypeVar, Union

from ..bizlogic.worker_bizlogic import WorkerBizLogic
from ..common.base_class import BaseClass
from ..common.utils import batch, notify_callback_url
from ..exceptions import DatabaseSaveError, NoRetryError, NotifyError, ProcessError, UpdateError, WorkerError
from ..schemas import BaseDataSchema
from ..settings import RequestProcessorSettings
from ..types import Environments, WorkingStatus

TDATA = TypeVar("TDATA", bound=BaseDataSchema)


@dataclass(kw_only=True)
class BaseRequestProcessor(Generic[TDATA], BaseClass, metaclass=ABCMeta):
    settings: RequestProcessorSettings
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

    async def locked_batch(self, worker_data: List[TDATA], batch_size: int) -> AsyncIterable[List[TDATA]]:
        lock_data: List[TDATA] = []
        for d in worker_data:
            try:
                status = await self.worker_bizlogic.get_status(str(d.request_id))
                if status == WorkingStatus.ENDED:
                    continue
                if status == WorkingStatus.MAX_RETRY:
                    continue
                if status is None:
                    continue

                if await self.worker_bizlogic.lock(str(d.request_id)):
                    if status != WorkingStatus.REQUEST and status != WorkingStatus.ERROR:
                        self.logger.info(f"request_id: {d.request_id} is not request or error status - {status}")
                    lock_data.append(d)

                if len(lock_data) == batch_size:
                    yield lock_data
                    await self.unlock(lock_data)

                    lock_data.clear()
            finally:
                pass

        if len(lock_data) > 0:
            yield lock_data
            await self.unlock(lock_data)
            lock_data.clear()

        del lock_data

    async def unlock(self, locked_data: List[TDATA]) -> None:
        for d in locked_data:
            for _ in range(3):
                try:
                    await self.worker_bizlogic.unlock(str(d.request_id))
                    break
                finally:
                    pass

    @abstractmethod
    async def startup(self) -> None:
        await self.worker_bizlogic.create_index()

    @abstractmethod
    async def make_X_data(self, data: TDATA) -> TDATA:
        raise NotImplementedError

    @abstractmethod
    async def make_Y_data(self, data: TDATA) -> TDATA:
        raise NotImplementedError

    async def update_Y(self, data: TDATA) -> TDATA:
        try:
            data.updated_time = datetime.now().timestamp()
            data.status = WorkingStatus.ENDED
            data.error = None
            await self.worker_bizlogic.set_Y(data)
        except Exception:
            raise UpdateError("update Y failed")

        return data

    async def update_X(self, data: TDATA) -> TDATA:
        try:
            data.updated_time = datetime.now().timestamp()
            await self.worker_bizlogic.set_X(data)
        except Exception:
            raise UpdateError("update X failed")

        return data

    async def notify_callback(self, data: TDATA) -> Union[None, Dict]:
        if data.callback_url is None:
            return

        try:
            if self.settings.env == Environments.TEST:
                return {
                    "request_id": data.request_id,
                    "status": data.status,
                    "error": data.error,
                    "callback_url": data.callback_url,
                }
            await notify_callback_url(data.model_dump())
        except Exception:
            self.logger.error("notify callback failed", extra={"request_id": data.request_id})
            e = NotifyError("notify callback failed")
            copy_data = data.model_copy(deep=True)
            copy_data.status = WorkingStatus.ERROR
            copy_data.error = e.get_error_info()
            await self.worker_bizlogic.add_error_logs(copy_data)
            del copy_data

    @abstractmethod
    async def max_retry_error(self, data: TDATA) -> TDATA:
        raise NotImplementedError

    async def save_error_log(self, data: TDATA, error: WorkerError) -> TDATA:
        try:
            data.updated_time = datetime.now().timestamp()
            data.status = WorkingStatus.ERROR
            data.retry_count += 1
            data.error = error.get_error_info()

            await self.worker_bizlogic.set_error(data)
            await self.worker_bizlogic.add_error_logs(data)
        except Exception:
            raise DatabaseSaveError("save error log failed")

        return data

    async def save_X_data(self, data: TDATA) -> TDATA:
        data = await self.make_X_data(data)
        data = await self.update_X(data)

        return data

    async def save_Y_data(self, data: TDATA) -> TDATA:
        data = await self.make_Y_data(data)
        data = await self.update_Y(data)

        return data

    async def no_retry_error(self, data: TDATA, error: NoRetryError) -> None:
        try:
            data.status = WorkingStatus.NORETRY_ERROR
            data.updated_time = datetime.now().timestamp()
            data.error = error.get_error_info()

            await self.worker_bizlogic.set_error(data)
            await self.worker_bizlogic.add_error_logs(data)
            await self.notify_callback(data)
        except Exception:
            raise DatabaseSaveError("no retry error failed")

    async def process_item(self, data: TDATA) -> None:
        try:
            if data.status == WorkingStatus.REQUEST:
                data.status = WorkingStatus.WORKING
                await self.worker_bizlogic.set_status(data)

            if data.retry_count > self.settings.process.max_retry:
                self.logger.warning("max retry count exceeded", extra={"request_id": data.request_id})
                await self.max_retry_error(data)
                return

            if data.X is None:
                data = await self.save_X_data(data)

            if data.Y is None:
                data = await self.save_Y_data(data)
            else:
                data = await self.update_Y(data)

            await self.notify_callback(data)
        except NoRetryError as e:
            await self.no_retry_error(data, e)
        except WorkerError as e:
            await self.save_error_log(data, e)
        except Exception:
            await self.save_error_log(data, ProcessError("execute failed"))

    async def process_items(self, data: Union[TDATA, List[TDATA]]) -> None:
        if isinstance(data, list):
            if self.settings.worker_count > 1:
                for worker_data in batch(data, self.settings.worker_count):
                    tasks = [asyncio.create_task(self.process_items(d)) for d in worker_data]
                    await asyncio.gather(*tasks)
                    return
            else:
                raise NotImplementedError

        if isinstance(data, list):
            raise ValueError("data is list")

        try:
            await self.process_item(data)
        except NoRetryError as e:
            await self.no_retry_error(data, e)
        except WorkerError as e:
            await self.save_error_log(data, e)
        except Exception:
            await self.save_error_log(data, ProcessError("execute failed"))

    async def filter(self, worker_data: List[TDATA]) -> List[TDATA]:
        results: List[TDATA] = []
        for data in worker_data:
            if data.request_id is None:
                self.logger.error("request_id is None", extra={"request_id": data.request_id})
                continue

            results.append(data)

        worker_data.clear()
        del worker_data

        return results

    async def get_worker_data(self) -> List[TDATA]:
        worker_data = await self.worker_bizlogic.get_list_for_working(
            self.clsDataSchema, self.settings.process.page_size
        )
        try:
            sorted_worker_data = sorted(worker_data, key=lambda x: x.created_time, reverse=False)  # type: ignore

            return sorted_worker_data
        except Exception:
            self.logger.error("sort worker_data failed", extra={"worker_data": worker_data})

        return worker_data

    async def process(self) -> None:
        if self.settings.process.batch_size == 0:
            self.logger.error("batch_size is invalid", extra={"batch_size": self.settings.process.batch_size})
            return

        worker_data = await self.get_worker_data()
        worker_data = await self.filter(worker_data)
        if len(worker_data) > 0:
            self.logger.info("doing", extra={"count": len(worker_data), "batch_size": self.settings.process.batch_size})

        if self.settings.process.batch_size == 1:
            async for locked in self.locked_batch(worker_data, self.settings.process.batch_size):
                try:
                    for data in locked:
                        await self.process_items(data)
                except Exception:
                    pass
        elif self.settings.process.batch_size > 1:
            async for locked in self.locked_batch(worker_data, self.settings.process.batch_size):
                try:
                    await self.process_items(locked)
                except Exception:
                    pass
        else:
            self.logger.error("batch_size is invalid", extra={"batch_size": self.settings.process.batch_size})

    async def _start_server(self) -> AsyncIterable:
        self.logger.info("start RequestProcessor")
        self.logger.info("env", extra={"env": self.settings.env})
        self.logger.info("interval", extra={"seconds": self.settings.request_processor_interval})

        await self.startup()

        while True:
            try:
                await self.process()
            except Exception:
                pass
            await asyncio.sleep(self.settings.request_processor_interval)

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
