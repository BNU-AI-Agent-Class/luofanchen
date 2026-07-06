from dotenv import load_dotenv; load_dotenv()                      # 1. 读取 .env 文件中的 API 密钥
from openai import OpenAI                                           # 2. 导入 OpenAI SDK（Kimi 兼容此格式）
import os                                                          # 3. 用于读取环境变量和执行命令
import sys

KIMI_API_KEY = os.getenv("KIMI_API_KEY")                           # 读取 Kimi API Key
if not KIMI_API_KEY:                                               # 检查 API Key 是否为空
    print("错误：未找到 KIMI_API_KEY")
    print("请按以下步骤操作：")
    print("1. 访问 https://platform.moonshot.cn/console/api-keys 创建 API Key")
    print(r"2. 在文件 C:\Users\luofa\Desktop\AI应用课\.env 中填入密钥")
    print("   格式：KIMI_API_KEY=你的密钥")
    sys.exit(1)

client = OpenAI(                                                    # 4. 创建客户端
    api_key=KIMI_API_KEY,
    base_url="https://api.kimi.com/coding/v1",
    default_headers={"User-Agent": "KimiCLI/0.77"}
)

messages = [{"role":"system","content":"""你必须用以下两种格式之一回复：
- 需要执行命令：命令:XXX（纯命令，不要解释，每次一条）
- 任务完成时：完成:XXX（总结信息）"""}]                                # 5. 系统提示词：定义 AI 的输出格式（命令 or 完成）

while True:                                                    # 6. 外层循环：等待用户输入新任务
    user_input = input("\n你：")                                # 7. 等待用户输入
    messages.append({"role": "user", "content": user_input})   # 8. 存入对话历史

    while True:                                                # 9. 内层循环：Agent 自主执行，直到任务完成
        response = client.chat.completions.create(               # 10. 发送对话历史给 AI
            model="kimi-k2.7-code",
            messages=messages
        )
        reply = response.choices[0].message.content            # 11. 提取 AI 回复
        messages.append({"role": "assistant", "content": reply})# 12. 存入历史
        print(f"[AI] {reply}")                                 # 13. 打印 AI 的决策

        if reply.strip().startswith("完成:"):                   # 14. 如果 AI 说"完成" → 跳出内层循环
            break

        command = reply.strip().split("命令:")[1].strip()       # 15. 提取 AI 想执行的命令
        result = os.popen(command).read()                      # 16. 执行命令，获取输出
        print(f"[系统] {result}")                               # 17. 打印命令结果
        messages.append({"role": "user", "content": f"执行完毕:{result}"})  # 18. 把结果反馈给 AI
# MIT License | 郑先隽，北师大心理学部教授，人本AI设计与创新
