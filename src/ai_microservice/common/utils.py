import json
import os
import re
from datetime import datetime, timedelta
from typing import Any, Dict, Iterator, List, TypeVar, Union
from uuid import UUID

import aiohttp
import siphashc
import uuid_utils as uuid
from bson import Binary, UuidRepresentation

from ..types.working_status import WorkingStatus


def make_request_id() -> str:
    uuid_key = str(uuid.uuid7())
    return uuid_key


def get_siphash_value(text: str) -> str:
    default_hash_key = UUID("57b2a58a65e847d48ac0091add87e9e1")
    hash_key = os.environ.get("UUID_HASH_KEY", None)
    if hash_key is None:
        hash_key = default_hash_key.bytes
    elif len(hash_key) == 32 or len(hash_key) == 36:
        hash_key = UUID(hash_key).bytes

    hash_value = siphashc.siphash(hash_key, text)

    return format(hash_value, "X")


def get_siphash_value_from_bytes(byte_data: bytes) -> str:
    default_hash_key = UUID("57b2a58a65e847d48ac0091add87e9e1")
    hash_key = os.environ.get("UUID_HASH_KEY", None)
    if hash_key is None:
        hash_key = default_hash_key.bytes
    elif len(hash_key) == 32 or len(hash_key) == 36:
        hash_key = UUID(hash_key).bytes

    hash_value = siphashc.siphash(hash_key, byte_data)

    return format(hash_value, "X")


def get_hash_file_name(byte_data: bytes, original_file_name: str) -> str:
    hash_value = get_siphash_value(byte_data.decode("utf-8"))
    _, file_ext = os.path.splitext(original_file_name)
    hash_file_name = f"{hash_value}{file_ext}"
    return hash_file_name


def add_second(start_time: datetime, second: float) -> float:
    return (start_time + timedelta(0, second)).timestamp()


def str_to_uuid_binary(uuid_str: str) -> Binary:
    uid = UUID(uuid_str)
    return Binary.from_uuid(uid, uuid_representation=UuidRepresentation.STANDARD)


def is_valid_uuid(string: str) -> bool:
    uuid_pattern = re.compile(
        r"^[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}$", re.IGNORECASE
    )
    return bool(uuid_pattern.match(string))


def create_error_detail(data: Dict) -> Dict[str, Any]:
    detail = {"request_id": data["request_id"], "status": data["status"], "error": {}}
    error = data.get("error")
    if error:
        detail["error"] = {
            "error_message": error.get("error_message", ""),
            "error_name": error.get("error_name", ""),
            "error_type": error.get("error_type", ""),
        }

    return detail


async def notify_callback_url(data: Dict) -> Union[Dict, List, None]:
    callback_url = data.get("callback_url", None)
    if data.get("status", "") != WorkingStatus.ENDED and data.get("error"):
        data = create_error_detail(data)
    if callback_url:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(callback_url, json=data) as response:
                if response.ok:
                    return await response.json()

                response.raise_for_status()

    return None


T = TypeVar("T")


def batch(data: List[T], batch_size: int = 1) -> Iterator[List[T]]:
    total_count = len(data)
    for ndx in range(0, total_count, batch_size):
        yield data[ndx : min(ndx + batch_size, total_count)]


def get_minified_json_string(document: Dict) -> str:
    json_string = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    return json_string


def get_hash_from_dict(document: Dict) -> str:
    minified_json_string = get_minified_json_string(document)
    hash_key = get_siphash_value(minified_json_string)

    return hash_key


def get_hash_int_from_dict(document: Dict) -> int:
    minified_json_string = get_minified_json_string(document)
    hash_key = get_siphash_value(minified_json_string)

    return int(hash_key, 16)


def timestamp_to_datetime_str(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp).isoformat(sep=" ", timespec="microseconds")
