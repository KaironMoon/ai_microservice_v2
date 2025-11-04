from dataclasses import dataclass, field
from typing import List, Type, TypeVar, Union

from bson.objectid import ObjectId
from pymongo import DESCENDING

from ..connections import MongoConnection
from ..schemas import BaseDataSchema
from ..settings import MongoSetting
from .base import BaseDao

TDATA = TypeVar("TDATA", bound=BaseDataSchema)


@dataclass(kw_only=True)
class ResultLogsDao(BaseDao):
    setting: MongoSetting
    mongo: MongoConnection = field(init=False)

    def __post_init__(self) -> None:
        super().__post_init__()
        self.mongo = MongoConnection(setting=self.setting)

    async def create_index(self) -> None:
        result_logs_collection = self.mongo.get_collection(self.setting.result_logs_collection)
        await result_logs_collection.create_index([("request_id", DESCENDING)], unique=True)
        await result_logs_collection.create_index([("X.key", DESCENDING)], unique=False)

    async def insert_result_log(self, data: BaseDataSchema) -> None:
        result_logs_collection = self.mongo.get_collection(self.setting.result_logs_collection)

        # await result_logs_collection.insert_one(data.model_dump_for_mongo(), session=session)
        await result_logs_collection.update_one(
            {"request_id": data.request_id},
            {
                "$setOnInsert": data.model_dump_for_mongo(),
            },
            upsert=True,
        )

    async def get_result_log_by_id(self, clsDataSchema: Type[TDATA], _id: str) -> Union[TDATA, None]:
        result_logs_collection = self.mongo.get_collection(self.setting.result_logs_collection)
        result = await result_logs_collection.find_one({"_id": ObjectId(_id)})

        if result is None:
            return None

        return clsDataSchema.from_dict(result)

    async def get_result_log_by_request_id(
        self, clsDataSchema: Type[TDATA], request_id: str, status: Union[str, None] = None
    ) -> Union[TDATA, None]:
        result_logs_collection = self.mongo.get_collection(self.setting.result_logs_collection)
        if status:
            result = await result_logs_collection.find_one({"request_id": request_id, "status": status})
        else:
            result = await result_logs_collection.find_one({"request_id": request_id})

        if result is None:
            return None

        return clsDataSchema.from_dict(result)

    async def get_result_log_by_X_key(
        self, clsDataSchema: Type[TDATA], X_key: str, status: Union[str, None] = None
    ) -> Union[TDATA, None]:
        result_logs_collection = self.mongo.get_collection(self.setting.result_logs_collection)
        if status:
            result = await result_logs_collection.find_one({"X.key": X_key, "status": status})
        else:
            result = await result_logs_collection.find_one({"X.key": X_key})

        if result is None:
            return None

        return clsDataSchema.from_dict(result)

    async def get_result_log_list_by_X_key(
        self, clsDataSchema: Type[TDATA], X_key: str, status: Union[str, None] = None, top: int = 10
    ) -> List[TDATA]:
        result_logs_collection = self.mongo.get_collection(self.setting.result_logs_collection)

        result = []
        if status:
            cursor = result_logs_collection.find({"X.key": X_key, "status": status})
        else:
            cursor = result_logs_collection.find({"X.key": X_key})

        result = await cursor.to_list(top)

        if len(result) == 0:
            return []

        result = [clsDataSchema.from_dict(v) for v in result]

        return result

    async def delete_result_log_by_id(self, _id: str) -> None:
        result_logs_collection = self.mongo.get_collection(self.setting.result_logs_collection)

        await result_logs_collection.delete_one({"_id": ObjectId(_id)})

    async def delete_result_log_by_X_key(self, X_key: str) -> None:
        result_logs_collection = self.mongo.get_collection(self.setting.result_logs_collection)

        await result_logs_collection.delete_many({"X.key": X_key})
