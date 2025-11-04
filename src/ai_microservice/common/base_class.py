from abc import ABCMeta
from dataclasses import dataclass
from functools import update_wrapper
from typing import Type, TypeVar

from .logger import get_logger

logger = get_logger(__name__)


@dataclass(kw_only=True)
class BaseClass:
    def __post_init__(self):
        logger.info(f"Initialized {self.__class__.__name__}")


class SingletonABCMeta(ABCMeta):
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class SingletonMeta(type):
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


T = TypeVar("T")


def singleton(cls: Type[T]) -> Type[T]:
    class SingletonWrapper(cls, metaclass=SingletonABCMeta):
        pass

    # 원래 클래스의 메타데이터를 복사합니다.
    # update_wrapper(SingletonWrapper, cls, updated=())
    SingletonWrapper.__name__ = cls.__name__
    return SingletonWrapper  # type: ignore
