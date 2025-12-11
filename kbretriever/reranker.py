import requests
from typing import List
from pydantic import BaseModel



class RerankResultSchema(BaseModel):
    index: int
    text: str
    score: float



class BaseRanker:
    def rerank(self, query: str, documents: List[str]) -> List[RerankResultSchema]:
        return []



class SiliconFlowReranker(BaseRanker):
    def __init__(self, api_key: str = None, model_name: str = None):
        self.api_key = api_key 
        self.model_name = model_name or "BAAI/bge-reranker-v2-m3"


    def rerank(self, query: str, documents: List[str]):
        """
        siliconflow api output
        {
            "id": "<string>",
            "results": [
                {
                "document": {
                    "text": "<string>"
                },
                "index": 123,
                "relevance_score": 123
                }
            ],
            "tokens": {
                "input_tokens": 123,
                "output_tokens": 123
            }
        }

        """


        url = "https://api.siliconflow.cn/v1/rerank"

        payload = {
            "model": self.model_name,
            "query": query,
            "documents": documents
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        response = requests.post(url, json=payload, headers=headers)

        if response.status_code != 200:
            print(response.text)
            return []
        
        results = response.json().get("results", [])
        results = [
            RerankResultSchema(index=result["index"], text=documents[result["index"]], score=result["relevance_score"]).model_dump()
            for result in results
        ]
        results.sort(key=lambda x: x["score"], reverse=True)

        return results
