import os

import pytest

from ai_microservice.settings.settings import (
    DotEnvSettings,
    MongoSetting,
    RedisSetting,
    WebAppSettings,
    WebServerSetting,
)
from ai_microservice.types.environments import Environments


def test_web_server_settings_default_values():
    settings = WebServerSetting()
    assert settings.host == "0.0.0.0"
    assert settings.port == 8000
    assert settings.debug is True
    assert settings.reload is True
    assert settings.workers == 1
    assert settings.log_level == "trace"


def test_redis_settings_default_values():
    settings = RedisSetting()
    assert settings.host == "localhost"
    assert settings.port == 6379
    assert settings.db == 0
    assert settings.base_key == "localhost"
    assert settings.lock_expire_time == 60


def test_mongo_settings_default_values():
    settings = MongoSetting()
    assert settings.url == "mongodb://rootuser:rootpassword@localhost:27017"
    assert settings.db == "ai_microservice"
    assert settings.result_logs_collection == "result_logs"
    assert settings.error_logs_collection == "error_logs"


def test_dotenv_settings_env_override():
    os.environ["TEST_VALUE"] = "override_value"
    settings = DotEnvSettings(env=Environments.DEV)
    assert settings.env == Environments.DEV
    del os.environ["TEST_VALUE"]


def test_webapp_settings():
    settings = WebAppSettings()
    assert isinstance(settings.web_server, WebServerSetting)
    assert settings.sleep_response_sync == 0.5
