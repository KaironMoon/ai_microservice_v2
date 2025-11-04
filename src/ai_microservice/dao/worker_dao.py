import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Type, TypeVar, Union

from redis.commands.json.path import Path
from redis.commands.search.field import NumericField, TagField, TextField
from redis.commands.search.indexDefinition import IndexDefinition, IndexType
from redis.commands.search.query import Query

from ..connections import RedisConnection
from ..schemas import BaseDataSchema
from ..settings import RedisSetting
from ..types.working_status import WorkingStatus
from .base import BaseDao

TDATA = TypeVar("TDATA", bound=BaseDataSchema)
LOCK_KEY = "__LOCK__"


@dataclass(kw_only=True)
class WorkerDao(BaseDao):
    setting: RedisSetting
    redis: RedisConnection = field(init=False)
    index_name: str = field(init=False)
    base_redis_key: str = field(init=False)
    error_log_key: str = field(init=False)

    def __post_init__(self) -> None:
        super().__post_init__()
        self.redis = RedisConnection(setting=self.setting)
        self.index_name = f"INDEX_{self.setting.base_key}_DATA"
        self.base_redis_key = f"{self.setting.base_key}:DATA"
        self.error_log_key = f"{self.setting.base_key}:ERROR_LOGS"

    def json_field(self, field_name: str) -> str:
        return f"{Path.root_path()}{field_name}"

    async def create_index(self) -> None:
        schema = [
            NumericField("$.updated_time", as_name="updated_time"),
            TagField("$.status", as_name="status"),
            TextField("$.request_data.X_key", as_name="X_key"),
        ]
        async with self.redis.get_search_module(self.index_name) as search_module:
            try:
                await search_module.create_index(
                    fields=schema,
                    definition=IndexDefinition(prefix=[self.base_redis_key + ":"], index_type=IndexType.JSON),
                )
            except Exception:
                pass

    async def lock(self, key: str, expire: Union[int, None] = None) -> bool:
        value = str(datetime.now().timestamp())

        if expire is None:
            expire = self.setting.lock_expire_time

        async with self.redis.get_client() as client:
            result = await client.set(f"{LOCK_KEY}:{self.base_redis_key}:{key}", value, ex=expire, nx=True)
            result = True if result else False

            return result

    async def unlock(self, key):
        async with self.redis.get_client() as client:
            await client.unlink(f"{LOCK_KEY}:{self.base_redis_key}:{key}")

    async def add_data(self, data: BaseDataSchema) -> None:
        async with self.redis.get_json_module() as json_module:
            if data.created_time is None:
                now_timestamp = datetime.now().timestamp()
                data.created_time = now_timestamp
                data.updated_time = now_timestamp

            await json_module.set(
                f"{self.base_redis_key}:{data.request_id}",
                Path.root_path(),
                data.model_dump(),
            )  # type: ignore

    async def get_list_by_status(
        self, clsDataSchema: Type[TDATA], status: Union[str, List[str]], page_size: int
    ) -> List[TDATA]:
        async with self.redis.get_search_module(self.index_name) as search_module:
            if isinstance(status, list):
                query_status = " | ".join([v for v in status])
            else:
                query_status = status

            result = await search_module.search(
                Query(f"@status:{{{query_status}}}").sort_by("updated_time").paging(0, page_size)
            )

            if result:
                data_list: List[TDATA] = [
                    clsDataSchema.from_dict(json.loads(v["extra_attributes"]["$"]))
                    for v in result.get("results")  # type: ignore
                ]
                data_list = sorted(data_list, key=lambda x: x.created_time)  # type: ignore
            else:
                data_list = []

            return data_list

    async def get_list_for_working(
        self,
        clsDataSchema: Type[TDATA],
        page_size: int,
        status: List[str] = [WorkingStatus.REQUEST, WorkingStatus.WORKING, WorkingStatus.ERROR],
    ) -> List[TDATA]:
        return await self.get_list_by_status(clsDataSchema, status, page_size)

    async def get_info_by_request_id(self, clsDataSchema: Type[TDATA], request_id: str) -> Union[TDATA, None]:
        async with self.redis.get_json_module() as json_module:
            try:
                data = await json_module.get(f"{self.base_redis_key}:{request_id}")  # type: ignore

                return clsDataSchema.from_dict(data)
            except Exception:
                pass

            return None

    async def get_info_by_X_key(
        self, clsDataSchema: Type[TDATA], X_key: str, status: Union[str, None] = None
    ) -> Union[TDATA, None]:
        async with self.redis.get_search_module(self.index_name) as search_module:
            if status:
                query = Query(f"@X_key:{X_key} @status:{{{status}}}").paging(0, 1)
            else:
                query = Query(f"@X_key:{X_key}").paging(0, 1)

            search_results = await search_module.search(query)

            if search_results.get("total_results") > 0:  # type: ignore
                result = search_results["results"][0]  # type: ignore
                return clsDataSchema.from_dict(json.loads(result["extra_attributes"]["$"]))

            return None

    async def get_status(self, request_id: str) -> Union[str, None]:
        try:
            async with self.redis.get_json_module() as json_module:
                status = await json_module.get(f"{self.base_redis_key}:{request_id}", self.json_field("status"))  # type: ignore

                return status
        except Exception:
            pass

        return None

    async def get_list_by_updatetime(
        self, clsDataSchema: Type[TDATA], second: float, page_size: int = 100
    ) -> List[TDATA]:
        # client = self.redis.get_client()
        remove_data: List[TDATA] = []
        try:
            remove_date = datetime.now() - timedelta(0, second)

            # search_module = client.ft(self.base_redis_key)
            async with self.redis.get_search_module(self.index_name) as search_module:
                search_results = await search_module.search(
                    Query(f"@updated_time: [0 {remove_date.timestamp()}]").sort_by("updated_time").paging(0, page_size)
                )

                remove_data = [
                    clsDataSchema.from_dict(json.loads(v["extra_attributes"]["$"]))
                    for v in search_results["results"]  # type: ignore
                ]
        except Exception:
            pass

        return remove_data

    async def set_Y(self, data: BaseDataSchema) -> None:
        async with self.redis.get_client() as client:
            json_module = client.json()
            await json_module.mset(
                [
                    (f"{self.base_redis_key}:{data.request_id}", self.json_field("Y"), data.Y),
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("status"),
                        data.status,
                    ),
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("updated_time"),
                        data.updated_time,
                    ),
                ]
            )  # type: ignore

            if self.setting.data_expire_time > 0:
                await json_module.client.expire(
                    f"{self.base_redis_key}:{data.request_id}", self.setting.data_expire_time
                )

    async def set_X(self, data: BaseDataSchema) -> None:
        async with self.redis.get_json_module() as json_module:
            X_data = data.X if data.X else None
            await json_module.mset(
                [
                    (f"{self.base_redis_key}:{data.request_id}", self.json_field("X"), X_data),
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("updated_time"),
                        data.updated_time,
                    ),
                ]
            )  # type: ignore

    async def set_status(self, data: BaseDataSchema) -> None:
        async with self.redis.get_json_module() as json_module:
            await json_module.mset(
                [
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("status"),
                        data.status,
                    ),
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("updated_time"),
                        data.updated_time,
                    ),
                ]
            )  # type: ignore

    async def set_error(self, data: BaseDataSchema) -> None:
        async with self.redis.get_client() as client:
            json_module = client.json()
            await json_module.mset(
                [
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("status"),
                        data.status,
                    ),
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("retry_count"),
                        data.retry_count,
                    ),
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("error"),
                        data.error,
                    ),
                    (
                        f"{self.base_redis_key}:{data.request_id}",
                        self.json_field("updated_time"),
                        data.updated_time,
                    ),
                ]
            )  # type: ignore
            if self.setting.data_expire_time > 0:
                await json_module.client.expire(
                    f"{self.base_redis_key}:{data.request_id}", self.setting.data_expire_time
                )

    async def delete_by_request_id(self, request_id: Union[str, List[str]]) -> None:
        async with self.redis.get_client() as client:
            if isinstance(request_id, list):
                await client.unlink(*[f"{self.base_redis_key}:{v}" for v in request_id])
            else:
                await client.unlink(f"{self.base_redis_key}:{request_id}")

    async def delete_by_X_key(self, X_key: str) -> None:
        async with self.redis.get_search_module(self.index_name) as search_module:
            search_results = await search_module.search(Query(f"@X_key:{X_key}"))

            if search_results["total_results"] > 0:  # type: ignore
                request_ids = [json.loads(v["extra_attributes"]["$"])["request_id"] for v in search_results["results"]]  # type: ignore
                await self.delete_by_request_id(request_ids)

    async def add_error_logs(self, data: BaseDataSchema) -> None:
        async with self.redis.get_client() as client:
            await client.rpush(f"{self.error_log_key}", data.model_dump_json())  # type: ignore
