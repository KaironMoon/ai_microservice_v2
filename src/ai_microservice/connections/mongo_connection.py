from dataclasses import dataclass, field

from motor.motor_asyncio import AsyncIOMotorClient as MotorClient
from motor.motor_asyncio import AsyncIOMotorCollection, AsyncIOMotorDatabase

from ..common.base_class import BaseClass, singleton
from ..common.logger import get_logger
from ..settings import MongoSetting

logger = get_logger(__name__)


@dataclass
class MongoConnection(BaseClass):
    setting: MongoSetting
    client: MotorClient = field(init=False)
    database_name: str = field(init=False)

    def __post_init__(self):
        super().__post_init__()
        logger.info("init mongo connection")
        self.client = MotorClient(self.setting.url)
        self.database_name = self.setting.db

    def get_database(self) -> AsyncIOMotorDatabase:
        return self.client.get_database(self.database_name)

    def get_collection(self, collection_name) -> AsyncIOMotorCollection:
        database = self.get_database()
        return database[collection_name]
