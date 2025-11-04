from pydantic import ConfigDict

from ai_microservice.schemas import BaseDataSchema


# 테스트용 스키마 클래스
class MockDataSchema(BaseDataSchema):
    test_field: str = ""
    model_config = ConfigDict(arbitrary_types_allowed=True)
