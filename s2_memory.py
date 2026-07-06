from dotenv import load_dotenv; load_dotenv()                       # 1. 读取 .env 文件中的 API 密钥
from openai import OpenAI                                            # 2. 导入 OpenAI SDK（Kimi 兼容此格式）
import os                                                            # 3. 用于读取环境变量

# 读取 Kimi for Coding API Key
KIMI_API_KEY = os.getenv("KIMI_API_KEY")
if not KIMI_API_KEY:
    print("错误：未找到 KIMI_API_KEY")
    print("请在 .env 文件中写入：KIMI_API_KEY=你的密钥")
    exit(1)

# 创建客户端
client = OpenAI(
    api_key=KIMI_API_KEY,
    base_url="https://api.kimi.com/coding/v1",
    default_headers={"User-Agent": "KimiCLI/0.77"}
)

# 初始化对话历史，包含系统提示词
messages = [{"role": "system", "content": "你是一个乐于助人的 AI 助手。"}]

# 外层 while True：持续多轮对话
while True:
    # 用户输入
    user_input = input("你：")
    messages.append({"role": "user", "content": user_input})       # 把用户消息加入历史

    # 调用模型
    response = client.chat.completions.create(
        model="kimi-k2.7-code",
        messages=messages
    )

    # 提取并打印回复
    reply = response.choices[0].message.content
    print(f"AI：{reply}")

    # 把 AI 回复也加入历史，下次对话时上下文还在
    messages.append({"role": "assistant", "content": reply})
