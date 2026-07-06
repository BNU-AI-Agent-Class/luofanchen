from dotenv import load_dotenv; load_dotenv()                       # 1. 读取 .env 文件中的 API 密钥
from openai import OpenAI                                            # 2. 导入 OpenAI SDK（Kimi 兼容此格式）
import os                                                            # 3. 用于读取环境变量和执行命令
import sys                                                            # 4. 用于退出程序

# 读取 Kimi for Coding API Key
KIMI_API_KEY = os.getenv("KIMI_API_KEY")
if not KIMI_API_KEY:                                               # 检查 API Key 是否为空
    print("错误：未找到 KIMI_API_KEY")
    print("请按以下步骤操作：")
    print("1. 访问 https://platform.moonshot.cn/console/api-keys 创建 API Key")
    print(r"2. 在文件 C:\Users\luofa\Desktop\AI应用课\.env 中填入密钥")
    print("   格式：KIMI_API_KEY=你的密钥")
    sys.exit(1)

# 创建客户端
client = OpenAI(                                                    # 5. 创建客户端
    api_key=KIMI_API_KEY,
    base_url="https://api.kimi.com/coding/v1",
    default_headers={"User-Agent": "KimiCLI/0.77"}
)

# 从 agent.md 读取系统提示词，不再写死在代码里
with open("agent.md", encoding="utf-8") as f:                     # 6. 读取外部规则文件
    system_prompt = f.read()

messages = [{"role": "system", "content": system_prompt}]          # 7. 初始化对话历史

while True:                                                        # 8. 外层循环：等待用户输入新任务
    user_input = input("\n你：")                                    # 9. 等待用户输入
    messages.append({"role": "user", "content": user_input})       # 10. 存入对话历史

    while True:                                                    # 11. 内层循环：Agent 自主执行，直到任务完成
        response = client.chat.completions.create(                   # 12. 发送对话历史给 AI
            model="kimi-k2.7-code",
            messages=messages
        )
        reply = response.choices[0].message.content                # 13. 提取 AI 回复
        messages.append({"role": "assistant", "content": reply})   # 14. 存入历史
        print(f"[AI] {reply}")                                     # 15. 打印 AI 的决策

        if reply.strip().startswith("完成:"):                       # 16. 如果 AI 说"完成" → 跳出内层循环
            break

        if "命令:" not in reply:                                   # 17. 如果 AI 没有按格式返回命令，提醒它
            print("[系统] AI 没有按格式回复，已跳过。请检查 agent.md 的规则是否清晰。")
            messages.append({"role": "user", "content": "请严格按照格式回复：命令:XXX 或 完成:XXX"})
            continue

        command = reply.strip().split("命令:")[1].strip()           # 18. 提取 AI 想执行的命令
        result = os.popen(command).read()                          # 19. 执行命令，获取输出
        print(f"[系统] {result}")                                   # 20. 打印命令结果
        messages.append({"role": "user", "content": f"执行完毕:{result}"})  # 21. 把结果反馈给 AI
# MIT License | 郑先隽，北师大心理学部教授，人本AI设计与创新
