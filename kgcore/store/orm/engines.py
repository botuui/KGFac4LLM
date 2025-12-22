import chromadb
from chromadb import EmbeddingFunction
from chromadb.config import Settings
from typing import Optional
import time


class ChromaEngine:
    def __init__(self):
        self._client: Optional[chromadb.api.ClientAPI] = None
        self._connected = False

    def connect(self) -> None:
        pass

    def close(self) -> None:
        pass

    def __enter__(self):
        self._ensure_connected()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        # 基类不实现具体逻辑，由子类决定是否需要连接池
        pass

    def _is_connection_valid(self) -> bool:
        """检查当前连接是否仍然有效"""
        if not self._connected or self._client is None:
            return False
            
        # 可以添加更多连接有效性检查逻辑
        try:
            # 尝试执行一个轻量级操作来验证连接
            self._client.heartbeat()
            return True
        except:
            return False

    def _ensure_connected(self):
        # 如果连接无效，则重新连接
        if not self._is_connection_valid():
            self.close()
            self.connect()

    def get_collection(self, 
                       name: str, 
                       embedding_function: Optional[EmbeddingFunction] = None,
                    ) -> chromadb.Collection:
        self._ensure_connected()
        return self._client.get_or_create_collection(name=name, embedding_function=embedding_function)


class LocalChromaEngine(ChromaEngine):
    def __init__(self, path: Optional[str] = None,):
        super().__init__()
        self.path = path

    def connect(self) -> None:
        """Establish connection to local file."""
        # 即使已连接，也要检查是否需要重新连接
        try:
            self._client = chromadb.PersistentClient(
                path = self.path
            )
            self._connected = True
        except Exception as e:
            raise ConnectionError(f"Failed to connect to ChromaDB: {e}") from e

    def __enter__(self):
        self._ensure_connected()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        # 本地模式不需要连接池，直接关闭连接
        self.close()


class HTTPChromaEngine(ChromaEngine):
    def __init__(self, host=None, port=None, auth_credentials=None):
        super().__init__()
        self.host = host or "localhost"
        self.port = port or 8000
        self.auth_credentials = auth_credentials
        self._last_used_time = 0
        self._connection_timeout = 300  # 5分钟超时

    def connect(self) -> None:
        """Establish connection to ChromaDB server."""
        try:
            self._client = chromadb.HttpClient(
                host=self.host,
                port=self.port,   

                settings=Settings(
                    chroma_server_http_port=self.port,   
                    chroma_client_auth_provider="chromadb.auth.token_authn.TokenAuthClientProvider",
                    chroma_client_auth_credentials=self.auth_credentials,
                )
            )
            self._connected = True
        except Exception as e:
            raise ConnectionError(f"Failed to connect to ChromaDB: {e}") from e

    def __exit__(self, exc_type, exc_val, exc_tb):
        # HTTP模式需要连接池概念，不直接关闭连接
        self._last_used_time = time.time()
        # 连接保持打开状态以便复用

    def _is_connection_valid(self) -> bool:
        """检查当前连接是否仍然有效"""
        if not self._connected or self._client is None:
            return False
        
        # 检查连接是否超时
        if time.time() - self._last_used_time > self._connection_timeout:
            return False
            
        # 可以添加更多连接有效性检查逻辑
        try:
            # 尝试执行一个轻量级操作来验证连接
            self._client.heartbeat()
            return True
        except:
            return False