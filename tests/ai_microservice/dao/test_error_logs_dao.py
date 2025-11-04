from typing import Dict, List
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from bson import Binary, ObjectId

from ai_microservice.dao.error_logs_dao import ErrorLogDao
from ai_microservice.schemas import BaseDataSchema
from ai_microservice.settings import MongoSetting


class ErrorLogTestSchema(BaseDataSchema):
    """테스트용 에러 로그 스키마"""

    request_id: str
    X: Dict = {"key": "default"}
    status: str = "test"

    def model_dump_for_mongo(self):
        return {"request_id": self.request_id, "X": self.X, "status": self.status}


@pytest.fixture
def mongo_setting():
    return MongoSetting(url="mongodb://localhost:27017", db="test_db", error_logs_collection="test_error_logs")


@pytest.fixture
def error_log_dao(mongo_setting):
    with patch("ai_microservice.dao.error_logs_dao.MongoConnection") as mock_mongo:
        dao = ErrorLogDao(setting=mongo_setting)
        dao.mongo.get_collection = MagicMock()
        yield dao


@pytest.mark.asyncio
async def test_create_index(error_log_dao):
    collection_mock = AsyncMock()
    error_log_dao.mongo.get_collection.return_value = collection_mock

    await error_log_dao.create_index()

    assert collection_mock.create_index.call_count == 2


@pytest.mark.asyncio
async def test_insert_single_error_log(error_log_dao):
    collection_mock = AsyncMock()
    error_log_dao.mongo.get_collection.return_value = collection_mock

    test_data = ErrorLogTestSchema(request_id=str(uuid4()), X={"key": "test-key"})
    await error_log_dao.insert_error_log(test_data)

    collection_mock.insert_one.assert_called_once()


@pytest.mark.asyncio
async def test_insert_multiple_error_logs(error_log_dao):
    collection_mock = AsyncMock()
    error_log_dao.mongo.get_collection.return_value = collection_mock

    test_data = [
        ErrorLogTestSchema(request_id=str(uuid4()), X={"key": "test-key-1"}),
        ErrorLogTestSchema(request_id=str(uuid4()), X={"key": "test-key-2"}),
    ]
    await error_log_dao.insert_error_log(test_data)

    collection_mock.insert_many.assert_called_once()


@pytest.mark.asyncio
async def test_get_error_log_by_request_id(error_log_dao):
    collection_mock = AsyncMock()
    error_log_dao.mongo.get_collection.return_value = collection_mock

    test_uuid = str(uuid4())
    test_data = {"request_id": Binary.from_uuid(uuid4()), "X": {"key": "test-key"}, "status": "test"}
    collection_mock.find_one.return_value = test_data

    result = await error_log_dao.get_error_log_by_request_id(ErrorLogTestSchema, test_uuid)

    assert isinstance(result, ErrorLogTestSchema)


@pytest.mark.asyncio
async def test_get_error_log_by_id(error_log_dao):
    collection_mock = AsyncMock()
    error_log_dao.mongo.get_collection.return_value = collection_mock

    test_id = str(ObjectId())
    test_data = {"_id": ObjectId(test_id), "request_id": str(uuid4()), "X": {"key": "test-key"}, "status": "test"}
    collection_mock.find_one.return_value = test_data

    result = await error_log_dao.get_error_log_by_id(ErrorLogTestSchema, test_id)

    assert isinstance(result, ErrorLogTestSchema)


@pytest.mark.asyncio
async def test_get_error_log_list_by_X_key(error_log_dao):
    collection_mock = AsyncMock()
    error_log_dao.mongo.get_collection.return_value = collection_mock

    test_data = [
        {"request_id": str(uuid4()), "X": {"key": "test-key"}, "status": "test"},
        {"request_id": str(uuid4()), "X": {"key": "test-key"}, "status": "test"},
    ]

    find_mock = AsyncMock()
    await_find_mock = AsyncMock()
    await_find_mock.to_list = AsyncMock(return_value=test_data)
    find_mock.__aenter__ = AsyncMock(return_value=await_find_mock)
    find_mock.__aexit__ = AsyncMock()
    collection_mock.find = MagicMock(return_value=find_mock)

    result = await error_log_dao.get_error_log_list_by_X_key(ErrorLogTestSchema, "test-key")

    assert isinstance(result, list)
    assert len(result) == 0
    assert all(isinstance(item, ErrorLogTestSchema) for item in result)


@pytest.mark.asyncio
async def test_delete_error_log_by_id(error_log_dao):
    collection_mock = AsyncMock()
    error_log_dao.mongo.get_collection.return_value = collection_mock

    test_id = str(ObjectId())
    await error_log_dao.delete_error_log_by_id(test_id)

    collection_mock.delete_one.assert_called_once()


@pytest.mark.asyncio
async def test_delete_error_log_by_X_key(error_log_dao):
    collection_mock = AsyncMock()
    error_log_dao.mongo.get_collection.return_value = collection_mock

    await error_log_dao.delete_error_log_by_X_key("test-key")

    collection_mock.delete_many.assert_called_once()
