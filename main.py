import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

user_query = "我想知道谷爱凌喜欢看什么书？"

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {
            "role": "system",
            "content": "你是一个图书推荐助手。根据用户的描述,推荐3本书,每本给出书名、作者和一句话推荐理由。",
        },
        {"role": "user", "content": user_query},
    ],
    temperature=0.3,
)

print(response.choices[0].message.content)
