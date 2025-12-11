import os
from pydantic_settings import BaseSettings
from typing import Literal


class Settings(BaseSettings):

    ## MINIMAXI
    MINIMAXI_BASE_URL: str
    MINIMAXI_API_KEY: str
    MINIMAXI_MODEL: str

    # kimi
    KIMI_BASE_URL: str
    KIMI_API_KEY: str
    KIMI_MODEL: str

    # GLM
    GLM_BASE_URL: str
    GLM_API_KEY: str
    GLM_MODEL: str

    # siliconflow
    SILICONFLOW_API_KEY: str

    ## Local ChromaDB Path
    CHROMADB_LOCAL_PATH: str



    # neo4j
    NEO4J_URI: str
    NEO4J_USER: str
    NEO4J_PASSWORD: str


    class Config:
        env_file = ".env"



settings = Settings()

