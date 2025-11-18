import os
import json
from openai import OpenAI

# 获取 'PATH' 环境变量，如果不存在则返回 None
# apikey = os.getenv('OPENAI_API_KEY')
# print(f'OPENAI_API_KEY{apikey}')

# 1. 初始化客户端
# 客户端会自动从环境变量 OPENAI_API_KEY 中获取 Key
try:
    client = OpenAI(
        base_url="https://api.deepseek.com" 
    )
except Exception as e:
    print(f"初始化 OpenAI 客户端失败，请检查您的 API Key 是否已设置到环境变量中: {e}")
    exit()


MAX_ITERATIONS = 4 # 最大尝试次数，防止无限循环

# --- 定义模型的工具描述（Schema） ---
tools = [
    {
        "type": "function",
        "function": {
            "name": "execute_python_code",
            "description": "安全地执行 Python 代码。这是唯一的代码测试工具。",
            "parameters": {
                "type": "object",
                "properties": {
                    "code_string": {
                        "type": "string",
                        "description": "需要执行的完整的 Python 函数代码。",
                    },
                    "test_input": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "用于测试函数的一组输入数据（例如 [1, 2, 3, 4, 5]）。",
                    },
                },
                "required": ["code_string"],
            },
        },
    }
]


# 新增工具函数的定义
def execute_python_code(code_str: str,test_input: list = None) -> str:
    """
    安全的执行模型生成的 python 代码，并测试其是否运行
    
    Args: 
        code_str: 模型生成的python代码字符串。
        test_input: 用于测试代码的输入数据 （例如一个列表）。
        
    Returns: 
        执行结果字符串。成功则返回结果，失败则返回错误信息。
    """
    # 动态执行代码前的安全检查和环境准备是实际应用中必须的，此处为简化忽略
    
    # 模拟测试环境
    test_function_name = "calculate_odd_squares"
    
    # 将代码包裹在一个 try-except 块中，以便捕获任何运行时错误
    full_code = f"""
    {code_str}
    
    # 确保函数存在
    if '{test_function_name}' not in locals():
        raise NameError("模型未定义所需函数 '{test_function_name}'")
    
    #执行测试
    test_list = {test_input if test_input is not None else [1,2,3,4,5]}
    result = {test_function_name}(test_list)
    print(f"RESULT: {{result}}")
    """
    
    # 使用 exec() 在独立的命名空间中执行代码
    local_vars = {}

    try: 
        # 使用StringI0 捕获标准输出
        import sys
        from io import StringIO
        
        old_stdout = sys.stdout
        redirected_output = sys.stdout = StringIO()
        
        exec(full_code, {}, local_vars)
        
        # 恢复标准输出并获取结果
        sys.stdout = old_stdout
        
        output = redirected_output.getvalue().strip()
        
        # 提取 'RESULT:XX'
        if output.startswith("RESULT:"):
            return f"SUCCESS - Test Result: {output.split('RESULT:')[-1]}"
        else:
            return f"SUCCESS - Code Executed, but failed to find expected output. Full output: {output}"
    except Exception as e:
        # 捕获错误信息，这是模型自我调试的关键输入
        error_message = f"{e.__class__.__name__}: {e}"
        print(f"ERROR - {error_message}")
        return f"ERROR - Execution Failed: {error_message}"

def code_debug_agent(description: str, test_input: list) -> str:
    """
    具备自我调试能力的 AI 智能体，根据描述生成、执行和修正代码。
    """
    # 初始化对话历史，包含系统角色和工具定义
    messages = [
        {"role": "system", "content": "你是一个专业的 Python 程序员和智能代码调试助手。你的任务是根据用户需求生成 Python 代码。在提交最终代码之前，你必须使用 `execute_python_code` 工具来测试你的代码。如果测试失败，请根据错误信息修正代码并再次测试。"},
        {"role": "user", "content": f"请生成代码：{description}，并使用以下输入进行测试：{test_input}"},
    ]

    print(f"--- 启动 AI 调试智能体，目标：{description} ---")

    for i in range(MAX_ITERATIONS):
        print(f"\n--- 调试循环 #{i + 1} ---")
        
        # 1. 调用 API，并提供工具列表
        response = client.chat.completions.create(
            model="deepseek-chat", # 推荐使用更强大的模型，如 GPT-4o 或 GPT-4 Turbo，以获得更好的推理和调试能力
            messages=messages,
            tools=tools,
            tool_choice="auto", # 允许模型自行决定是否调用工具
            temperature=0.1,
        )

        message = response.choices[0].message
        
        # 2. 检查模型是否决定调用工具
        if message.tool_calls:
            print("→ 模型决定调用 `execute_python_code` 工具进行测试。")
            
            # 3. 处理工具调用
            messages.append(message) # 将工具调用请求加入历史记录

            for tool_call in message.tool_calls:
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)

                if function_name == "execute_python_code":
                    # 执行我们定义的本地函数（工具）
                    code_to_execute = arguments.get("code_string")
                    
                    print(f"   [执行代码]:\n{code_to_execute[:80]}...")
                    
                    # 使用预设的测试输入，或模型提供的输入
                    test_input_used = arguments.get("test_input", test_input)
                    
                    tool_output = execute_python_code(code_to_execute, test_input_used)
                    
                    print(f"   [工具返回]: {tool_output}")
                    
                    # 4. 将工具的执行结果（成功或错误信息）加回对话历史
                    messages.append({
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": function_name,
                        "content": tool_output,
                    })
                    
                    # 5. 如果成功，则退出循环并返回最终代码
                    if tool_output.startswith("SUCCESS"):
                        print("✅ 代码成功通过测试，智能体完成任务！")
                        return code_to_execute
                        
                    # 如果失败，循环将继续，模型将收到错误信息并尝试修正代码

        else:
            # 6. 模型没有调用工具，而是直接提供了最终答案（或解释）
            print("→ 模型直接提供了文本响应（最终代码或解释）。")
            final_response = message.content
            print(f"--- 最终响应 ---\n{final_response}")
            # 如果是代码，返回提取的代码块
            if "```python" in final_response:
                return final_response.split("```python")[-1].split("```")[0].strip()
            return final_response
            
    return "❌ 智能体达到最大迭代次数，未能生成或修正出可执行代码。"

# --- 运行 Demo ---
if __name__ == "__main__":
    # 用户的代码需求
    user_prompt = "请编写一个 Python 函数，名为 'calculate_odd_squares'，它接受一个整数列表，并返回列表中所有奇数的平方和。如果列表为空，返回 0。"
    test_data = [1, 2, 3, 4, 5]
    
    # 运行智能体
    final_code = code_debug_agent(user_prompt, test_data)

    print("\n\n=============== 智能体生成的最终代码 ===============")
    print(final_code)
    print("====================================================")
        
        

    


