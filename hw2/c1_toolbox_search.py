# 对照真 Claude Code：这一步 = Read / Write / Bash / Grep 等专用工具（比全用 bash 更可控、可审计）
from dotenv import load_dotenv; load_dotenv()                       # 1. 读取 .env 里的 API 密钥
from openrouter import OpenRouter                                   # 2. 导入 OpenRouter SDK
import os, json, sys                                                # 3. os 执行命令；json 解析协议；sys 用于退出


def read_file(path):
    """工具：读文件（真 Claude Code 的 Read）。"""
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_file(path, text):
    """工具：写文件（真 Claude Code 的 Write）。"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return f"已写入 {path}"


def bash(cmd):
    """工具：执行命令（真 Claude Code 的 Bash）。"""
    return os.popen(cmd).read()


# --- 选项 A：新增 search 工具 ---
SKIP_DIRS = {".git", "__pycache__", ".claude-tools", ".venv", "venv", "node_modules"}
MAX_RESULTS = 30                                                     # 防止返回内容把上下文塞爆


def search(keyword, path="."):
    """工具：在项目里按关键词搜索文件内容，返回命中的文件名、行号和行内容。"""
    if not keyword:
        return "错误：关键词不能为空。"

    hits = []
    # 把相对路径转成绝对路径，方便后续显示
    root = os.path.abspath(path)
    if not os.path.isdir(root):
        return f"错误：{path} 不是有效目录。"

    for current_dir, dirs, files in os.walk(root):
        # 跳过常见不需要搜索的目录
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]

        for filename in files:
            # 跳过明显是二进制的扩展名
            if filename.lower().endswith((".exe", ".dll", ".pyc", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip")):
                continue

            filepath = os.path.join(current_dir, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    for line_no, line in enumerate(f, start=1):
                        if keyword in line:
                            # 去掉首尾空白，避免返回带换行的大段内容
                            snippet = line.strip()
                            # 结果太长时截断
                            if len(snippet) > 150:
                                snippet = snippet[:147] + "..."
                            # 用相对路径显示，更整洁
                            rel_path = os.path.relpath(filepath, root)
                            hits.append(f"{rel_path}:{line_no}:{snippet}")
                            if len(hits) >= MAX_RESULTS:
                                break
                    if len(hits) >= MAX_RESULTS:
                        break
            except (UnicodeDecodeError, PermissionError, OSError):
                # 读不了的文件（二进制、无权限等）直接跳过，不崩
                continue

        if len(hits) >= MAX_RESULTS:
            break

    if not hits:
        return f"未找到包含「{keyword}」的内容。"

    # 命中太多时提醒一下
    header = f"找到 {len(hits)} 处包含「{keyword}」的内容："
    return header + "\n" + "\n".join(hits)


TOOLS = {
    "read_file": read_file,
    "write_file": write_file,
    "bash": bash,
    "search": search,                                                # 登记到工具箱
}


def parse(s):
    """容错解析：模型偶尔会用 ```json 包裹（这就是 c0 有时崩的原因），剥掉再解析。"""
    s = s.strip().strip("`").removeprefix("json").strip()
    return json.loads(s[s.find("{"): s.rfind("}") + 1])


SYSTEM = """你是一个编程助手。每次只回复一个 JSON，不要别的文字，不要 markdown 包裹；字符串值里别用英文双引号，要引用就用「」：
- 读文件：{"tool": "read_file", "args": {"path": "..."}}
- 写文件：{"tool": "write_file", "args": {"path": "...", "text": "..."}}
- 执行命令：{"tool": "bash", "args": {"cmd": "..."}}
- 搜索项目内容：{"tool": "search", "args": {"keyword": "...", "path": "..."}}
- 完成时：{"done": "总结"}

search 工具会在指定目录下搜索包含关键词的文件行，返回 文件路径:行号:内容。
当你需要查找某个函数/变量在哪里定义或被调用时，优先使用 search。
优先用 read_file / write_file / search 处理文件，它们比 bash 更安全可控。"""


with OpenRouter(api_key=os.getenv("OPENROUTER_API_KEY")) as client:
    messages = [{"role": "system", "content": SYSTEM}]
    retry_count = 0
    MAX_RETRY = 5

    while True:
        user_input = input("\n你：")
        if user_input.strip().lower() in {"exit", "quit"}:
            break
        messages.append({"role": "user", "content": user_input})

        while True:
            reply = client.chat.send(
                model="anthropic/claude-opus-4.6",
                messages=messages,
            ).choices[0].message.content
            messages.append({"role": "assistant", "content": reply})

            try:
                action = parse(reply)
                retry_count = 0                                                # 成功解析后清零
            except Exception:
                retry_count += 1
                if retry_count >= MAX_RETRY:
                    print(f"[错误] 连续 {MAX_RETRY} 次无法解析模型输出，停止本次任务。")
                    break
                messages.append({"role": "user", "content": "上一条不是合法 JSON，请只回一个 JSON，别的都不要"})
                continue

            if "done" in action:
                print(f"[完成] {action['done']}")
                break

            name = action.get("tool")
            args = action.get("args", {})
            if name not in TOOLS:
                retry_count += 1
                available = ", ".join(TOOLS.keys())
                err = f"没有叫「{name}」的工具。可用的工具有：{available}。"
                if retry_count >= MAX_RETRY:
                    print(f"[错误] {err} 连续 {MAX_RETRY} 次失败，停止本次任务。")
                    break
                print(f"[警告] {err}")
                messages.append({"role": "user", "content": f"工具调用错误：{err} 请用正确的工具名重试。"})
                continue

            print(f"[调用] {name}({args})")
            try:
                result = TOOLS[name](**args)
            except Exception as e:
                result = f"执行出错：{type(e).__name__}: {e}"
            print(f"[结果] {result}")
            messages.append({"role": "user", "content": f"工具返回：\n{result}"})

# MIT License | 郑先隽，北师大心理学部教授，人本AI设计与创新
