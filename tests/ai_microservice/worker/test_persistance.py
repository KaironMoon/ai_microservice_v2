from unittest.mock import AsyncMock, Mock

import pytest
from pydantic import ConfigDict

from ai_microservice.schemas import BaseDataSchema
from ai_microservice.settings import PersistanceSettings, ProcessSetting
from ai_microservice.types import WorkingStatus
from ai_microservice.worker.persistance import BasePersistance


class MockDataSchema(BaseDataSchema):
    test_field: str = ""
    model_config = ConfigDict(arbitrary_types_allowed=True)


# 테스트용 Persistance 클래스를 테스트 함수 내부로 이동
@pytest.fixture
def test_persistance_class():
    class TestPersistance(BasePersistance[MockDataSchema]):
        async def insert_error_logs(self) -> None:
            pass

    return TestPersistance


@pytest.fixture
def process_settings():
    return ProcessSetting(page_size=10)


@pytest.fixture
def persistance_settings(process_settings):
    return PersistanceSettings(env="test", persistance_interval=1, process=process_settings)


@pytest.fixture
def mock_worker_bizlogic():
    mock = AsyncMock()
    mock.create_index = AsyncMock()
    mock.get_list_by_status = AsyncMock()
    mock.insert_result_logs = AsyncMock()
    return mock


@pytest.fixture
def mock_logger():
    return Mock()


@pytest.fixture
def persistance(persistance_settings, mock_worker_bizlogic, mock_logger, test_persistance_class):
    return test_persistance_class(
        settings=persistance_settings, worker_bizlogic=mock_worker_bizlogic, logger=mock_logger
    )


@pytest.mark.asyncio
async def test_startup(persistance, mock_worker_bizlogic):
    await persistance.startup()
    mock_worker_bizlogic.create_index.assert_called_once()


@pytest.mark.asyncio
async def test_get_worker_data(persistance, mock_worker_bizlogic):
    test_data = [MockDataSchema(test_field="test", request_id="test_request_id", status=WorkingStatus.ENDED)]
    mock_worker_bizlogic.get_list_by_status.return_value = test_data

    result = await persistance.get_worker_data()

    mock_worker_bizlogic.get_list_by_status.assert_called_once_with(
        clsDataSchema=MockDataSchema,
        status=[WorkingStatus.ENDED, WorkingStatus.MAX_RETRY, WorkingStatus.NORETRY_ERROR],
        page_size=10,
    )
    assert result == test_data


@pytest.mark.asyncio
async def test_insert_result_logs(persistance, mock_worker_bizlogic):
    test_data = [MockDataSchema(test_field="test", request_id="test_request_id", status=WorkingStatus.ENDED)]
    mock_worker_bizlogic.insert_result_logs.return_value = 1

    result = await persistance.insert_result_logs(test_data)

    mock_worker_bizlogic.insert_result_logs.assert_called_once_with(test_data)
    assert result == 1


@pytest.mark.asyncio
async def test_process_with_data(persistance, mock_worker_bizlogic):
    test_data = [MockDataSchema(test_field="test", request_id="test_request_id", status=WorkingStatus.ENDED)]
    mock_worker_bizlogic.get_list_by_status.return_value = test_data
    mock_worker_bizlogic.insert_result_logs.return_value = 1

    result = await persistance.process()

    assert result == test_data
    mock_worker_bizlogic.get_list_by_status.assert_called_once_with(
        clsDataSchema=MockDataSchema,
        status=[WorkingStatus.ENDED, WorkingStatus.MAX_RETRY, WorkingStatus.NORETRY_ERROR],
        page_size=10,
    )
    mock_worker_bizlogic.insert_result_logs.assert_called_once_with(test_data)


@pytest.mark.asyncio
async def test_process_with_no_data(persistance, mock_worker_bizlogic):
    mock_worker_bizlogic.get_list_by_status.return_value = []

    result = await persistance.process()

    assert result == []
    mock_worker_bizlogic.get_list_by_status.assert_called_once()
    mock_worker_bizlogic.insert_result_logs.assert_not_called()


@pytest.mark.asyncio
async def test_process_warning_on_count_mismatch(persistance, mock_worker_bizlogic, mock_logger):
    test_data = [
        MockDataSchema(test_field="test1", request_id="test_request_id_1", status=WorkingStatus.ENDED),
        MockDataSchema(test_field="test2", request_id="test_request_id_2", status=WorkingStatus.ENDED),
    ]
    mock_worker_bizlogic.get_list_by_status.return_value = test_data
    mock_worker_bizlogic.insert_result_logs.return_value = 1  # 의도적으로 불일치하게 설정

    await persistance.process()

    mock_logger.warning.assert_called_once()
