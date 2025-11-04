from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import aiohttp
import pytest
from bson import Binary

from ai_microservice.common.utils import (
    add_second,
    batch,
    create_error_detail,
    get_hash_file_name,
    get_hash_from_dict,
    get_minified_json_string,
    get_siphash_value,
    is_valid_uuid,
    make_request_id,
    notify_callback_url,
    str_to_uuid_binary,
    timestamp_to_datetime_str,
)
from ai_microservice.types.working_status import WorkingStatus


def test_make_request_id():
    request_id = make_request_id()
    assert isinstance(request_id, str)
    assert is_valid_uuid(request_id)


def test_get_siphash_value():
    test_text = "테스트 텍스트"
    hash_value = get_siphash_value(test_text)
    assert isinstance(hash_value, str)
    assert len(hash_value) > 0


def test_get_hash_file_name():
    test_data = "테스트 데이터".encode("utf-8")
    original_filename = "test.txt"
    hash_filename = get_hash_file_name(test_data, original_filename)
    assert isinstance(hash_filename, str)
    assert hash_filename.endswith(".txt")


def test_add_second():
    start_time = datetime(2024, 1, 1, 12, 0, 0)
    added_timestamp = add_second(start_time, 60)
    assert isinstance(added_timestamp, float)
    expected_time = datetime(2024, 1, 1, 12, 1, 0).timestamp()
    assert added_timestamp == expected_time


def test_str_to_uuid_binary():
    test_uuid = "123e4567-e89b-12d3-a456-426614174000"
    binary_uuid = str_to_uuid_binary(test_uuid)

    # Binary 객체 타입 확인
    assert isinstance(binary_uuid, Binary)

    # Binary 데이터를 UUID로 변환하여 비교
    original_uuid = UUID(test_uuid)
    converted_uuid = UUID(bytes=binary_uuid)
    assert converted_uuid == original_uuid


@pytest.mark.parametrize(
    "test_uuid,expected",
    [
        ("123e4567-e89b-12d3-a456-426614174000", True),
        ("invalid-uuid", False),
        ("123456789", False),
    ],
)
def test_is_valid_uuid(test_uuid, expected):
    assert is_valid_uuid(test_uuid) == expected


def test_create_error_detail():
    test_data = {
        "request_id": "123e4567-e89b-12d3-a456-426614174000",
        "status": "ERROR",
        "error": {
            "error_message": "테스트 에러",
            "error_name": "TestError",
            "error_type": "TEST",
        },
    }
    detail = create_error_detail(test_data)
    assert detail["request_id"] == test_data["request_id"]
    assert detail["status"] == test_data["status"]
    assert detail["error"]["error_message"] == test_data["error"]["error_message"]


@pytest.mark.parametrize(
    "input_list,batch_size,expected_batches",
    [
        ([1, 2, 3, 4, 5], 2, [[1, 2], [3, 4], [5]]),
        ([1, 2, 3], 1, [[1], [2], [3]]),
        ([], 2, []),
    ],
)
def test_batch(input_list, batch_size, expected_batches):
    result = list(batch(input_list, batch_size))
    assert result == expected_batches


def test_get_minified_json_string():
    test_dict = {"b": 2, "a": 1, "c": {"e": 5, "d": 4}}
    minified = get_minified_json_string(test_dict)
    expected = '{"a":1,"b":2,"c":{"d":4,"e":5}}'
    assert minified == expected


def test_get_hash_from_dict():
    test_dict = {"test": "데이터", "number": 123}
    hash_value = get_hash_from_dict(test_dict)
    assert isinstance(hash_value, str)
    assert len(hash_value) > 0


def test_timestamp_to_datetime_str():
    timestamp = 1704067200.0  # 2024-01-01 09:00:00
    datetime_str = timestamp_to_datetime_str(timestamp)
    assert isinstance(datetime_str, str)
    assert datetime_str.startswith("2024-01-01 09:00:00")


