import logging
from typing import Dict, Optional
from unittest.mock import AsyncMock, Mock

import pytest
from pydantic import Field

from ai_microservice.exceptions import NotifyError
from ai_microservice.schemas import BaseDataSchema, BaseRequestDataSchema
from ai_microservice.types import WorkingStatus
from ai_microservice.web.request_async import RequestAsync


class DummyRequestData(BaseRequestDataSchema):
    test_field: str
    request_id: str = Field(default="test-id")
    X_key: Optional[str] = Field(default=None)


class DummyData(BaseDataSchema):
    test_field: str
    request_id: str = Field(default="test-id")
    status: str = Field(default="REQUEST")
    error: Optional[Dict] = Field(default=None)


class DummyRequestAsync(RequestAsync[DummyData]):
    async def make_request_data(self, **kwargs) -> DummyRequestData:
        test_field = kwargs.get("test_field")
        if test_field is None:
            raise ValueError("test_field is required")

        return DummyRequestData(
            test_field=test_field, request_id=kwargs.get("request_id", "test-id"), X_key=kwargs.get("X_key")
        )

    def make_worker_data(self, request_data: DummyRequestData) -> DummyData:
        return DummyData(test_field=request_data.test_field, request_id=request_data.request_id, status="REQUEST")

    def make_X_data(self, data: DummyData) -> DummyData:
        return data


@pytest.fixture
def settings():
    return Mock()


@pytest.fixture
def worker_bizlogic():
    mock = AsyncMock()
    mock.get_info_by_X_key = AsyncMock(return_value=None)
    mock.add_data = AsyncMock()
    mock.add_error_logs = AsyncMock()
    return mock


@pytest.fixture
def logger():
    return Mock(spec=logging.Logger)


@pytest.fixture
def request_async(settings, worker_bizlogic, logger):
    return DummyRequestAsync(settings=settings, worker_bizlogic=worker_bizlogic, logger=logger)


@pytest.mark.asyncio
async def test_request_async_new_request(request_async):
    result = await request_async(test_field="test")

    assert isinstance(result, DummyData)
    assert result.test_field == "test"
    assert result.status == "REQUEST"
    request_async.worker_bizlogic.add_data.assert_called_once()


@pytest.mark.asyncio
async def test_request_async_existing_data(request_async):
    existing_data = DummyData(test_field="existing", request_id="test-id")
    request_async.worker_bizlogic.get_info_by_X_key.return_value = existing_data

    result = await request_async(test_field="test", X_key="existing_key")

    assert result == existing_data
    request_async.worker_bizlogic.add_data.assert_not_called()


@pytest.mark.asyncio
async def test_request_async_notify_callback_error(request_async):
    request_async.notify_callback = AsyncMock(side_effect=Exception("Callback failed"))
    existing_data = DummyData(test_field="test", request_id="test-id")
    request_async.worker_bizlogic.get_info_by_X_key.return_value = existing_data

    result = await request_async(test_field="test", X_key="test_key")

    assert result == existing_data
    request_async.worker_bizlogic.add_error_logs.assert_called_once()
    request_async.logger.error.assert_called_once_with(
        "notify callback failed", extra={"request_id": existing_data.request_id}
    )


@pytest.mark.asyncio
async def test_make_request_data(request_async):
    request_data = await request_async.make_request_data(test_field="test", X_key="test_key")

    assert isinstance(request_data, DummyRequestData)
    assert request_data.test_field == "test"
    assert request_data.X_key == "test_key"


@pytest.mark.asyncio
async def test_make_worker_data(request_async):
    request_data = DummyRequestData(test_field="test", request_id="test-id")
    worker_data = request_async.make_worker_data(request_data)

    assert isinstance(worker_data, DummyData)
    assert worker_data.test_field == "test"
    assert worker_data.status == "REQUEST"
