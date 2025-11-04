import uuid
from dataclasses import dataclass, field
from typing import Dict, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bson import ObjectId
from bson.binary import Binary
from pydantic import ConfigDict

from ai_microservice.common.utils import str_to_uuid_binary
from ai_microservice.dao.result_logs_dao import ResultLogsDao
from ai_microservice.schemas import BaseDataSchema
from ai_microservice.settings import MongoSetting
from ai_microservice.types import WorkingStatus


class MockDataSchema(BaseDataSchema):
    request_id: str
    status: str
    _id: Optional[str] = None
    X: Optional[Dict] = field(default_factory=dict)

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def model_dump_for_mongo(self) -> Dict:
        return {"request_id": str_to_uuid_binary(self.request_id), "status": self.status, "X": self.X}


# 실제 테스트 클래스
class TestResultLogsDao:
    @pytest.fixture
    def mongo_setting(self):
        return MongoSetting(url="mongodb://localhost:27017", db="test_db", result_logs_collection="test_result_logs")

    @pytest.fixture
    def mock_collection(self):
        return AsyncMock()

    @pytest.fixture
    def result_logs_dao(self, mongo_setting, mock_collection):
        with patch("ai_microservice.dao.result_logs_dao.MongoConnection") as mock_mongo:
            mock_mongo_instance = MagicMock()
            mock_mongo_instance.get_collection.return_value = mock_collection
            mock_mongo.return_value = mock_mongo_instance

            dao = ResultLogsDao(setting=mongo_setting)
            return dao

    @pytest.mark.asyncio
    async def test_create_index(self, result_logs_dao, mock_collection):
        await result_logs_dao.create_index()

        assert mock_collection.create_index.call_count == 2
        mock_collection.create_index.assert_any_call([("request_id", -1)], unique=True)
        mock_collection.create_index.assert_any_call([("X.key", -1)], unique=False)

    @pytest.mark.asyncio
    async def test_insert_result_log(self, result_logs_dao, mock_collection):
        request_id = str(uuid.uuid4())
        test_data = MockDataSchema(request_id=request_id, status=WorkingStatus.ENDED)
        await result_logs_dao.insert_result_log(test_data)

        mock_collection.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_result_log_by_id(self, result_logs_dao, mock_collection):
        test_id = str(ObjectId())
        request_id = str(uuid.uuid4())
        mock_collection.find_one.return_value = {
            "_id": ObjectId(test_id),
            "request_id": Binary.from_uuid(uuid.UUID(request_id)),
            "status": WorkingStatus.ENDED,
        }

        result = await result_logs_dao.get_result_log_by_id(MockDataSchema, test_id)

        assert isinstance(result, MockDataSchema)
        mock_collection.find_one.assert_called_once_with({"_id": ObjectId(test_id)})

    @pytest.mark.asyncio
    async def test_get_result_log_by_request_id(self, result_logs_dao, mock_collection):
        request_id = str(uuid.uuid4())
        mock_collection.find_one.return_value = {
            "request_id": Binary.from_uuid(uuid.UUID(request_id)),
            "status": WorkingStatus.ENDED,
        }

        result = await result_logs_dao.get_result_log_by_request_id(MockDataSchema, request_id)

        assert isinstance(result, MockDataSchema)
        mock_collection.find_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_result_log_by_X_key(self, result_logs_dao, mock_collection):
        test_x_key = "test-x-key"
        request_id = str(uuid.uuid4())
        mock_collection.find_one.return_value = {
            "X": {"key": test_x_key},
            "request_id": Binary.from_uuid(uuid.UUID(request_id)),
            "status": WorkingStatus.ENDED,
        }

        result = await result_logs_dao.get_result_log_by_X_key(MockDataSchema, test_x_key)

        assert isinstance(result, MockDataSchema)
        mock_collection.find_one.assert_called_once_with({"X.key": test_x_key})

    @pytest.mark.asyncio
    async def test_get_result_log_list_by_X_key(self, result_logs_dao, mock_collection):
        test_x_key = "test-x-key"
        request_id = str(uuid.uuid4())

        # mock cursor 설정 수정
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock()
        mock_cursor.to_list.return_value = [
            {
                "X": {"key": test_x_key},
                "request_id": Binary.from_uuid(uuid.UUID(request_id)),
                "status": WorkingStatus.ENDED,
            },
            {
                "X": {"key": test_x_key},
                "request_id": Binary.from_uuid(uuid.UUID(request_id)),
                "status": WorkingStatus.ENDED,
            },
        ]
        mock_collection.find = MagicMock(return_value=mock_cursor)

        result = await result_logs_dao.get_result_log_list_by_X_key(MockDataSchema, test_x_key)

        assert len(result) == 2
        assert all(isinstance(item, MockDataSchema) for item in result)
        mock_collection.find.assert_called_once_with({"X.key": test_x_key})
        mock_cursor.to_list.assert_called_once_with(10)

    @pytest.mark.asyncio
    async def test_delete_result_log_by_id(self, result_logs_dao, mock_collection):
        test_id = str(ObjectId())
        await result_logs_dao.delete_result_log_by_id(test_id)

        mock_collection.delete_one.assert_called_once_with({"_id": ObjectId(test_id)})

    @pytest.mark.asyncio
    async def test_delete_result_log_by_X_key(self, result_logs_dao, mock_collection):
        test_x_key = "test-x-key"
        await result_logs_dao.delete_result_log_by_X_key(test_x_key)

        mock_collection.delete_many.assert_called_once_with({"X.key": test_x_key})
