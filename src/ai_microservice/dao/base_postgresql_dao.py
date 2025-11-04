from dataclasses import dataclass, field
from typing import Generic, List, Optional, Type, TypeVar

from psycopg import AsyncConnection
from psycopg.rows import class_row
from psycopg.types.json import Jsonb

from ..common.logger import get_logger
from ..schemas import BaseSchema
from ..settings import SQLQuerySetting
from .base import BaseDao

logger = get_logger(__name__)


TTABLE = TypeVar("TTABLE", bound=BaseSchema)


@dataclass(kw_only=True)
class BasePostgresqlDao(BaseDao, Generic[TTABLE]):
    query_setting: SQLQuerySetting
    clsTableSchema: Type[TTABLE] = field(init=False)

    def __post_init__(self):
        super().__post_init__()

    def __init_subclass__(cls) -> None:
        base = getattr(cls, "__orig_bases__", None)
        if base:
            base = base[0]
            if hasattr(base, "__args__"):
                _clsTableSchemal = base.__args__[0]
                cls.clsTableSchema = _clsTableSchemal
        return super().__init_subclass__()

    async def create_index(self) -> None:
        pass

    def query_encode(self, conn: AsyncConnection, query: str) -> bytes:
        encode = conn.info.encoding if conn.info.encoding else "utf-8"
        return query.encode(encode)

    async def insert(self, connection: AsyncConnection, obj: dict) -> Optional[TTABLE]:
        return await self._insert(connection, obj)

    async def _insert(self, connection: AsyncConnection, obj: dict, query: str | None = None) -> Optional[TTABLE]:
        stmt = self.query_encode(connection, query or self.query_setting.insert)
        copy_object = {k: v for k, v in obj.items()}
        for k, v in copy_object.items():
            if isinstance(v, dict) or isinstance(v, list):
                copy_object[k] = Jsonb(v)

        async with connection.cursor(row_factory=class_row(self.clsTableSchema)) as cursor:
            await cursor.execute(stmt, copy_object)
            result = await cursor.fetchone()

        return result

    async def insert_many(self, connection: AsyncConnection, objs: list[dict]) -> None:
        return await self._insert_many(connection, objs)

    async def _insert_many(self, connection: AsyncConnection, objs: list[dict], query: str | None = None) -> None:
        stmt = self.query_encode(connection, query or self.query_setting.insert)
        copy_objects = [{k: v for k, v in obj.items()} for obj in objs]
        for obj in copy_objects:
            for k, v in obj.items():
                if isinstance(v, dict) or isinstance(v, list):
                    obj[k] = Jsonb(v)

        async with connection.cursor() as cursor:
            await cursor.executemany(stmt, [obj for obj in copy_objects])

    async def update(self, connection: AsyncConnection, obj: dict) -> Optional[TTABLE]:
        return await self._update(connection, obj)

    async def _update(self, connection: AsyncConnection, obj: dict, query: str | None = None) -> Optional[TTABLE]:
        stmt = self.query_encode(connection, query or self.query_setting.update)
        copy_object = {k: v for k, v in obj.items()}
        for k, v in copy_object.items():
            if isinstance(v, dict) or isinstance(v, list):
                copy_object[k] = Jsonb(v)

        async with connection.cursor(row_factory=class_row(self.clsTableSchema)) as cursor:
            await cursor.execute(stmt, copy_object)
            result = await cursor.fetchone()

        return result

    async def delete(self, connection: AsyncConnection, obj: dict) -> None:
        return await self._delete(connection, obj)

    async def _delete(self, connection: AsyncConnection, obj: dict, query: str | None = None) -> None:
        stmt = self.query_encode(connection, query or self.query_setting.delete)
        async with connection.cursor() as cursor:
            await cursor.execute(stmt, obj)

    async def get_info(self, connection: AsyncConnection, obj: dict) -> Optional[TTABLE]:
        return await self._get_info(connection, obj)

    async def _get_info(self, connection: AsyncConnection, obj: dict, query: str | None = None) -> Optional[TTABLE]:
        stmt = self.query_encode(connection, query or self.query_setting.get_info)
        async with connection.cursor(row_factory=class_row(self.clsTableSchema)) as cursor:
            await cursor.execute(stmt, obj)
            result = await cursor.fetchone()

        return result

    async def get_list(self, connection: AsyncConnection, offset: int, limit: int) -> List[TTABLE]:
        return await self._get_list(connection, offset, limit)

    async def _get_list(
        self,
        connection: AsyncConnection,
        offset: int,
        limit: int,
        query: str | None = None,
    ) -> List[TTABLE]:
        stmt = self.query_encode(connection, query or self.query_setting.get_list)
        async with connection.cursor(row_factory=class_row(self.clsTableSchema)) as cursor:
            await cursor.execute(stmt, {"offset": offset, "limit": limit})
            result = await cursor.fetchall()

        return result

    async def get_count(self, connection: AsyncConnection) -> int:
        return await self._get_count(connection)

    async def _get_count(self, connection: AsyncConnection, query: str | None = None) -> int:
        stmt = self.query_encode(connection, query or self.query_setting.get_count)
        async with connection.cursor() as cursor:
            await cursor.execute(stmt)
            result = await cursor.fetchone()

        return result[0] if result else 0
