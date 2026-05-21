"""MiMo LLM Client — OpenAI-compatible endpoint."""
import httpx
import os
import json

LLM_URL = os.getenv("LLM_URL", "http://43.153.206.68:20128/v1")
LLM_KEY = os.getenv("LLM_KEY", "sk-hermes-mimo")
LLM_MODEL = os.getenv("LLM_MODEL", "xmtp/mimo-v2.5-pro")

class LLMClient:
    def __init__(self):
        self.url = LLM_URL
        self.key = LLM_KEY
        self.model = LLM_MODEL

    async def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.7, max_tokens: int = 512) -> str:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.url}/chat/completions",
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": False
                }
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
