from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import AsyncIterator, Generic, Optional, Type, TypeVar

from aiohttp import ClientResponse, ClientSession
from pydantic import BaseModel

from ..common.base_class import BaseClass
from ..common.logger import get_logger
from ..settings import APIServiceSetting

T = TypeVar("T", bound=BaseModel)


logger = get_logger(__name__)


@dataclass(kw_only=True)
class BaseAPIService(Generic[T], BaseClass):
    apiservice_setting: APIServiceSetting
    response_model: Type[T] = field(init=False)

    def __post_init__(self):
        super().__post_init__()

    def __init_subclass__(cls) -> None:
        base = getattr(cls, "__orig_bases__", None)
        if base:
            base = base[0]
            if hasattr(base, "__args__"):
                _clsDataSchema = base.__args__[0]
                cls.response_model = _clsDataSchema

        return super().__init_subclass__()

    @asynccontextmanager
    async def session(self) -> AsyncIterator[ClientSession]:
        if self.apiservice_setting.base_url:
            self.apiservice_setting.session_args["base_url"] = self.apiservice_setting.base_url

        async with ClientSession(**self.apiservice_setting.session_args) as session:
            yield session

    @asynccontextmanager
    async def post(
        self, session: ClientSession, url: str, json: Optional[dict] = None
    ) -> AsyncIterator[ClientResponse]:
        async with session.post(url, json=json) as response:
            yield response

    @asynccontextmanager
    async def get(self, session: ClientSession, url: str) -> AsyncIterator[ClientResponse]:
        async with session.get(url) as response:
            yield response

    @asynccontextmanager
    async def put(self, session: ClientSession, url: str, json: Optional[dict] = None) -> AsyncIterator[ClientResponse]:
        async with session.put(url, json=json) as response:
            yield response

    @asynccontextmanager
    async def delete(self, session: ClientSession, url: str) -> AsyncIterator[ClientResponse]:
        async with session.delete(url) as response:
            yield response

    @asynccontextmanager
    async def request(
        self, session: ClientSession, url: str, json: Optional[dict] = None
    ) -> AsyncIterator[ClientResponse]:
        if self.apiservice_setting.http_method == "POST":
            body_data = {**self.apiservice_setting.default_body_data, **(json or {})}
            async with self.post(session, url, body_data) as response:
                yield response
        elif self.apiservice_setting.http_method == "GET":
            async with self.get(session, url) as response:
                yield response
        elif self.apiservice_setting.http_method == "PUT":
            body_data = {**self.apiservice_setting.default_body_data, **(json or {})}
            async with self.put(session, url, body_data) as response:
                yield response
        elif self.apiservice_setting.http_method == "DELETE":
            async with self.delete(session, url) as response:
                yield response
        else:
            raise Exception("invalid http method")

    async def _impl(self, json: Optional[dict] = None) -> T:
        async with self.session() as session:
            if not self.apiservice_setting.url:
                raise Exception("url is not set")

            async with self.request(session, self.apiservice_setting.url, json) as response:
                if response.ok:
                    result = await response.json()
                    return self.response_model.model_validate(result)
                else:
                    response.raise_for_status()

        raise Exception("failed to call api")

    async def __call__(self, json: Optional[dict] = None) -> T:
        return await self._impl(json)
