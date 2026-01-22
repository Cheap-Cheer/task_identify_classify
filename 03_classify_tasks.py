import json
import os
import time
from collections import Counter
from deepseek_client import get_client

def load_tasks_from_results(results_file):
    """
    从分析结果文件中提取所有任务
    
    Args:
        results_file: 任务分析结果文件路径
    
    Returns:
        tasks: 任务列表，每个任务包含相关信息
    """
    with open(results_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    tasks = []
    for result in data['results']:
        if result['analysis'].get('has_task', False):
            task_info = {
                'session_id': result['session_id'],
                'task_summary': result['analysis'].get('task_summary', ''),
                'original_text': result['analysis'].get('original_text', ''),
                'timestamp': result['analysis'].get('timestamp', ''),
                'start_timestamp': result.get('start_timestamp'),
            }
            tasks.append(task_info)
    
    return tasks


def classify_single_task(task, task_index, total_tasks, client=None):
    """
    使用DeepSeek API对单个任务进行分类
    
    Args:
        task: 单个任务字典
        task_index: 任务索引（从1开始）
        total_tasks: 总任务数
        client: DeepSeekClient实例，如果为None则使用全局客户端
    
    Returns:
        category: 分类结果（类别名称）
    """
    if client is None:
        client = get_client()
    
    task_summary = task.get('task_summary', '')
    original_text = task.get('original_text', '')
    
    prompt = f"""你是一个专业的任务分类专家。请对以下工作任务进行分类。

任务内容：
任务摘要：{task_summary}
原始文本：{original_text}

请根据以下固定的5个类别，选择最合适的一个类别：

1. **学术类**：改论文，但不涉及上课等学术研究相关任务
2. **跑腿类**：送材料、找签字、拿快递、拿外卖等等跑腿性质的任务
3. **改文档类**：改文件、改PPT、整理格式、写材料等文档处理任务
4. **支持类**：安排活动、安排任务、拍摄照片、接待老师、拷贝PPT等支持性工作
5. **杂活类**：难以明确归类的其他杂项任务

分类规则：
- "学术类"只包括改论文等学术研究，不包括上课、教学等
- "改文档类"专注于文档编辑、格式整理等
- "跑腿类"是物理性的跑腿任务
- "支持类"是组织、协调、服务性质的任务
- 如果确实难以归类，选择"杂活类"

请直接输出JSON格式，只包含类别名称：
{{
  "category": "类别名称"
}}

只输出JSON，不要包含其他文字。"""
    
    # 使用DeepSeek客户端发送请求
    result = client.chat(
        prompt=prompt,
        temperature=0.3,
        max_tokens=200,
        return_json=True
    )
    
    # 处理错误情况
    if "error" in result:
        print(f"  任务 {task_index} {result['error']}，已归入杂活类")
        return '杂活类'
    
    # 提取并验证类别
    category = result.get('category', '杂活类')
    valid_categories = ['学术类', '跑腿类', '改文档类', '支持类', '杂活类']
    if category not in valid_categories:
        print(f"  警告：任务 {task_index} 返回了无效类别 '{category}'，已归入杂活类")
        category = '杂活类'
    
    print(f"[{task_index}/{total_tasks}] {task_summary[:50]}... -> {category}")
    return category


def classify_tasks_with_deepseek(tasks, client=None):
    """
    使用DeepSeek API逐个对任务进行分类
    
    Args:
        tasks: 任务列表
        client: DeepSeekClient实例，如果为None则使用全局客户端
    
    Returns:
        classified_tasks: 分类后的任务列表
    """
    if client is None:
        client = get_client()
    
    classified_tasks = []
    total_tasks = len(tasks)
    
    print(f"开始逐个分类 {total_tasks} 个任务...\n")
    
    for idx, task in enumerate(tasks, 1):
        category = classify_single_task(task, idx, total_tasks, client=client)
        task_with_category = task.copy()
        task_with_category['category'] = category
        classified_tasks.append(task_with_category)
        
        # 添加短暂延迟，避免API限流
        time.sleep(0.5)
    
    print(f"\n所有任务分类完成！\n")
    return classified_tasks


# 此函数已不再需要，因为 classify_tasks_with_deepseek 现在直接返回分类后的任务列表


def analyze_classification(classified_tasks):
    """
    分析分类结果，生成统计信息
    
    Args:
        classified_tasks: 分类后的任务列表
    
    Returns:
        stats: 统计信息
    """
    # 统计每个类别的任务数量
    category_counter = Counter(task['category'] for task in classified_tasks)
    
    # 按类别分组任务
    tasks_by_category = {}
    for task in classified_tasks:
        category = task['category']
        if category not in tasks_by_category:
            tasks_by_category[category] = []
        tasks_by_category[category].append(task)
    
    return {
        'total_tasks': len(classified_tasks),
        'category_count': len(category_counter),
        'category_distribution': dict(category_counter),
        'tasks_by_category': tasks_by_category
    }


def main():
    # 读取任务分析结果
    results_file = "data/石琳老师_sessions/task_analysis_results.json"
    print("正在加载任务数据...")
    tasks = load_tasks_from_results(results_file)
    print(f"找到 {len(tasks)} 个任务\n")
    
    # 使用DeepSeek逐个进行分类
    classified_tasks = classify_tasks_with_deepseek(tasks)
    
    if not classified_tasks:
        print("分类失败！")
        return
    
    # 分析分类结果
    stats = analyze_classification(classified_tasks)
    
    # 输出统计信息
    print("=" * 60)
    print("任务分类统计")
    print("=" * 60)
    print(f"总任务数: {stats['total_tasks']}")
    print(f"类别数量: {stats['category_count']}")
    print(f"\n各类别任务分布:")
    print("-" * 60)
    
    # 按固定顺序显示类别
    category_order = ['学术类', '跑腿类', '改文档类', '支持类', '杂活类']
    sorted_categories = []
    for cat in category_order:
        if cat in stats['category_distribution']:
            sorted_categories.append((cat, stats['category_distribution'][cat]))
    
    # 添加其他可能出现的类别
    for cat, count in stats['category_distribution'].items():
        if cat not in category_order:
            sorted_categories.append((cat, count))
    
    for category, count in sorted_categories:
        percentage = count / stats['total_tasks'] * 100
        print(f"{category:20s}: {count:3d} 个 ({percentage:5.1f}%)")
    
    # 保存分类结果
    output_file = "data/石琳老师_sessions/task_classification.json"
    output_data = {
        'total_tasks': stats['total_tasks'],
        'category_count': stats['category_count'],
        'category_distribution': stats['category_distribution'],
        'classified_tasks': classified_tasks
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n分类结果已保存到: {output_file}")
    
    # 输出每个类别的示例任务
    print("\n" + "=" * 60)
    print("各类别示例任务")
    print("=" * 60)
    for category in category_order:
        if category in stats['tasks_by_category']:
            category_tasks = stats['tasks_by_category'][category]
            print(f"\n【{category}】({len(category_tasks)}个任务)")
            print("-" * 60)
            # 显示前5个任务作为示例
            for task in category_tasks[:5]:
                print(f"  - {task['task_summary']}")
            if len(category_tasks) > 5:
                print(f"  ... 还有 {len(category_tasks) - 5} 个任务")


if __name__ == "__main__":
    main()
