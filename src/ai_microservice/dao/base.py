from abc import ABCMeta, abstractmethod
from dataclasses import dataclass

from ..common.base_class import BaseClass, SingletonABCMeta, singleton
from ..common.logger import get_logger

logger = get_logger(__name__)


@dataclass(kw_only=True)
class BaseDao(BaseClass, metaclass=SingletonABCMeta):
    def __post_init__(self):
        super().__post_init__()

    @abstractmethod
    async def create_index(self) -> None:
        raise NotImplementedError
