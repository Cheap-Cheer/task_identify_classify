import json
import os

def generate_html_with_data():
    """
    生成包含数据的HTML文件，避免跨域问题
    """
    # 读取分类数据
    data_file = "data/石琳老师_sessions/task_classification.json"
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # 读取HTML模板
    html_template = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>任务分类详细展示</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@3.9.1/dist/chart.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }

        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }

        .header .subtitle {
            font-size: 1.2em;
            opacity: 0.9;
        }

        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            padding: 30px;
            background: #f8f9fa;
        }

        .stat-card {
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            text-align: center;
            transition: transform 0.3s;
        }

        .stat-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 12px rgba(0, 0, 0, 0.15);
        }

        .stat-value {
            font-size: 2.5em;
            font-weight: bold;
            color: #667eea;
            margin-bottom: 10px;
        }

        .stat-label {
            color: #666;
            font-size: 1.1em;
        }

        .chart-container {
            padding: 30px;
            background: white;
        }

        .chart-wrapper {
            max-width: 800px;
            margin: 0 auto;
        }

        .categories {
            padding: 30px;
        }

        .category-section {
            margin-bottom: 40px;
            background: #f8f9fa;
            border-radius: 15px;
            overflow: hidden;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }

        .category-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .category-title {
            font-size: 1.8em;
            font-weight: bold;
        }

        .category-count {
            background: rgba(255, 255, 255, 0.2);
            padding: 8px 20px;
            border-radius: 20px;
            font-size: 1.2em;
        }

        .category-description {
            padding: 15px 30px;
            background: white;
            color: #666;
            font-size: 1.1em;
            border-bottom: 2px solid #e9ecef;
        }

        .tasks-list {
            padding: 20px 30px;
        }

        .task-item {
            background: white;
            margin-bottom: 15px;
            padding: 20px;
            border-radius: 10px;
            border-left: 4px solid #667eea;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
            transition: all 0.3s;
        }

        .task-item:hover {
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
            transform: translateX(5px);
        }

        .task-summary {
            font-size: 1.3em;
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
        }

        .task-original {
            color: #666;
            font-size: 1em;
            margin-bottom: 8px;
            font-style: italic;
        }

        .task-meta {
            display: flex;
            gap: 20px;
            color: #999;
            font-size: 0.9em;
            margin-top: 10px;
        }

        .task-meta span {
            display: flex;
            align-items: center;
            gap: 5px;
        }

        .search-box {
            padding: 20px 30px;
            background: white;
            border-bottom: 2px solid #e9ecef;
        }

        .search-input {
            width: 100%;
            padding: 15px;
            font-size: 1.1em;
            border: 2px solid #e9ecef;
            border-radius: 10px;
            transition: border-color 0.3s;
        }

        .search-input:focus {
            outline: none;
            border-color: #667eea;
        }

        .filter-buttons {
            padding: 20px 30px;
            background: white;
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            border-bottom: 2px solid #e9ecef;
        }

        .filter-btn {
            padding: 10px 20px;
            border: 2px solid #667eea;
            background: white;
            color: #667eea;
            border-radius: 25px;
            cursor: pointer;
            transition: all 0.3s;
            font-size: 1em;
        }

        .filter-btn:hover {
            background: #667eea;
            color: white;
        }

        .filter-btn.active {
            background: #667eea;
            color: white;
        }

        .no-results {
            text-align: center;
            padding: 40px;
            color: #999;
            font-size: 1.2em;
        }

        @media (max-width: 768px) {
            .header h1 {
                font-size: 1.8em;
            }

            .stats {
                grid-template-columns: 1fr;
            }

            .category-header {
                flex-direction: column;
                align-items: flex-start;
                gap: 10px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📋 任务分类详细展示</h1>
            <div class="subtitle">基于聊天记录的任务分析与分类</div>
        </div>

        <div class="stats" id="stats">
            <!-- 统计信息将通过JavaScript动态生成 -->
        </div>

        <div class="chart-container">
            <div class="chart-wrapper">
                <canvas id="categoryChart"></canvas>
            </div>
        </div>

        <div class="search-box">
            <input type="text" class="search-input" id="searchInput" placeholder="🔍 搜索任务内容...">
        </div>

        <div class="filter-buttons" id="filterButtons">
            <!-- 筛选按钮将通过JavaScript动态生成 -->
        </div>

        <div class="categories" id="categories">
            <!-- 分类内容将通过JavaScript动态生成 -->
        </div>
    </div>

    <script>
        // 内嵌数据
        const data = {DATA_PLACEHOLDER};

        // 固定的类别顺序和描述
        const categoryOrder = ['学术类', '跑腿类', '改文档类', '支持类', '杂活类'];
        const categoryDescriptions = {
            '学术类': '改论文等学术研究相关任务，不包括上课',
            '跑腿类': '送材料、找签字、拿快递、拿外卖等跑腿性质的任务',
            '改文档类': '改文件、改PPT、整理格式、写材料等文档处理任务',
            '支持类': '安排活动、安排任务、拍摄照片、接待老师、拷贝PPT等支持性工作',
            '杂活类': '难以明确归类的其他杂项任务'
        };

        // 渲染统计信息
        function renderStats() {
            const statsContainer = document.getElementById('stats');
            const totalTasks = data.total_tasks;
            const categoryCount = data.category_count;
            
            const sortedCategories = Object.entries(data.category_distribution)
                .sort((a, b) => b[1] - a[1]);
            const maxCategory = sortedCategories[0];

            statsContainer.innerHTML = `
                <div class="stat-card">
                    <div class="stat-value">${totalTasks}</div>
                    <div class="stat-label">总任务数</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${categoryCount}</div>
                    <div class="stat-label">任务类别</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${maxCategory[1]}</div>
                    <div class="stat-label">${maxCategory[0]} (最多)</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${(totalTasks / categoryCount).toFixed(1)}</div>
                    <div class="stat-label">平均每类任务数</div>
                </div>
            `;
        }

        // 渲染图表
        function renderChart() {
            const ctx = document.getElementById('categoryChart').getContext('2d');
            const distribution = data.category_distribution;
            
            // 按固定顺序显示类别
            const labels = categoryOrder.filter(cat => 
                distribution[cat] && distribution[cat] > 0
            );
            const values = labels.map(cat => distribution[cat]);

            const colors = [
                '#667eea', '#764ba2', '#f093fb', '#4facfe',
                '#43e97b', '#fa709a', '#fee140', '#30cfd0'
            ];

            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: '任务数量',
                        data: values,
                        backgroundColor: colors.slice(0, labels.length),
                        borderColor: colors.slice(0, labels.length),
                        borderWidth: 2,
                        borderRadius: 10
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            display: false
                        },
                        title: {
                            display: true,
                            text: '各类别任务分布',
                            font: {
                                size: 18
                            }
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                stepSize: 5
                            }
                        }
                    }
                }
            });
        }

        // 渲染筛选按钮
        function renderFilterButtons() {
            const filterContainer = document.getElementById('filterButtons');
            
            // 按固定顺序显示类别按钮
            const categories = categoryOrder.filter(cat => 
                data.category_distribution[cat] && data.category_distribution[cat] > 0
            );
            
            filterContainer.innerHTML = `
                <button class="filter-btn active" data-category="all">全部 (${data.total_tasks})</button>
                ${categories.map(cat => `
                    <button class="filter-btn" data-category="${cat}">
                        ${cat} (${data.category_distribution[cat]})
                    </button>
                `).join('')}
            `;

            // 绑定筛选事件
            filterContainer.querySelectorAll('.filter-btn').forEach(btn => {
                btn.addEventListener('click', () => {
                    filterContainer.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                    const category = btn.dataset.category;
                    filterCategories(category);
                });
            });
        }

        // 渲染分类内容
        function renderCategories() {
            const categoriesContainer = document.getElementById('categories');
            
            let html = '';
            
            // 按固定顺序显示类别
            for (const categoryName of categoryOrder) {
                const count = data.category_distribution[categoryName] || 0;
                if (count === 0) continue; // 跳过没有任务的类别
                
                const description = categoryDescriptions[categoryName] || '';
                const tasks = data.classified_tasks.filter(t => t.category === categoryName);
                
                html += `
                    <div class="category-section" data-category="${categoryName}">
                        <div class="category-header">
                            <div class="category-title">${categoryName}</div>
                            <div class="category-count">${count} 个任务</div>
                        </div>
                        <div class="category-description">${description}</div>
                        <div class="tasks-list">
                            ${tasks.map((task, index) => `
                                <div class="task-item" data-task-index="${index}">
                                    <div class="task-summary">${task.task_summary}</div>
                                    <div class="task-original">原始指令: "${task.original_text}"</div>
                                    <div class="task-meta">
                                        <span>📅 ${task.timestamp}</span>
                                        <span>🔢 会话 #${task.session_id}</span>
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                `;
            }
            
            categoriesContainer.innerHTML = html;
        }

        // 筛选分类
        function filterCategories(category) {
            const sections = document.querySelectorAll('.category-section');
            sections.forEach(section => {
                if (category === 'all' || section.dataset.category === category) {
                    section.style.display = 'block';
                } else {
                    section.style.display = 'none';
                }
            });
        }

        // 搜索功能
        function setupSearch() {
            const searchInput = document.getElementById('searchInput');
            searchInput.addEventListener('input', (e) => {
                const query = e.target.value.toLowerCase().trim();
                const taskItems = document.querySelectorAll('.task-item');
                
                taskItems.forEach(item => {
                    const text = item.textContent.toLowerCase();
                    if (text.includes(query)) {
                        item.style.display = 'block';
                    } else {
                        item.style.display = 'none';
                    }
                });

                // 隐藏没有可见任务的分类
                const categorySections = document.querySelectorAll('.category-section');
                categorySections.forEach(section => {
                    const visibleTasks = section.querySelectorAll('.task-item[style="display: block;"], .task-item:not([style*="display: none"])');
                    if (query && visibleTasks.length === 0) {
                        section.style.display = 'none';
                    } else if (!query) {
                        section.style.display = 'block';
                    }
                });
            });
        }

        // 初始化
        function init() {
            renderStats();
            renderChart();
            renderFilterButtons();
            renderCategories();
            setupSearch();
        }

        // 页面加载完成后初始化
        document.addEventListener('DOMContentLoaded', init);
    </script>
</body>
</html>"""
    
    # 将数据转换为JSON字符串并嵌入HTML
    data_json = json.dumps(data, ensure_ascii=False, indent=2)
    html_content = html_template.replace('{DATA_PLACEHOLDER}', data_json)
    
    # 保存HTML文件
    output_file = "task_classification_viewer.html"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"HTML文件已生成: {output_file}")
    print(f"总任务数: {data['total_tasks']}")
    print(f"类别数: {data['category_count']}")

if __name__ == "__main__":
    generate_html_with_data()
