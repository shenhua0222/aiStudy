import os
from openai import OpenAI

# 获取 'PATH' 环境变量，如果不存在则返回 None
apikey = os.getenv('OPENAI_API_KEY')
print(f'OPENAI_API_KEY{apikey}')

# 1. 初始化客户端
# 客户端会自动从环境变量 OPENAI_API_KEY 中获取 Key
try:
    client = OpenAI(
        base_url="https://api.deepseek.com" 
    )
except Exception as e:
    print(f"初始化 OpenAI 客户端失败，请检查您的 API Key 是否已设置到环境变量中: {e}")
    exit()


def generate_python_code(description: str) -> str:
    """
    调用大模型 API，根据自然语言描述生成 Python 代码。

    Args:
        description: 用户的自然语言描述（如：计算斐波那契数列的函数）。

    Returns:
        生成的代码字符串。
    """
    # 2. 构造对话消息列表 (Messages)
    messages = [
        # 系统角色：设定模型的身份和规则
        {"role": "system", "content": "你是一个专业的 Python 程序员，请严格根据用户的请求生成代码。你只需要返回完整的代码块，不需要任何解释、额外文本或示例用法。"},
        # 用户指令：用户的具体需求
        {"role": "user", "content": description},
    ]

    print(f"--- 正在调用大模型生成代码，描述为：{description} ---")

    try:
        # 3. 调用 API
        response = client.chat.completions.create(
            # 选用一个适合代码生成的模型
            # model="gpt-3.5-turbo", 
            model="deepseek-chat", 
            messages=messages,
            temperature=0.1,  # 降低温度，让代码更稳定、更少创造性
        )

        # 4. 解析 API 响应
        generated_text = response.choices[0].message.content
        
        # 5. 提取代码块（如果模型返回了 Markdown 格式）
        # 简单处理：查找 '```python' 和 '```' 之间的内容
        start_tag = "```python\n"
        end_tag = "```"
        
        if start_tag in generated_text and end_tag in generated_text:
            code_start = generated_text.find(start_tag) + len(start_tag)
            code_end = generated_text.rfind(end_tag)
            return generated_text[code_start:code_end].strip()
        
        return generated_text.strip()

    except Exception as e:
        return f"调用 API 发生错误: {e}"

# --- 运行 Demo ---
if __name__ == "__main__":
    # 用户的代码需求
    user_prompt = "请编写一个 Python 函数，名为 'calculate_odd_squares'，它接受一个整数列表，并返回列表中所有奇数的平方和。如果列表为空，返回 0。"

    generated_code = generate_python_code(user_prompt)

    print("\n--- 大模型生成的代码 ---")
    print(generated_code)

    # 进一步的应用集成：执行生成的代码来验证
    print("\n--- 尝试执行代码进行验证 ---")
    try:
        # 使用 exec() 函数动态执行代码
        exec(generated_code)
        
        # 调用生成的函数
        test_list = [1, 2, 3, 4, 5]
        # 1^2 + 3^2 + 5^2 = 1 + 9 + 25 = 35
        result = calculate_odd_squares(test_list) 
        
        print(f"测试列表: {test_list}")
        print(f"函数执行结果: {result}")
        print(f"结果是否正确 (预期 35): {result == 35}")

    except Exception as e:
        print(f"执行生成的代码时出错: {e}")