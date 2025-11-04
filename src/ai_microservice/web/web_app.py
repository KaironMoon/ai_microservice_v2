import logging
from dataclasses import dataclass, field
from typing import Any, Optional

from ..common.base_class import BaseClass
from ..common.logger import get_logger
from ..settings import WebAppSettings


@dataclass
class WebApp(BaseClass):
    settings: WebAppSettings
    logger: Optional[logging.Logger] = field(default=None)

    def __post_init__(self):
        super().__post_init__()
        if self.logger is None:
            self.logger = get_logger(__name__)

    def run(self, app: str = "main:create_app", **kwargs: Any) -> None:
        import uvicorn

        if self.logger:
            self.logger.info(
                f"Web server started at {self.settings.web_server.host}:{self.settings.web_server.port}",
                extra={"env": self.settings.env},
            )

        settings = {
            **self.settings.web_server.model_dump(),
            **kwargs,
        }

        if self.logger:
            self.logger.info("settings", extra={"settings": settings})

        config = uvicorn.Config(
            app=app,
            **settings,
        )
        server = uvicorn.Server(config)
        server.run()
