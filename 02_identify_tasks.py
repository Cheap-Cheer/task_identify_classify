import json
import os
from datetime import datetime
from deepseek_client import get_client

def format_session_as_text(session_messages):
    """
    将会话消息拼接为文本格式
    
    Args:
        session_messages: 消息列表
    
    Returns:
        formatted_text: 格式化后的文本
    """
    lines = []
    for msg in session_messages:
        # 转换时间戳为可读格式
        timestamp = datetime.fromtimestamp(msg['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
        sender_name = msg['accountName']
        content = msg['content']
        lines.append(f"[{timestamp}] {sender_name}: {content}")
    
    return '\n'.join(lines)


def analyze_session_with_deepseek(session_text, session_id, client=None):
    """
    使用DeepSeek API分析会话是否包含工作任务
    
    Args:
        session_text: 格式化的会话文本
        session_id: 会话ID（用于日志）
        client: DeepSeekClient实例，如果为None则使用全局客户端
    
    Returns:
        result: API返回的JSON结果
    """
    if client is None:
        client = get_client()
    
    prompt = """你是一个专业的项目经理助理。你需要分析一段 A 和 B 之间的聊天记录。

输入数据：以下是一段按时间顺序排列的聊天对话（已包含时间戳）。

任务：
请识别对话中 A（石琳老师） 是否向 B（CH） 明确布置了工作任务。

忽略单纯的询问进度（如"做完了吗？"）或闲聊。

重点提取具有明确动作指令的内容（如"你把这个改一下"、"发我一份"、"去查一下"）。

输出格式（JSON）：
如果包含任务，请输出：{"has_task": true, "task_summary": "任务简述", "original_text": "原始指令文字", "timestamp": "时间"}
如果不包含，请输出：{"has_task": false}

聊天片段：
""" + session_text
    
    # 使用DeepSeek客户端发送请求
    result = client.chat(
        prompt=prompt,
        temperature=0.3,
        max_tokens=1000,
        return_json=True
    )
    
    # 处理错误情况
    if "error" in result:
        print(f"警告：会话 {session_id} {result['error']}")
        return {"has_task": False, "error": result["error"]}
    
    return result


def process_all_sessions(sessions_dir, output_file=None, max_sessions=None):
    """
    遍历所有会话文件，分析并保存结果
    
    Args:
        sessions_dir: 会话文件目录
        output_file: 输出结果文件路径，如果为None则使用默认路径
        max_sessions: 最大处理会话数，如果为None则处理所有会话（用于测试）
    """
    # 转换为绝对路径
    if not os.path.isabs(sessions_dir):
        sessions_dir = os.path.abspath(sessions_dir)
    
    if not os.path.exists(sessions_dir):
        raise FileNotFoundError(f"会话目录不存在: {sessions_dir}")
    
    # 获取所有会话文件
    session_files = []
    for filename in os.listdir(sessions_dir):
        if filename.endswith('.jsonl') and 'session_' in filename:
            session_files.append(os.path.join(sessions_dir, filename))
    
    # 按会话编号排序
    session_files.sort(key=lambda x: int(x.split('_session_')[1].split('.')[0]))
    
    # 如果指定了最大会话数，则限制处理数量
    if max_sessions is not None:
        session_files = session_files[:max_sessions]
    
    print(f"找到 {len(session_files)} 个会话文件")
    print("开始分析...\n")
    
    results = []
    task_count = 0
    
    for idx, session_file in enumerate(session_files, 1):
        # 读取会话消息
        session_messages = []
        with open(session_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    session_messages.append(json.loads(line))
        
        # 拼接为文本
        session_text = format_session_as_text(session_messages)
        
        # 调用DeepSeek API分析
        print(f"正在分析会话 {idx}/{len(session_files)}...", end=' ')
        analysis_result = analyze_session_with_deepseek(session_text, idx)
        
        # 添加会话信息
        result_entry = {
            "session_id": idx,
            "session_file": os.path.basename(session_file),
            "message_count": len(session_messages),
            "start_timestamp": session_messages[0]['timestamp'] if session_messages else None,
            "end_timestamp": session_messages[-1]['timestamp'] if session_messages else None,
            "analysis": analysis_result
        }
        
        results.append(result_entry)
        
        if analysis_result.get('has_task', False):
            task_count += 1
            print(f"[OK] 发现任务: {analysis_result.get('task_summary', 'N/A')}")
        else:
            print("[NO] 无任务")
    
    # 保存结果
    if output_file is None:
        output_file = os.path.join(sessions_dir, "task_analysis_results.json")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            "total_sessions": len(session_files),
            "sessions_with_tasks": task_count,
            "task_rate": f"{task_count/len(session_files)*100:.2f}%" if session_files else "0%",
            "results": results
        }, f, ensure_ascii=False, indent=2)
    
    print(f"\n" + "=" * 50)
    print("分析完成！")
    print(f"总会话数: {len(session_files)}")
    print(f"包含任务的会话数: {task_count}")
    print(f"任务率: {task_count/len(session_files)*100:.2f}%" if session_files else "0%")
    print(f"结果已保存到: {output_file}")
    
    return results


if __name__ == "__main__":
    import sys
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sessions_dir = os.path.join(script_dir, "data", "石琳老师_sessions")
    
    # 可以设置 max_sessions 参数来限制处理的会话数量（用于测试）
    # 例如：process_all_sessions(sessions_dir, max_sessions=5)
    process_all_sessions(sessions_dir)