# @pytest.mark.asyncio
# async def test_notify_callback_url_success():
#     test_data = {
#         "request_id": "123e4567-e89b-12d3-a456-426614174000",
#         "status": WorkingStatus.ENDED,
#         "callback_url": "http://test.com/callback",
#         "result": {"key": "value"},
#     }

#     expected_response = {"status": "success"}

#     # response mock 설정
#     mock_response = AsyncMock()
#     mock_response.ok = True
#     mock_response.json = AsyncMock(return_value=expected_response)

#     # post 메서드의 반환값으로 사용될 context manager mock 설정
#     mock_context = AsyncMock()
#     mock_context.__aenter__.return_value = mock_response
#     mock_context.__aexit__.return_value = None

#     # session mock 설정
#     mock_session = AsyncMock()
#     mock_session.post = AsyncMock(return_value=mock_context)

#     # ClientSession 생성자 mock 설정
#     mock_client_session = AsyncMock()
#     mock_client_session.__aenter__.return_value = mock_session
#     mock_client_session.__aexit__.return_value = None

#     with patch("aiohttp.ClientSession", return_value=mock_client_session):
#         result = await notify_callback_url(test_data)

#         assert result == expected_response
#         mock_session.post.assert_called_once_with(test_data["callback_url"], json=test_data)


# @pytest.mark.asyncio
# async def test_notify_callback_url_error_status():
#     test_data = {
#         "request_id": "123e4567-e89b-12d3-a456-426614174000",
#         "status": WorkingStatus.ERROR,
#         "callback_url": "http://test.com/callback",
#         "error": {"error_message": "테스트 에러", "error_name": "TestError", "error_type": "TEST"},
#     }

#     expected_detail = create_error_detail(test_data)
#     expected_response = {"status": "received"}

#     # response mock 설정
#     mock_response = AsyncMock()
#     mock_response.ok = True
#     mock_response.json = AsyncMock(return_value=expected_response)

#     # post 메서드의 반환값으로 사용될 context manager mock 설정
#     mock_context = AsyncMock()
#     mock_context.__aenter__.return_value = mock_response
#     mock_context.__aexit__.return_value = None

#     # session mock 설정
#     mock_session = AsyncMock()
#     mock_session.post = AsyncMock(return_value=mock_context)

#     # ClientSession 생성자 mock 설정
#     mock_client_session = AsyncMock()
#     mock_client_session.__aenter__.return_value = mock_session
#     mock_client_session.__aexit__.return_value = None

#     with patch("aiohttp.ClientSession", return_value=mock_client_session):
#         result = await notify_callback_url(test_data)

#         assert result == expected_response
#         mock_session.post.assert_called_once_with(test_data["callback_url"], json=expected_detail)


# @pytest.mark.asyncio
# async def test_notify_callback_url_http_error():
#     test_data = {
#         "request_id": "123e4567-e89b-12d3-a456-426614174000",
#         "status": WorkingStatus.ENDED,
#         "callback_url": "http://test.com/callback",
#     }

#     # response mock 설정
#     mock_response = AsyncMock()
#     mock_response.ok = False
#     mock_response.raise_for_status = AsyncMock(side_effect=aiohttp.ClientError("HTTP Error"))

#     # post 메서드의 반환값으로 사용될 context manager mock 설정
#     mock_context = AsyncMock()
#     mock_context.__aenter__.return_value = mock_response
#     mock_context.__aexit__.return_value = None

#     # session mock 설정
#     mock_session = AsyncMock()
#     mock_session.post = AsyncMock(return_value=mock_context)

#     # ClientSession 생성자 mock 설정
#     mock_client_session = AsyncMock()
#     mock_client_session.__aenter__.return_value = mock_session
#     mock_client_session.__aexit__.return_value = None

#     with patch("aiohttp.ClientSession", return_value=mock_client_session):
#         with pytest.raises(aiohttp.ClientError):
#             await notify_callback_url(test_data)


@pytest.mark.asyncio
async def test_notify_callback_url_no_callback():
    test_data = {"request_id": "123e4567-e89b-12d3-a456-426614174000", "status": WorkingStatus.ENDED}

    result = await notify_callback_url(test_data)
    assert result is None
