from chromadb import EmbeddingFunction, Documents, Embeddings
import requests
from config import settings


class SiliconFlowEmbeddingFunction(EmbeddingFunction):
    def __init__(self, model_name: str = "BAAI/bge-m3"):
        self.model = model_name
        self.provider = "SiliconFlow"
        self.api_key = settings.SILICONFLOW_API_KEY

    def __call__(self, texts: Documents) -> Embeddings:

        try:
            url = "https://api.siliconflow.cn/v1/embeddings"

            payload = {
                "model": self.model,
                "input": texts
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            response = requests.post(url, json=payload, headers=headers)
            return [ii['embedding'] for ii in response.json()["data"]]
        
        except:
            raise Exception("SiliconFlow API error")