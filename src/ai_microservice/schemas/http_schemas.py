from typing import Generic, TypeVar, Union

from pydantic import BaseModel

T = TypeVar("T")


class HttpResponse(BaseModel, Generic[T]):
    result: Union[T, None]
