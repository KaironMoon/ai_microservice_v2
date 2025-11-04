import asyncio
import logging
import traceback
from abc import ABCMeta, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterable

from ..common.base_class import BaseClass
from ..settings import DotEnvSettings


@dataclass(kw_only=True)
class BaseProcessor(BaseClass, metaclass=ABCMeta):
    settings: DotEnvSettings
    logger: logging.Logger

    def __post_init__(self):
        super().__post_init__()

    @abstractmethod
    def interval(self) -> float:
        raise NotImplementedError

    @abstractmethod
    async def startup(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def process(self) -> None:
        raise NotImplementedError

    async def _start_server(self) -> AsyncIterable:
        self.logger.info("start RequestProcessor")
        self.logger.info("env", extra={"env": self.settings.env})
        self.logger.info("interval", extra={"seconds": self.interval()})

        await self.startup()

        while True:
            try:
                await self.process()
            except Exception:
                pass
            await asyncio.sleep(self.interval())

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
