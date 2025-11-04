from ai_microservice.common.base_class import SingletonABCMeta, singleton
from ai_microservice.common.logger import get_console_logger

logger = get_console_logger(__name__)


@singleton
class BaseSingleton:
    def __init__(self):
        logger.info("init BaseSingleton")


class SecondSingleton(BaseSingleton):
    def __init__(self):
        super().__init__()
        logger.info("init SecondSingleton")


if __name__ == "__main__":
    a = SecondSingleton()
    b = SecondSingleton()
    logger.info(str(a == b))
    SecondSingleton()
    SecondSingleton()
    SecondSingleton()
