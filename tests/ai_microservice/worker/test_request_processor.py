import copy  # 상단에 import 추가
import traceback
from typing import Optional
from unittest.mock import AsyncMock, MagicMock

import pytest

from ai_microservice.exceptions import NoRetryError
from ai_microservice.schemas import BaseDataSchema
from ai_microservice.types import WorkingStatus
from ai_microservice.worker.request_processor import BaseRequestProcessor


# @pytest.mark.skip(reason="This is a base class for testing")
class _TestDataSchema(BaseDataSchema):
    X: Optional[dict] = None
    Y: Optional[dict] = None


# @pytest.mark.skip(reason="This is a base class for testing")
class _TestRequestProcessor(BaseRequestProcessor[_TestDataSchema]):
    async def startup(self) -> None:
        await self.worker_bizlogic.create_index()

    async def make_X_data(self, data: _TestDataSchema) -> _TestDataSchema:
        data.X = {"test": "x_data"}
        return data

    async def make_Y_data(self, data: _TestDataSchema) -> _TestDataSchema:
        data.Y = {"test": "y_data"}
        return data

    async def max_retry_error(self, data: _TestDataSchema) -> _TestDataSchema:
        data.status = WorkingStatus.MAX_RETRY
        return data

    async def get_worker_data(self) -> list[_TestDataSchema]:
        return []


@pytest.fixture
def settings():
    settings_mock = MagicMock()
    settings_mock.process.max_retry = 3
    settings_mock.process.batch_size = 1
    settings_mock.worker_count = 1
    return settings_mock


@pytest.fixture
def logger():
    return MagicMock()


@pytest.fixture
def worker_bizlogic():
    bizlogic = AsyncMock()
    return bizlogic


@pytest.fixture
async def processor(settings, logger, worker_bizlogic):
    return _TestRequestProcessor(settings, logger, worker_bizlogic)


@pytest.mark.asyncio
async def test_save_X_data(processor):
    data = _TestDataSchema(request_id="test_id", status=WorkingStatus.REQUEST)
    result = await processor.save_X_data(data)

    assert result.X == {"test": "x_data"}
    processor.worker_bizlogic.set_X.assert_called_once()


@pytest.mark.asyncio
async def test_save_Y_data(processor):
    data = _TestDataSchema(request_id="test_id", status=WorkingStatus.REQUEST)
    result = await processor.save_Y_data(data)

    assert result.Y == {"test": "y_data"}
    assert result.status == WorkingStatus.ENDED
    processor.worker_bizlogic.set_Y.assert_called_once()


@pytest.mark.asyncio
async def test_process_items_success(processor):
    data = _TestDataSchema(request_id="test_id", status=WorkingStatus.REQUEST, retry_count=0)

    await processor.process_items(data)

    assert data.status == WorkingStatus.ENDED
    assert data.X == {"test": "x_data"}
    assert data.Y == {"test": "y_data"}


@pytest.mark.asyncio
async def test_process_items_max_retry(processor):
    data = _TestDataSchema(request_id="test_id", status=WorkingStatus.REQUEST, retry_count=4)

    await processor.process_items(data)

    assert data.status == WorkingStatus.MAX_RETRY


@pytest.mark.asyncio
async def test_process_items_no_retry_error(processor):
    data = _TestDataSchema(
        request_id="test_id",
        status=WorkingStatus.REQUEST,
        retry_count=0,
        error=None,  # 명시적으로 초기화
    )

    error_traceback = traceback.format_exc()
    processor.make_X_data = AsyncMock(side_effect=NoRetryError("test error", error_traceback))

    await processor.process_items(data)

    assert data.status == WorkingStatus.NORETRY_ERROR
    assert data.error is not None  # None 체크 추가
    assert data.error["error_type"] == "noretry_error"


@pytest.mark.asyncio
async def test_locked_batch(processor):
    test_data = [_TestDataSchema(request_id=f"test_{i}", status=WorkingStatus.REQUEST) for i in range(3)]

    # Mock 응답 설정 개선
    processor.worker_bizlogic.get_status = AsyncMock(return_value=WorkingStatus.REQUEST)
    processor.worker_bizlogic.lock = AsyncMock(return_value=True)
    processor.worker_bizlogic.unlock = AsyncMock(return_value=True)

    # 배치 처리 결과 수집
    batches = []
    async for batch in processor.locked_batch(test_data, 2):
        assert isinstance(batch, list)
        batches.append(copy.deepcopy(batch))  # deepcopy로 batch 복사

    # 배치 결과 검증
    assert len(batches) == 2
    assert len(batches[0]) == 2  # 첫 번째 배치는 2개
    assert len(batches[1]) == 1  # 두 번째 배치는 1개

    # Mock 호출 검증
    assert processor.worker_bizlogic.get_status.call_count == 3
    assert processor.worker_bizlogic.lock.call_count == 3
