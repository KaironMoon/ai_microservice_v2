from datetime import datetime
from typing import Any, Dict, Literal, Optional, Union
from uuid import UUID

from bson import Binary
from pydantic import BaseModel
from pydantic.main import IncEx
from typing_extensions import Self

from ..common.utils import str_to_uuid_binary


class BaseSchema(BaseModel):
    @classmethod
    def from_dict(cls, data: Dict) -> Self:
        for key, value in data.items():
            if isinstance(value, Binary):
                data[key] = str(value.as_uuid())
            if isinstance(value, UUID):
                data[key] = str(value)

        return cls(**data)


class BaseRequestDataSchema(BaseSchema):
    request_id: Union[str, int]
    callback_url: Optional[str] = None
    X_key: Optional[str] = None


class BaseDataSchema(BaseSchema):
    request_id: Union[str, int]
    callback_url: Optional[str] = None
    status: str
    retry_count: int = 0
    error: Optional[Dict] = None
    created_time: Optional[float] = None
    updated_time: Optional[float] = None
    request_data: Optional[Dict] = None
    X: Optional[Dict] = None
    Log: Optional[Dict] = None
    Y: Optional[Dict] = None

    def model_dump_for_mongo(
        self,
        *,
        mode: Literal["json", "python"] = "python",
        include: Optional[IncEx] = None,
        exclude: Optional[IncEx] = None,
        context: Optional[Dict[str, Any]] = None,
        by_alias: bool = False,
        exclude_unset: bool = False,
        exclude_defaults: bool = False,
        exclude_none: bool = False,
        round_trip: bool = False,
        warnings: Union[bool, Literal["none", "warn", "error"]] = True,
        serialize_as_any: bool = False,
    ) -> Dict:
        data = self.model_dump(
            mode=mode,
            include=include,
            exclude=exclude,
            context=context,
            by_alias=by_alias,
            exclude_unset=exclude_unset,
            exclude_defaults=exclude_defaults,
            exclude_none=exclude_none,
            round_trip=round_trip,
            warnings=warnings,
            serialize_as_any=serialize_as_any,
        )
        if isinstance(data, Dict):
            request_id: Union[str, None] = data.get("request_id")
            if request_id and isinstance(request_id, str):
                data["request_id"] = str_to_uuid_binary(request_id)

        return data


class BaseTableSchema(BaseSchema):
    class Config:
        from_attributes = True


class ResultLogsTableSchema(BaseTableSchema):
    request_id: int
    callback_url: Optional[str] = None
    status: str
    retry_count: int = 0
    error: Optional[dict] = None
    request_data: dict

    X: Optional[dict] = None
    Log: Optional[dict] = None
    Y: Optional[dict] = None

    created_at: datetime
    updated_at: datetime


class ErrorLogsTableSchema(BaseTableSchema):
    error_id: int
    request_id: int
    callback_url: Optional[str] = None
    status: str
    retry_count: int = 0
    error: Optional[dict] = None
    request_data: dict

    X: Optional[dict] = None
    Log: Optional[dict] = None
    Y: Optional[dict] = None

    created_at: datetime
    updated_at: datetime
