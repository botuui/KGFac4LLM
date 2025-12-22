from config import settings
from openai import OpenAI



class OpenAILLMClient:
    def __init__(self, model_provider="kimi"):
        if model_provider == "kimi":
            base_url = settings.KIMI_BASE_URL
            api_key = settings.KIMI_API_KEY
            model = settings.KIMI_MODEL
        
        elif model_provider == "minimaxi":
            base_url = settings.MINIMAXI_BASE_URL
            api_key = settings.MINIMAXI_API_KEY
            model = settings.MINIMAXI_MODEL
        
        elif model_provider == "glm":
            base_url = settings.GLM_BASE_URL
            api_key = settings.GLM_API_KEY
            model = settings.GLM_MODEL


        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
        )
        self.model = model

    def inference(self, system_prompt, user_prompt):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            extra_body={"reasoning_split": True},
        )
        llm_response = response.choices[0].message.content
        return llm_response    