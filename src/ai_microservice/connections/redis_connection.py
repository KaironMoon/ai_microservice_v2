from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from functools import lru_cache
from typing import AsyncIterator

import redis.asyncio as async_redis
from redis.commands.json import JSON
from redis.commands.search import AsyncSearch

from ..common.base_class import BaseClass, singleton
from ..settings import RedisSetting


@lru_cache()
def get_redis_connection(host: str, port: int, db: int, protocol=3, *args, **kwargs) -> async_redis.ConnectionPool:
    redis_pool = async_redis.ConnectionPool(
        host=host,
        port=port,
        db=db,
        protocol=protocol,
        decode_responses=True,
    )

    return redis_pool


@singleton
@dataclass(kw_only=True)
class RedisConnection(BaseClass):
    setting: RedisSetting
    redis_pool: async_redis.ConnectionPool = field(init=False)

    def __post_init__(self):
        super().__post_init__()
        self.redis_pool = get_redis_connection(**self.setting.model_dump())

    @asynccontextmanager
    async def get_client(self) -> AsyncIterator[async_redis.Redis]:
        client = async_redis.Redis(connection_pool=self.redis_pool)
        yield client
        await client.aclose()

    @asynccontextmanager
    async def get_json_module(self) -> AsyncIterator[JSON]:
        async with self.get_client() as client:
            yield client.json()

    @asynccontextmanager
    async def get_search_module(self, index_name: str) -> AsyncIterator[AsyncSearch]:
        async with self.get_client() as client:
            yield client.ft(index_name=index_name)
