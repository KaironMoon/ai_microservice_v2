import os
from typing import Dict, Literal, Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from ..types.environments import Environments


class Setting(BaseSettings):
    model_config = SettingsConfigDict(
        extra="ignore",
    )


class WebServerSetting(Setting):
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    reload: bool = Field(default=True)
    workers: int = Field(default=1)
    log_level: str = Field(default="trace")


class RedisSetting(Setting):
    host: str = Field(default="localhost")
    port: int = Field(default=6379)
    db: int = Field(default=0)
    base_key: str = Field(default="localhost")
    lock_expire_time: int = Field(default=60)  # 1 minute
    data_expire_time: int = Field(default=60 * 60 * 24)  # 1 day


class MongoSetting(Setting):
    url: str = Field(default="mongodb://rootuser:rootpassword@localhost:27017")
    db: str = Field(default="ai_microservice")
    result_logs_collection: str = Field(default="result_logs")
    error_logs_collection: str = Field(default="error_logs")


class PostgreSQLSetting(Setting):
    conninfo: str = Field(default="postgresql://postgres:postgres@localhost:5432/postgres")
    min_size: int = Field(default=4)
    max_size: int = Field(default=8)
    name: Optional[str] = Field(default=None)
    timeout: float = Field(default=30.0)
    max_waiting: int = Field(default=0)
    max_lifetime: float = Field(default=60 * 60.0)
    max_idle: float = Field(default=10 * 60.0)
    reconnect_timeout: float = Field(default=5 * 60.0)
    num_workers: int = Field(default=3)
    kwargs: Dict = Field(
        default={
            "autocommit": False,
        }
    )
    open: bool = Field(default=False)


class SQLQuerySetting(Setting):
    get_info: str = Field(
        default="""SELECT
    id, created_at, updated_at, deleted_at
FROM
    sample_table
WHERE
    id = %(id)s;"""
    )
    get_list: str = Field(
        default="""SELECT
    id, created_at, updated_at, deleted_at
FROM
    sample_table
LIMIT %(limit)s OFFSET %(offset)s;"""
    )
    get_count: str = Field(default="""SELECT COUNT(*) as count FROM sample_table;""")
    insert: str = Field(
        default="""INSERT INTO sample_table (
    id, created_at, updated_at, deleted_at
) VALUES (
    %(id)s, %(created_at)s, %(updated_at)s, %(deleted_at)s
)
RETURNING *;
"""
    )
    update: str = Field(
        default="""UPDATE
    sample_table
SET
    updated_at = %(updated_at)s
WHERE
    id = %(id)s
RETURNING *;
"""
    )
    delete: str = Field(
        default="""DELETE FROM
    sample_table
WHERE
    id =  %(id)s;"""
    )


class MinioSetting(Setting):
    endpoint: str = Field(default="minio.deephigh.ai:9000")
    access_key: str = Field(default="minio")
    secret_key: str = Field(default="minio123")
    secure: bool = Field(default=True)
    bucket: str = Field(default="1111")
    local_file_path: str = Field(default="./data/files")


class QdrantSetting(Setting):
    host: str = Field(default="localhost")
    port: int = Field(default=6333)
    collection_name: str = Field(default="ai_microservice")


class APIServiceSetting(Setting):
    base_url: Optional[str] = Field(default=None)
    session_args: Dict = Field(default={"read_timeout": 60, "conn_timeout": 10})
    default_body_data: Dict = Field(default={})
    url: Optional[str] = Field(default=None)
    http_method: str = Field(default="POST")


class FileLoggerSetting(Setting):
    log_name: Optional[str] = Field(default=None)
    log_path: str = Field(default="./logs/ai_microservice.log")
    backup_count: int = Field(default=31)


class TracerSetting(Setting):
    service_name: str = Field(default="ai_microservice")
    langfuse_public_key: str = Field(default="pk-lf-4f19bce3-086d-4e88-b553-6a4857bbd530")
    langfuse_secret_key: str = Field(default="sk-lf-2f774878-caad-4665-9477-32b9e679eae1")
    langfuse_host: str = Field(default="http://4gpu2.deephigh.net:3000")

    otlp_max_retry_count: int = Field(default=2)
    otlp_batch_max_queue_size: int = Field(default=512)
    otlp_batch_max_export_batch_size: int = Field(default=64)
    otlp_batch_schedule_delay_millis: int = Field(default=5000)
    otlp_batch_export_timeout_millis: int = Field(default=10000)


