from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import AsyncIterator, Optional

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from ..common.base_class import BaseClass, SingletonMeta
from ..settings import PostgreSQLSetting


class PoolNotInitializedError(Exception):
    pass


class PoolClosedError(Exception):
    pass


@dataclass(kw_only=True)
class PostgresqlPool(BaseClass):
    setting: PostgreSQLSetting
    pool: Optional[AsyncConnectionPool] = field(default=None)

    def __post_init__(self):
        super().__post_init__()
        self.pool = None
        self.pool: Optional[AsyncConnectionPool] = None

    async def create_pool(self):
        if self.pool is not None:
            return

        self.pool = AsyncConnectionPool(
            **self.setting.model_dump(),
        )
        await self.pool.open()
        await self.pool.wait()

    async def close(self):
        if self.pool is not None:
            await self.pool.close()
            self.pool = None
        else:
            raise PoolNotInitializedError()

    def query_encode(self, conn: AsyncConnection, query: str) -> bytes:
        if self.pool is None:
            raise PoolNotInitializedError()

        encode = conn.info.encoding if conn.info.encoding else "utf-8"
        return query.encode(encode)

    @asynccontextmanager
    async def get_connection(self) -> AsyncIterator[AsyncConnection]:
        if self.pool is None:
            raise PoolNotInitializedError()

        if self.pool.closed:
            raise PoolClosedError()

        async with self.pool.connection() as conn:
            yield conn


@asynccontextmanager
async def get_transaction(
    connection: AsyncConnection,
    savepoint_name: str | None = None,
    force_rollback: bool = False,
) -> AsyncIterator[AsyncConnection]:
    if savepoint_name is None:
        try:
            async with connection.transaction():
                yield connection
        except Exception as e:
            await connection.rollback()
            raise e
    else:
        async with connection.transaction(savepoint_name, force_rollback=force_rollback) as tx:
            try:
                yield tx.connection
                await tx.connection.commit()
            except Exception as e:
                await tx.connection.rollback()
                raise e
