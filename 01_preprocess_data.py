import json, os, shutil
from datetime import datetime

def merge_consecutive_messages(input_file, output_file=None):
    """
    合并同一人连续发送的消息（间隔不超过2小时）
    
    Args:
        input_file: 输入的JSONL文件路径
        output_file: 输出的JSONL文件路径，如果为None则覆盖原文件
    """
    # 读取所有消息
    messages = []
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                messages.append(json.loads(line))
    
    # 按时间戳排序（确保顺序正确）
    messages.sort(key=lambda x: x['timestamp'])
    
    # 合并连续消息
    merged_messages = []
    current_group = None
    
    for msg in messages:
        if current_group is None:
            # 第一条消息，开始新的分组
            current_group = {
                '_type': msg['_type'],
                'sender': msg['sender'],
                'accountName': msg['accountName'],
                'timestamp': msg['timestamp'],
                'type': msg['type'],
                'content': msg['content'],
                'original_count': 1  # 记录原始消息数量
            }
        else:
            # 检查是否应该合并
            time_diff = msg['timestamp'] - current_group['timestamp']  # 时间差（秒）
            is_same_sender = msg['sender'] == current_group['sender']
            is_within_2_hours = time_diff <= 2 * 3600  # 2小时 = 7200秒
            
            if is_same_sender and is_within_2_hours:
                # 合并消息：将内容追加，更新消息数量
                current_group['content'] += '\n' + msg['content']
                current_group['original_count'] += 1
            else:
                # 不能合并，保存当前分组，开始新分组
                merged_messages.append(current_group)
                current_group = {
                    '_type': msg['_type'],
                    'sender': msg['sender'],
                    'accountName': msg['accountName'],
                    'timestamp': msg['timestamp'],
                    'type': msg['type'],
                    'content': msg['content'],
                    'original_count': 1
                }
    
    # 添加最后一组
    if current_group is not None:
        merged_messages.append(current_group)
    
    # 保存结果
    output_path = output_file if output_file else input_file
    with open(output_path, 'w', encoding='utf-8') as f:
        for msg in merged_messages:
            # 移除辅助字段 original_count（如果需要保留可以注释掉这行）
            output_msg = {k: v for k, v in msg.items() if k != 'original_count'}
            f.write(json.dumps(output_msg, ensure_ascii=False) + '\n')
    
    print(f"处理完成！")
    print(f"原始消息数: {len(messages)}")
    print(f"合并后消息数: {len(merged_messages)}")
    print(f"合并率: {len(merged_messages)/len(messages)*100:.2f}%")
    
    return merged_messages


def split_sessions_by_silence(input_file, silence_threshold_minutes=60, output_dir=None):
    """
    基于"静默期"的会话切分
    
    如果两条消息的时间间隔超过阈值，就在这里切分，作为新的会话块。
    这样可以保证一个任务的"布置-讨论-确认"过程在一个完整的文本块里。
    
    Args:
        input_file: 输入的JSONL文件路径（通常是合并后的文件）
        silence_threshold_minutes: 静默期阈值（分钟），默认30分钟
        output_dir: 输出目录，如果为None则使用输入文件所在目录
    
    Returns:
        sessions: 切分后的会话列表，每个会话是一个消息列表
    """
    # 读取所有消息
    messages = []
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                messages.append(json.loads(line))
    
    # 按时间戳排序（确保顺序正确）
    messages.sort(key=lambda x: x['timestamp'])
    
    # 切分会话
    sessions = []
    current_session = []
    silence_threshold_seconds = silence_threshold_minutes * 60
    
    for i, msg in enumerate(messages):
        if i == 0:
            # 第一条消息，开始新会话
            current_session.append(msg)
        else:
            # 计算与上一条消息的时间间隔
            time_diff = msg['timestamp'] - messages[i-1]['timestamp']
            
            if time_diff > silence_threshold_seconds:
                # 超过静默期阈值，保存当前会话，开始新会话
                if current_session:
                    sessions.append(current_session)
                current_session = [msg]
            else:
                # 在静默期内，继续当前会话
                current_session.append(msg)
    
    # 添加最后一个会话
    if current_session:
        sessions.append(current_session)
    
    # 保存结果
    import os
    if output_dir is None:
        output_dir = os.path.dirname(input_file) or '.'
    
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    
    # 获取输入文件名（不含扩展名）
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    
    # 保存为多个文件：session_1.jsonl, session_2.jsonl, ...
    for idx, session in enumerate(sessions, 1):
        session_file = os.path.join(output_dir, f"{base_name}_session_{idx}.jsonl")
        with open(session_file, 'w', encoding='utf-8') as f:
            for msg in session:
                f.write(json.dumps(msg, ensure_ascii=False) + '\n')
    
    # 同时保存一个汇总文件，包含所有会话块
    summary_file = os.path.join(output_dir, f"{base_name}_sessions_summary.json")
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump({
            'total_sessions': len(sessions),
            'silence_threshold_minutes': silence_threshold_minutes,
            'sessions': sessions
        }, f, ensure_ascii=False, indent=2)
    
    # 统计信息
    session_lengths = [len(session) for session in sessions]
    session_durations = []
    for session in sessions:
        if len(session) > 1:
            duration = (session[-1]['timestamp'] - session[0]['timestamp']) / 60  # 分钟
            session_durations.append(duration)
    
    print(f"\n会话切分完成！")
    print(f"静默期阈值: {silence_threshold_minutes} 分钟")
    print(f"总消息数: {len(messages)}")
    print(f"切分会话数: {len(sessions)}")
    print(f"平均每个会话消息数: {len(messages)/len(sessions):.2f}")
    if session_lengths:
        print(f"会话消息数范围: {min(session_lengths)} - {max(session_lengths)} 条")
    if session_durations:
        print(f"会话时长范围: {min(session_durations):.1f} - {max(session_durations):.1f} 分钟")
        print(f"平均会话时长: {sum(session_durations)/len(session_durations):.1f} 分钟")
    print(f"\n输出文件:")
    print(f"  - 会话文件: {base_name}_session_*.jsonl ({len(sessions)} 个文件)")
    print(f"  - 汇总文件: {base_name}_sessions_summary.json")
    
    return sessions


if __name__ == "__main__":
    # 第一步：合并连续消息
    input_file = "data/石琳老师.jsonl"
    merged_file = "data/石琳老师_merged.jsonl"
    
    print("=" * 50)
    print("第一步：合并连续消息")
    print("=" * 50)
    merged = merge_consecutive_messages(input_file, merged_file)
    
    # 第二步：基于静默期切分会话
    print("\n" + "=" * 50)
    print("第二步：基于静默期切分会话")
    print("=" * 50)
    output_dir = "data/石琳老师_sessions"
    if  os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    sessions = split_sessions_by_silence(merged_file, silence_threshold_minutes=60, output_dir=output_dir)
