from openai import OpenAI

# 1. 在初始化时配置，必须包含 api_key 和 base_url
client = OpenAI(
    api_key="token-SGLang",             # 随便填一个字符串
    base_url="http://localhost:8000/v1" # 指向你的 SGLang 服务
)

model_path = "/data/coding/qwen3.5-9B"

messages = [
    {"role": "system", "content": 
     """You are a sentiment analysis expert for cryptocurrency-related social media posts.
        Return ONLY a JSON object, nothing else.
        Format: {"score": <-1.0 to 1.0>, "sentiment_type": "<positive|negative|neutral>"}
        Do not add explanations or thinking process."""
    },
    {"role": "user", "content": """Analyze sentiment of this crypto post and return only JSON:

    Maybe I am more pessimistic, so I withdrew Bitcoin.

    JSON output:"""}
]

# 2. 调用时确保参数对应正确
chat_response = client.chat.completions.create(
    model=model_path,
    messages=messages,
    max_tokens=1024,           # 只需要输出结果，不需要很多tokens
    temperature=0.1,          # 降低随机性
    top_p=0.9,
    extra_body={
        "top_k": 10,
        "chat_template_kwargs": {"enable_thinking": False},
    }, 
)

print(chat_response.choices[0].message.content)
