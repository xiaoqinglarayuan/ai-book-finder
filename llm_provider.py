import os
from typing import Protocol
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


class LLMProvider(Protocol):
    def recommend(self, query: str) -> str:
        pass


class GroqProvider:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    def recommend(self, query: str) -> str:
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

        return response.choices[0].message.content


class FakeProvider:
    def recommend(self, query: str) -> str:
        return f"[假数据] 针对'{query}'推荐:1.《测试书A》 2.《测试书B》 3.《测试书C》"
