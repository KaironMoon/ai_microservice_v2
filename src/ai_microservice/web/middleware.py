from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..types.environments import Environments


def apply_middleware(app: FastAPI, env: str = Environments.DEV, only_cors: bool = True) -> FastAPI:
    if env != Environments.PROD and only_cors:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # Allows all origins
            allow_credentials=True,
            allow_methods=["*"],  # Allows all methods
            allow_headers=["*"],  # Allows all headers
        )
    return app
