import os

from ai_microservice.settings import DotEnvSettings, FileLoggerSetting, RedisSetting


class WebAppSettings(DotEnvSettings):
    redis: RedisSetting = RedisSetting()
    logger: FileLoggerSetting = FileLoggerSetting()


settings = WebAppSettings(_yaml_file="./sample.yaml")
print("===================================")
print(settings.model_dump_json())
print("===================================")


settings2 = WebAppSettings(env="prod", _yaml_file="./sample.yaml")
print("===================================")
print(settings2.model_dump_json())
print("===================================")


settings2 = WebAppSettings(env="test")
print("===================================")
print(settings2.model_dump_json())
print("===================================")
print("os.environ", os.environ)
