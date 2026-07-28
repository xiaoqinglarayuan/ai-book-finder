import os
from typing import Protocol
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


class LLMProvider(Protocol):
    def recommend(self, query: str) -> dict:
        pass


class GroqProvider:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    def recommend(self, query: str) -> dict:
        response = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "你是一个图书推荐助手。根据用户的描述,推荐3本书,每本给出书名、作者和一句话推荐理由。",
                },
                {"role": "user", "content": query},
            ],
            temperature=0.3,
        )

        return {
            "text": response.choices[0].message.content,
            "input_tokens": response.usage.prompt_tokens,
            "output_tokens": response.usage.completion_tokens,
        }


class FakeProvider:
    def recommend(self, query: str) -> dict:
        return {
            "text": f"[假数据] 针对'{query}'推荐:1.《测试书A》 2.《测试书B》 3.《测试书C》",
            "input_tokens": 0,
            "output_tokens": 0,
        }
