import os
from typing import List, Optional

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware, DispatchFunction, RequestResponseEndpoint
from starlette.responses import Response
from starlette.types import ASGIApp


class BrowserRouterMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app: ASGIApp,
        dispatch: Optional[DispatchFunction] = None,
        frontend_template: Optional[Jinja2Templates] = None,
        service_paths: List[str] = ["/api/"],
    ) -> None:
        super().__init__(app, dispatch)
        self.frontend_template = frontend_template
        self.service_paths = service_paths

    def is_service_path(self, url_path: str):
        for service_path in self.service_paths:
            if url_path[: len(service_path)] == service_path:
                return True
        return False

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        if self.frontend_template:
            if not self.is_service_path(request.url.path):
                if response.status_code == 404:
                    return self.frontend_template.TemplateResponse("index.html", {"request": request})

        return response


def apply_frontend(app: FastAPI, frontend_dir: str = "frontend", path: str = "/", browser_router=True) -> FastAPI:
    if os.path.exists(frontend_dir):
        frontend_templates = Jinja2Templates(directory=f"{frontend_dir}/")

        @app.get(path)
        def frontend(request: Request):
            return frontend_templates.TemplateResponse("index.html", {"request": request})

        if browser_router:
            app.add_middleware(BrowserRouterMiddleware, frontend_template=frontend_templates)

        app.mount(path, app=StaticFiles(directory=f"./{frontend_dir}"))

    return app
