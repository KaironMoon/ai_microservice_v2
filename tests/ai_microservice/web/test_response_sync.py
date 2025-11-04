import logging
from datetime import datetime
from typing import Optional

import pytest
from fastapi import HTTPException
from pydantic import BaseModel

from ai_microservice.bizlogic.worker_bizlogic import WorkerBizLogic
from ai_microservice.schemas import BaseDataSchema
from ai_microservice.settings import WebAppSettings
from ai_microservice.types import ResponseTimeout, WorkingStatus
from ai_microservice.web.response_sync import ResponseSync


class CustomDataSchema(BaseDataSchema):
    value: str = ""
    request_id: str = ""
    Y: Optional[dict] = None


class CustomResponseSync(ResponseSync[CustomDataSchema]):
    async def get_result(self, request_id: str):
        return await super().get_result(request_id)


@pytest.fixture
def settings():
    return WebAppSettings(sleep_response_sync=0.1)


@pytest.fixture
def worker_dao():
    class MockWorkerDAO:
        async def get_info_by_request_id(self, request_id: str):
            return None

    return MockWorkerDAO()


@pytest.fixture
def worker_bizlogic(worker_dao):
    return WorkerBizLogic(worker_dao=worker_dao)


@pytest.fixture
def response_sync(settings, worker_bizlogic):
    return CustomResponseSync(settings=settings, worker_bizlogic=worker_bizlogic, logger=logging.getLogger(__name__))


@pytest.mark.asyncio
async def test_check_status_max_retry(response_sync):
    data = CustomDataSchema(status=WorkingStatus.MAX_RETRY, request_id="test_id")
    with pytest.raises(HTTPException) as exc_info:
        response_sync.check_status(data)
    assert exc_info.value.status_code == 500


@pytest.mark.asyncio
async def test_check_status_noretry_error(response_sync):
    data = CustomDataSchema(status=WorkingStatus.NORETRY_ERROR, request_id="test_id")
    with pytest.raises(HTTPException) as exc_info:
        response_sync.check_status(data)
    assert exc_info.value.status_code == 412


@pytest.mark.asyncio
async def test_check_status_ended_no_y(response_sync):
    data = CustomDataSchema(status=WorkingStatus.ENDED, Y={}, request_id="test_id")
    with pytest.raises(HTTPException) as exc_info:
        response_sync.check_status(data)
    assert exc_info.value.status_code == 500


@pytest.mark.asyncio
async def test_check_timeout_once(response_sync):
    start_time = datetime.now()
    with pytest.raises(HTTPException) as exc_info:
        response_sync.check_timeout(start_time, ResponseTimeout.ONCE)
    assert exc_info.value.status_code == 102


@pytest.mark.asyncio
async def test_check_timeout_forever(response_sync):
    start_time = datetime.now()
    assert response_sync.check_timeout(start_time, ResponseTimeout.FOREVER) == True


@pytest.mark.asyncio
async def test_check_timeout_expired(response_sync):
    start_time = datetime(2020, 1, 1)
    with pytest.raises(HTTPException) as exc_info:
        response_sync.check_timeout(start_time, 60)
    assert exc_info.value.status_code == 408


@pytest.mark.asyncio
async def test_response_sync_data_not_found(response_sync, mocker):
    mocker.patch.object(response_sync, "get_result", return_value=None)

    with pytest.raises(HTTPException) as exc_info:
        await response_sync.response_sync_impl("test_request_id", ResponseTimeout.ONCE)
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_response_sync_success(response_sync, mocker):
    test_data = CustomDataSchema(
        status=WorkingStatus.ENDED, Y={"result": "success"}, value="test_value", request_id="test_request_id"
    )
    mocker.patch.object(response_sync, "get_result", return_value=test_data)

    result = await response_sync.response_sync_impl("test_request_id", ResponseTimeout.ONCE)
    assert result == test_data
