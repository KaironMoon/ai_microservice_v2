import uuid

from bson import Binary

from ai_microservice.schemas.schemas import BaseDataSchema, BaseRequestDataSchema


def test_base_request_data_schema():
    request_id = str(uuid.uuid4())
    data = {"request_id": request_id, "callback_url": "http://test.com", "X_key": "test_key"}
    schema = BaseRequestDataSchema.from_dict(data)
    assert schema.request_id == request_id
    assert schema.callback_url == "http://test.com"
    assert schema.X_key == "test_key"


def test_base_data_schema():
    request_id = uuid.uuid4()
    binary_uuid = Binary.from_uuid(request_id)

    data = {
        "request_id": binary_uuid,
        "status": "pending",
        "retry_count": 0,
        "callback_url": "http://test.com",
        "request_data": {"key": "value"},
        "X": {"input": "test"},
        "Y": {"output": "result"},
    }

    schema = BaseDataSchema.from_dict(data)
    assert schema.request_id == str(request_id)
    assert schema.status == "pending"
    assert schema.retry_count == 0
    assert schema.callback_url == "http://test.com"
    assert schema.request_data == {"key": "value"}
    assert schema.X == {"input": "test"}
    assert schema.Y == {"output": "result"}


def test_base_data_schema_mongo_dump():
    request_id = str(uuid.uuid4())
    data = {"request_id": request_id, "status": "pending", "retry_count": 0}

    schema = BaseDataSchema(**data)
    mongo_data = schema.model_dump_for_mongo()

    assert isinstance(mongo_data["request_id"], Binary)
    assert mongo_data["request_id"].as_uuid() == uuid.UUID(request_id)