class LangfusePromptSetting(Setting):
    name: str = Field(default="")
    version: Optional[int] = Field(default=None)
    label: Optional[str] = Field(default=None)
    type: Literal["chat", "text"] = Field(default="text")
    cache_ttl_seconds: Optional[int] = Field(default=None)
    max_retries: Optional[int] = Field(default=None)
    fetch_timeout_seconds: Optional[int] = Field(default=None)


class LLMSetting(Setting):
    # openai: dict = Field(
    #     default={
    #         "base_url": "https://api.openai.com/v1",
    #         "api_key": "",
    #     }
    # )

    # anthropic: dict = Field(
    #     default={
    #         "base_url": "",
    #         "api_key": "",
    #     }
    # )

    # azure_openai: dict = Field(
    #     default={
    #         "azure_endpoint": "",
    #         "api_key": "",
    #         "api_version": "",
    #         "azure_deployment": "",
    #     }
    # )

    # groq: dict = Field(
    #     default={
    #         "base_url": "",
    #         "api_key": "",
    #     }
    # )

    # google_gla: dict = Field(
    #     default={
    #         "base_url": "",
    #         "api_key": "",
    #     }
    # )
    openai: dict = Field(default={})
    anthropic: dict = Field(default={})
    azure_openai: dict = Field(default={})
    groq: dict = Field(default={})
    google_gla: dict = Field(default={})
    langfuse_prompt: LangfusePromptSetting = LangfusePromptSetting()


env = os.environ.get("ENV", Environments.DEV)


class DotEnvSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    env: str = Environments.DEV
    service_name: Optional[str] = None
    _env_file: Optional[str] = None
    _yaml_file: Optional[str] = None

    def _register_yaml(self, yaml_file_name: str):
        update_env = {}
        if os.path.exists(yaml_file_name):
            with open(yaml_file_name, "r") as file:
                yaml_data: Dict = yaml.load(file, Loader=yaml.FullLoader)
                data: Dict = yaml_data.get("data", yaml_data)
                if data:
                    for k, v in data.items():
                        if not os.environ.get(k):
                            update_env[k] = v
                            os.environ[k] = str(v)

        return update_env

    def __init__(self, **kwargs):
        if kwargs.get("env", None) is None:
            kwargs["env"] = env

        if kwargs.get("_env_file", None) is None:
            kwargs["_env_file"] = f".{kwargs['env']}.env"
        if kwargs.get("_prefix", None) and kwargs.get("_env_file", None):
            prefix: str = kwargs.pop("_prefix")
            env_file = kwargs["_env_file"]
            if env_file.startswith("."):
                kwargs["_env_file"] = f"{prefix}{env_file}"
            else:
                kwargs["_env_file"] = f"{prefix}.{env_file}"

        yaml_file_name = None
        if kwargs.get("_yaml_file", None):
            yaml_file_name = kwargs.pop("_yaml_file")
        else:
            yaml_file_name = kwargs.get("_env_file", "") + ".yaml"

        update_env = {}
        if yaml_file_name and os.path.exists(yaml_file_name):
            update_env = self._register_yaml(yaml_file_name)

        if kwargs.get("_env_file") and not os.path.exists(kwargs.get("_env_file", "")):
            kwargs.pop("_env_file")

        super().__init__(**kwargs)

        if update_env:
            for k in update_env.keys():
                del os.environ[k]

            update_env.clear()

        del update_env


class WebAppSettings(DotEnvSettings):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    web_server: WebServerSetting = WebServerSetting()

    sleep_response_sync: float = Field(default=0.5)


class ProcessSetting(Setting):
    page_size: int = Field(default=100)
    batch_size: int = Field(default=1)
    max_retry: int = Field(default=3)


class RequestProcessorSettings(DotEnvSettings):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    request_processor_interval: float = Field(default=1)
    worker_count: int = Field(default=1)

    process: ProcessSetting = ProcessSetting()


class PersistanceSettings(DotEnvSettings):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    persistance_interval: float = Field(default=1)

    process: ProcessSetting = ProcessSetting()


class LoggerSettings(DotEnvSettings):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    logger: FileLoggerSetting = FileLoggerSetting()
