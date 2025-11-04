from dataclasses import dataclass
from typing import List, Optional

import pytest
from pydantic import BaseModel, ConfigDict
from pytest_mock import MockerFixture

from ai_microservice.bizlogic.worker_bizlogic import WorkerBizLogic
from ai_microservice.dao import WorkerDao
from ai_microservice.schemas import BaseDataSchema
from ai_microservice.types import WorkingStatus


# 테스트를 위한 더미 데이터 스키마
class MockDataSchema(BaseDataSchema):
    model_config = ConfigDict(arbitrary_types_allowed=True)  # WorkingStatus enum 허용

    request_id: str
    status: str
    X_key: Optional[str] = None


# 테스트를 위한 구체적인 WorkerBizLogic 구현
class MockWorkerBizLogic(WorkerBizLogic):
    clsDataSchema = MockDataSchema

    async def insert_result_logs(self, data_list: List[MockDataSchema]) -> int:
        return len(data_list)

    async def remove_worker_data(self, data_list: List[MockDataSchema]) -> int:
        return len(data_list)

    async def insert_error_logs(self) -> None:
        pass


@pytest.fixture
def worker_dao(mocker: MockerFixture) -> WorkerDao:
    return mocker.Mock(spec=WorkerDao)


@pytest.fixture
def worker_bizlogic(worker_dao: WorkerDao) -> MockWorkerBizLogic:
    return MockWorkerBizLogic(worker_dao=worker_dao)


@pytest.mark.asyncio
async def test_create_index(worker_bizlogic: MockWorkerBizLogic):
    await worker_bizlogic.create_index()
    worker_bizlogic.worker_dao.create_index.assert_called_once()


@pytest.mark.asyncio
async def test_get_status(worker_bizlogic: MockWorkerBizLogic):
    request_id = "test_id"
    expected_status = WorkingStatus.WORKING  # enum 값 대신 문자열 사용
    worker_bizlogic.worker_dao.get_status.return_value = expected_status

    result = await worker_bizlogic.get_status(request_id)

    assert result == expected_status
    worker_bizlogic.worker_dao.get_status.assert_called_once_with(request_id)


@pytest.mark.asyncio
async def test_set_status(worker_bizlogic: MockWorkerBizLogic):
    test_data = MockDataSchema(
        request_id="test_id",
        status=WorkingStatus.ENDED,  # enum 값 대신 문자열 사용
        X_key="test_key",
    )
    await worker_bizlogic.set_status(test_data)
    worker_bizlogic.worker_dao.set_status.assert_called_once_with(test_data)


@pytest.mark.asyncio
async def test_get_list_by_status(worker_bizlogic: MockWorkerBizLogic):
    status_list = [WorkingStatus.REQUEST, WorkingStatus.WORKING]
    page_size = 10
    expected_data = [
        MockDataSchema(request_id="1", status=WorkingStatus.REQUEST, X_key="key1"),
        MockDataSchema(request_id="2", status=WorkingStatus.WORKING, X_key="key2"),
    ]
    worker_bizlogic.worker_dao.get_list_by_status.return_value = expected_data

    result = await worker_bizlogic.get_list_by_status(MockDataSchema, status_list, page_size)

    assert result == expected_data
    worker_bizlogic.worker_dao.get_list_by_status.assert_called_once_with(MockDataSchema, status_list, page_size)


@pytest.mark.asyncio
async def test_lock_unlock(worker_bizlogic: MockWorkerBizLogic):
    request_id = "test_id"
    worker_bizlogic.worker_dao.lock.return_value = True

    # 락 테스트
    result = await worker_bizlogic.lock(request_id)
    assert result is True
    worker_bizlogic.worker_dao.lock.assert_called_once_with(request_id)

    # 언락 테스트
    await worker_bizlogic.unlock(request_id)
    worker_bizlogic.worker_dao.unlock.assert_called_once_with(request_id)


@pytest.mark.asyncio
async def test_get_info_by_request_id(worker_bizlogic: MockWorkerBizLogic):
    request_id = "test_id"
    expected_data = MockDataSchema(
        request_id=request_id,
        status=WorkingStatus.ENDED,
        X_key="test_key",
    )
    worker_bizlogic.worker_dao.get_info_by_request_id.return_value = expected_data

    result = await worker_bizlogic.get_info_by_request_id(MockDataSchema, request_id)

    assert result == expected_data
    worker_bizlogic.worker_dao.get_info_by_request_id.assert_called_once_with(MockDataSchema, request_id)


@pytest.mark.asyncio
async def test_error_handling(worker_bizlogic: MockWorkerBizLogic):
    test_data = MockDataSchema(
        request_id="test_id",
        status=WorkingStatus.ERROR,  # enum 값 대신 문자열 사용
        X_key="test_key",
    )

    # set_error 테스트
    await worker_bizlogic.set_error(test_data)
    worker_bizlogic.worker_dao.set_error.assert_called_once_with(test_data)

    # add_error_logs 테스트
    await worker_bizlogic.add_error_logs(test_data)
    worker_bizlogic.worker_dao.add_error_logs.assert_called_once_with(test_data)
