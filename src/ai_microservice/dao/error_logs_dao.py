from dataclasses import dataclass, field
from typing import List, Type, TypeVar, Union

from bson.objectid import ObjectId
from pymongo import DESCENDING

from ..common.utils import str_to_uuid_binary
from ..connections import MongoConnection
from ..dao.base import BaseDao
from ..schemas import BaseDataSchema
from ..settings import MongoSetting

TDATA = TypeVar("TDATA", bound=BaseDataSchema)


@dataclass(kw_only=True)
class ErrorLogDao(BaseDao):
    setting: MongoSetting
    mongo: MongoConnection = field(init=False)

    def __post_init__(self) -> None:
        super().__post_init__()
        self.mongo = MongoConnection(setting=self.setting)

    async def create_index(self) -> None:
        error_logs_collection = self.mongo.get_collection(self.setting.error_logs_collection)
        await error_logs_collection.create_index([("request_id", DESCENDING)], unique=False)
        await error_logs_collection.create_index([("X.key", DESCENDING)], unique=False)

    async def insert_error_log(self, data: Union[TDATA, List[TDATA]]) -> None:
        error_logs_collection = self.mongo.get_collection(self.setting.error_logs_collection)

        if isinstance(data, list):
            await error_logs_collection.insert_many([v.model_dump_for_mongo() for v in data])
        else:
            await error_logs_collection.insert_one(data.model_dump_for_mongo())

    async def get_error_log_by_request_id(self, clsDataSchema: Type[TDATA], request_id: str) -> Union[TDATA, None]:
        error_logs_collection = self.mongo.get_collection(self.setting.error_logs_collection)
        result = await error_logs_collection.find_one({"request_id": str_to_uuid_binary(request_id)})

        if result is None:
            return None

        return clsDataSchema.from_dict(result)

    async def get_error_log_by_id(self, clsDataSchema: Type[TDATA], _id: str) -> Union[TDATA, None]:
        error_logs_collection = self.mongo.get_collection(self.setting.error_logs_collection)
        result = await error_logs_collection.find_one({"_id": ObjectId(_id)})

        if result is None:
            return None

        return clsDataSchema.from_dict(result)

    async def get_error_log_list_by_X_key(
        self, clsDataSchema: Type[TDATA], X_key: str, top: int = 10
    ) -> Union[List[TDATA], None]:
        error_logs_collection = self.mongo.get_collection(self.setting.error_logs_collection)
        cursor = error_logs_collection.find({"X.key": X_key})
        result = await cursor.to_list(top)

        if len(result) == 0:
            return []

        result = [clsDataSchema.from_dict(v) for v in result]

        return result

    async def delete_error_log_by_id(self, _id: str) -> None:
        error_logs_collection = self.mongo.get_collection(self.setting.error_logs_collection)

        await error_logs_collection.delete_one({"_id": ObjectId(_id)})

    async def delete_error_log_by_X_key(self, X_key: str) -> None:
        error_logs_collection = self.mongo.get_collection(self.setting.error_logs_collection)

        await error_logs_collection.delete_many({"X.key": X_key})
