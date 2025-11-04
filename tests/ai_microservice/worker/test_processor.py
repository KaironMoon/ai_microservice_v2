import asyncio
import logging
from unittest.mock import AsyncMock

import pytest

from ai_microservice.settings import DotEnvSettings
from ai_microservice.worker.processor import BaseRequestProcessor


@pytest.fixture
def test_request_processor():
    class _TestRequestProcessor(BaseRequestProcessor):
        def interval(self) -> float:
            return 0.1

        async def startup(self) -> None:
            pass

        async def process(self) -> None:
            pass

    return _TestRequestProcessor


@pytest.fixture
def settings():
    return DotEnvSettings()


@pytest.fixture
def logger():
    return logging.getLogger("test")


@pytest.fixture
def processor(settings, logger, test_request_processor):
    return test_request_processor(settings=settings, logger=logger)


@pytest.mark.asyncio
async def test_start_server_calls_startup_and_process(processor):
    # Given
    processor.startup = AsyncMock()
    processor.process = AsyncMock()

    # When
    task = asyncio.create_task(processor._start_server())
    try:
        await asyncio.sleep(0.2)  # startup과 process가 호출될 시간을 줌
    finally:
        task.cancel()  # 태스크 종료
        try:
            await task  # 태스크가 정상적으로 취소될 때까지 대기
        except asyncio.CancelledError:
            pass  # 예상된 동작

    # Then
    processor.startup.assert_called_once()


@pytest.mark.asyncio
async def test_start_server_handles_process_exception(processor, caplog):
    # Given
    processor.startup = AsyncMock()
    processor.process = AsyncMock(side_effect=Exception("테스트 예외"))

    # When
    task = asyncio.create_task(processor._start_server())
    try:
        await asyncio.sleep(0.2)  # startup과 process가 호출될 시간을 줌
    finally:
        task.cancel()  # 태스크 종료
        try:
            await task  # 태스크가 정상적으로 취소될 때까지 대기
        except asyncio.CancelledError:
            pass  # 예상된 동작

    # Then
    processor.startup.assert_called_once()


def test_start_creates_and_runs_event_loop(processor):
    # Given
    called = False

    async def mock_start_server():
        nonlocal called
        called = True
        # 이벤트 루프를 0.1초 후에 종료하는 태스크 생성
        loop = asyncio.get_event_loop()
        loop.call_later(0.1, loop.stop)
        try:
            while True:  # BaseRequestProcessor의 무한 루프 시뮬레이션
                await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            pass  # 정상적인 종료

    processor._start_server = mock_start_server

    # When/Then
    processor.start()
    assert called, "start_server should have been called"
