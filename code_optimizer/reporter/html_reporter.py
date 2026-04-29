"""
HTML报告生成器
==============

生成美观的HTML格式分析报告，包含统计信息、问题列表和优化建议。
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from code_optimizer.config import Config, get_config
from code_optimizer.utils import AnalysisResult, CodeIssue


class HTMLReporter:
    """HTML报告生成器"""
    
    def __init__(self, config: Config = None):
        """初始化HTML报告生成器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
        self.beginner_friendly = self.config.reporting_config.beginner_friendly
    
    def generate(self, result: AnalysisResult, output_path: str = None,
                 suggestions: List[Dict] = None,
                 complexity_metrics: Dict = None,
                 pattern_analysis: Dict = None) -> str:
        """生成HTML报告
        
        Args:
            result: 分析结果
            output_path: 输出文件路径（可选）
            suggestions: 优化建议列表（可选）
            complexity_metrics: 复杂度指标（可选）
            pattern_analysis: 模式分析结果（可选）
        
        Returns:
            HTML报告内容
        """
        # 准备报告数据
        report_data = self._prepare_report_data(
            result, suggestions, complexity_metrics, pattern_analysis
        )
        
        # 生成HTML
        html_content = self._render_html(report_data)
        
        # 保存到文件（如果指定了路径）
        if output_path:
            self._save_to_file(html_content, output_path)
        
        return html_content
    
    def _prepare_report_data(self, result: AnalysisResult,
                            suggestions: List[Dict] = None,
                            complexity_metrics: Dict = None,
                            pattern_analysis: Dict = None) -> Dict[str, Any]:
        """准备报告数据"""
        # 收集所有问题
        all_issues = []
        for category, issues in result.issues_by_category.items():
            for issue in issues:
                all_issues.append({
                    "id": issue.issue_id,
                    "category": issue.category,
                    "severity": issue.severity,
                    "line_number": issue.line_number,
                    "column": issue.column,
                    "message": issue.message,
                    "explanation": issue.explanation,
                    "suggestion": issue.suggestion,
                    "code_snippet": issue.code_snippet,
                    "optimized_code": issue.optimized_code,
                    "confidence": issue.confidence,
                    "file_path": issue.file_path
                })
        
        # 按严重程度排序
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_issues.sort(key=lambda x: severity_order.get(x["severity"], 4))
        
        # 统计信息
        category_counts = {
            cat: len(issues)
            for cat, issues in result.issues_by_category.items()
        }
        
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for issue in all_issues:
            severity_counts[issue["severity"]] += 1
        
        # 计算严重程度分数
        severity_weights = {"critical": 10, "high": 5, "medium": 3, "low": 1}
        severity_score = sum(
            severity_counts[sev] * severity_weights[sev]
            for sev in severity_counts
        )
        
        # 确定总体评级
        if severity_score == 0:
            overall_rating = "A"
            rating_description = "优秀 - 未发现问题"
        elif severity_score <= 5:
            overall_rating = "B"
            rating_description = "良好 - 仅有轻微问题"
        elif severity_score <= 15:
            overall_rating = "C"
            rating_description = "一般 - 建议优化"
        elif severity_score <= 30:
            overall_rating = "D"
            rating_description = "较差 - 需要改进"
        else:
            overall_rating = "F"
            rating_description = "很差 - 存在严重问题"
        
        report_data = {
            "file_path": result.file_path,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_issues": result.total_issues,
            "issues": all_issues,
            "statistics": {
                "by_category": category_counts,
                "by_severity": severity_counts,
                "severity_score": severity_score
            },
            "rating": {
                "grade": overall_rating,
                "description": rating_description
            },
            "suggestions": suggestions or [],
            "complexity_metrics": complexity_metrics,
            "pattern_analysis": pattern_analysis,
            "beginner_friendly": self.beginner_friendly
        }
        
        return report_data
    
    def _render_html(self, data: Dict[str, Any]) -> str:
        """渲染HTML模板"""
        # 定义CSS样式
        css = self._get_css()
        
        # 定义JavaScript
        js = self._get_javascript()
        
        # 生成HTML内容
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>代码优化分析报告</title>
    <style>
{css}
    </style>
</head>
<body>
    <div class="container">
        <!-- 头部 -->
        <header class="header">
            <div class="header-content">
                <h1>代码优化分析报告</h1>
                <p class="subtitle">智能代码优化助手</p>
            </div>
            <div class="header-meta">
                <p><strong>文件:</strong> {data['file_path']}</p>
                <p><strong>生成时间:</strong> {data['generated_at']}</p>
            </div>
        </header>
        
        <!-- 总体评级 -->
        <section class="rating-section">
            <div class="rating-card rating-{data['rating']['grade'].lower()}">
                <div class="rating-grade">{data['rating']['grade']}</div>
                <div class="rating-desc">{data['rating']['description']}</div>
            </div>
            <div class="summary-stats">
                <div class="stat-card">
                    <div class="stat-value">{data['total_issues']}</div>
                    <div class="stat-label">总问题数</div>
                </div>
                <div class="stat-card critical">
                    <div class="stat-value">{data['statistics']['by_severity']['critical']}</div>
                    <div class="stat-label">严重问题</div>
                </div>
                <div class="stat-card high">
                    <div class="stat-value">{data['statistics']['by_severity']['high']}</div>
                    <div class="stat-label">高危问题</div>
                </div>
                <div class="stat-card medium">
                    <div class="stat-value">{data['statistics']['by_severity']['medium']}</div>
                    <div class="stat-label">中等问题</div>
                </div>
                <div class="stat-card low">
                    <div class="stat-value">{data['statistics']['by_severity']['low']}</div>
                    <div class="stat-label">轻微问题</div>
                </div>
            </div>
        </section>
        
        <!-- 问题分类统计 -->
        <section class="section">
            <h2 class="section-title">问题分类统计</h2>
            <div class="category-grid">
                <div class="category-card">
                    <div class="category-icon">⚡</div>
                    <div class="category-name">性能问题</div>
                    <div class="category-count">{data['statistics']['by_category'].get('performance', 0)}</div>
                </div>
                <div class="category-card">
                    <div class="category-icon">🔧</div>
                    <div class="category-name">资源泄漏</div>
                    <div class="category-count">{data['statistics']['by_category'].get('resource_leak', 0)}</div>
                </div>
                <div class="category-card">
                    <div class="category-icon">⚠️</div>
                    <div class="category-name">潜在错误</div>
                    <div class="category-count">{data['statistics']['by_category'].get('error', 0)}</div>
                </div>
                <div class="category-card">
                    <div class="category-icon">📝</div>
                    <div class="category-name">代码质量</div>
                    <div class="category-count">{data['statistics']['by_category'].get('code_quality', 0)}</div>
                </div>
            </div>
        </section>
        
        <!-- 问题列表 -->
        <section class="section">
            <h2 class="section-title">问题详情</h2>
            <div class="issues-container">
                {self._render_issues(data['issues'])}
            </div>
        </section>
        
        <!-- 优化建议 -->
        {self._render_suggestions(data['suggestions']) if data['suggestions'] else ''}
        
        <!-- 复杂度分析 -->
        {self._render_complexity(data['complexity_metrics']) if data.get('complexity_metrics') else ''}
        
        <!-- 模式分析 -->
        {self._render_pattern_analysis(data['pattern_analysis']) if data.get('pattern_analysis') else ''}
        
        <!-- 页脚 -->
        <footer class="footer">
            <p>智能代码优化助手 v1.0.0</p>
            <p>通过静态代码分析和机器学习技术提升代码质量</p>
        </footer>
    </div>
    
    <script>
{js}
    </script>
</body>
</html>
"""
        return html
    
    def _render_issues(self, issues: List[Dict]) -> str:
        """渲染问题列表"""
        if not issues:
            return """
                <div class="no-issues">
                    <div class="no-issues-icon">✨</div>
                    <p>太棒了！未发现任何问题</p>
                </div>
            """
        
        html_parts = []
        for i, issue in enumerate(issues):
            severity_class = f"severity-{issue['severity']}"
            severity_labels = {
                "critical": "严重",
                "high": "高危",
                "medium": "中等",
                "low": "轻微"
            }
            category_labels = {
                "performance": "性能问题",
                "resource_leak": "资源泄漏",
                "error": "潜在错误",
                "code_quality": "代码质量"
            }
            
            issue_id = f"issue-{i}"
            
            html_parts.append(f"""
                <div class="issue-card {severity_class}" id="{issue_id}">
                    <div class="issue-header" onclick="toggleIssue('{issue_id}')">
                        <div class="issue-badge {severity_class}">
                            {severity_labels.get(issue['severity'], issue['severity'])}
                        </div>
                        <div class="issue-info">
                            <div class="issue-category">{category_labels.get(issue['category'], issue['category'])}</div>
                            <div class="issue-message">{issue['message']}</div>
                        </div>
                        <div class="issue-location">
                            第 {issue['line_number']} 行
                        </div>
                        <div class="issue-toggle">▼</div>
                    </div>
                    <div class="issue-details" id="{issue_id}-details">
                        <div class="detail-section">
                            <h4>问题说明</h4>
                            <p>{issue['explanation']}</p>
                        </div>
                        <div class="detail-section">
                            <h4>优化建议</h4>
                            <p>{issue['suggestion']}</p>
                        </div>
                        {f'''
                        <div class="detail-section">
                            <h4>问题代码</h4>
                            <pre class="code-block">{self._escape_html(issue['code_snippet'])}</pre>
                        </div>
                        ''' if issue.get('code_snippet') else ''}
                        {f'''
                        <div class="detail-section">
                            <h4>优化后代码</h4>
                            <pre class="code-block optimized">{self._escape_html(issue['optimized_code'])}</pre>
                        </div>
                        ''' if issue.get('optimized_code') else ''}
                    </div>
                </div>
            """)
        
        return "\n".join(html_parts)
    
    def _render_suggestions(self, suggestions: List[Dict]) -> str:
        """渲染优化建议"""
        if not suggestions:
            return ""
        
        html_parts = ["""
        <section class="section">
            <h2 class="section-title">优化建议</h2>
            <div class="suggestions-container">
        """]
        
        for i, suggestion in enumerate(suggestions):
            html_parts.append(f"""
                <div class="suggestion-card">
                    <div class="suggestion-title">{suggestion.get('title', '建议')}</div>
                    <div class="suggestion-content">
                        <p><strong>问题:</strong> {suggestion.get('problem', '')}</p>
                        <p><strong>解决方案:</strong> {suggestion.get('solution', '')}</p>
                        <p><strong>预期收益:</strong> {suggestion.get('expected_benefit', '')}</p>
                        <p><strong>实现难度:</strong> {suggestion.get('implementation_difficulty', 'medium')}</p>
                    </div>
                </div>
            """)
        
        html_parts.append("""
            </div>
        </section>
        """)
        
        return "\n".join(html_parts)
    
    def _render_complexity(self, metrics: Dict) -> str:
        """渲染复杂度分析"""
        if not metrics:
            return ""
        
        basic = metrics.get("basic_metrics", {})
        complexity = metrics.get("complexity_metrics", {})
        structure = metrics.get("structure_metrics", {})
        rating = metrics.get("rating", {})
        
        html = f"""
        <section class="section">
            <h2 class="section-title">复杂度分析</h2>
            <div class="complexity-grid">
                <div class="complexity-card">
                    <h4>基础指标</h4>
                    <ul>
                        <li>总行数: {basic.get('total_lines', 0)}</li>
                        <li>代码行: {basic.get('code_lines', 0)}</li>
                        <li>注释行: {basic.get('comment_lines', 0)}</li>
                        <li>空行: {basic.get('blank_lines', 0)}</li>
                    </ul>
                </div>
                <div class="complexity-card">
                    <h4>复杂度指标</h4>
                    <ul>
                        <li>圈复杂度: {complexity.get('cyclomatic_complexity', 0)}</li>
                        <li>认知复杂度: {complexity.get('cognitive_complexity', 0)}</li>
                        <li>最大嵌套深度: {complexity.get('max_nesting_depth', 0)}</li>
                        <li>平均嵌套深度: {complexity.get('average_nesting_depth', 0)}</li>
                    </ul>
                </div>
                <div class="complexity-card">
                    <h4>结构指标</h4>
                    <ul>
                        <li>函数数: {structure.get('total_functions', 0)}</li>
                        <li>类数: {structure.get('total_classes', 0)}</li>
                        <li>循环数: {structure.get('total_loops', 0)}</li>
                        <li>条件数: {structure.get('total_conditionals', 0)}</li>
                    </ul>
                </div>
                <div class="complexity-card">
                    <h4>可维护性评级</h4>
                    <div class="rating-display">
                        <span class="rating-grade">{rating.get('complexity_rating', 'N/A')}</span>
                        <span class="rating-score">{rating.get('maintainability_index', 0):.1f}</span>
                    </div>
                </div>
            </div>
        </section>
        """
        return html
    
    def _render_pattern_analysis(self, analysis: Dict) -> str:
        """渲染模式分析"""
        if not analysis:
            return ""
        
        patterns = analysis.get("patterns", [])
        stats = analysis.get("statistics", {})
        quality = analysis.get("quality_score", {})
        
        html_parts = ["""
        <section class="section">
            <h2 class="section-title">模式分析</h2>
        """]
        
        if quality:
            html_parts.append(f"""
            <div class="quality-summary">
                <div class="quality-score">
                    <span class="score-value">{quality.get('score', 0):.1f}</span>
                    <span class="score-label">质量分数</span>
                </div>
                <div class="quality-grade">
                    <span class="grade-value">{quality.get('grade', 'N/A')}</span>
                    <span class="grade-label">{quality.get('description', '')}</span>
                </div>
            </div>
            """)
        
        if patterns:
            html_parts.append("""
            <div class="patterns-container">
                <h4>检测到的模式</h4>
            """)
            
            for pattern in patterns:
                icon = "⚠️" if pattern.get("is_antipattern") else "✅"
                html_parts.append(f"""
                    <div class="pattern-card">
                        <span class="pattern-icon">{icon}</span>
                        <div class="pattern-info">
                            <div class="pattern-name">{pattern.get('name', '')}</div>
                            <div class="pattern-desc">{pattern.get('description', '')}</div>
                        </div>
                    </div>
                """)
            
            html_parts.append("</div>")
        
        html_parts.append("</section>")
        
        return "\n".join(html_parts)
    
    def _get_css(self) -> str:
        """获取CSS样式"""
        return """
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            
            .container {
                max-width: 1200px;
                margin: 0 auto;
                background: white;
                border-radius: 16px;
                box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
                overflow: hidden;
            }
            
            .header {
                background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
                color: white;
                padding: 40px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            
            .header-content h1 {
                font-size: 2rem;
                margin-bottom: 8px;
            }
            
            .header-content .subtitle {
                color: #a0aec0;
                font-size: 1rem;
            }
            
            .header-meta {
                text-align: right;
                color: #a0aec0;
            }
            
            .header-meta p {
                margin: 4px 0;
            }
            
            .header-meta strong {
                color: white;
            }
            
            .rating-section {
                display: flex;
                padding: 40px;
                background: #f8fafc;
                gap: 40px;
                flex-wrap: wrap;
            }
            
            .rating-card {
                background: white;
                padding: 30px 50px;
                border-radius: 16px;
                text-align: center;
                box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
            }
            
            .rating-grade {
                font-size: 4rem;
                font-weight: bold;
                line-height: 1;
            }
            
            .rating-a .rating-grade { color: #10b981; }
            .rating-b .rating-grade { color: #3b82f6; }
            .rating-c .rating-grade { color: #f59e0b; }
            .rating-d .rating-grade { color: #ef4444; }
            .rating-f .rating-grade { color: #dc2626; }
            
            .rating-desc {
                margin-top: 10px;
                color: #64748b;
                font-size: 0.95rem;
            }
            
            .summary-stats {
                display: flex;
                gap: 20px;
                flex-wrap: wrap;
                flex: 1;
                justify-content: center;
            }
            
            .stat-card {
                background: white;
                padding: 20px 30px;
                border-radius: 12px;
                text-align: center;
                min-width: 100px;
                box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
            }
            
            .stat-value {
                font-size: 2rem;
                font-weight: bold;
                color: #1e293b;
            }
            
            .stat-card.critical .stat-value { color: #dc2626; }
            .stat-card.high .stat-value { color: #ef4444; }
            .stat-card.medium .stat-value { color: #f59e0b; }
            .stat-card.low .stat-value { color: #3b82f6; }
            
            .stat-label {
                margin-top: 5px;
                color: #64748b;
                font-size: 0.85rem;
            }
            
            .section {
                padding: 40px;
                border-bottom: 1px solid #e2e8f0;
            }
            
            .section:last-child {
                border-bottom: none;
            }
            
            .section-title {
                font-size: 1.5rem;
                color: #1e293b;
                margin-bottom: 25px;
                padding-bottom: 10px;
                border-bottom: 3px solid #667eea;
                display: inline-block;
            }
            
            .category-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
            }
            
            .category-card {
                background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
                padding: 25px;
                border-radius: 12px;
                text-align: center;
                transition: transform 0.3s ease, box-shadow 0.3s ease;
            }
            
            .category-card:hover {
                transform: translateY(-5px);
                box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
            }
            
            .category-icon {
                font-size: 2.5rem;
                margin-bottom: 10px;
            }
            
            .category-name {
                color: #475569;
                font-size: 0.95rem;
                margin-bottom: 5px;
            }
            
            .category-count {
                font-size: 2rem;
                font-weight: bold;
                color: #1e293b;
            }
            
            .issues-container {
                display: flex;
                flex-direction: column;
                gap: 15px;
            }
            
            .issue-card {
                background: white;
                border-radius: 12px;
                overflow: hidden;
                box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
                border: 1px solid #e2e8f0;
                transition: box-shadow 0.3s ease;
            }
            
            .issue-card:hover {
                box-shadow: 0 5px 20px rgba(0, 0, 0, 0.1);
            }
            
            .issue-header {
                display: flex;
                align-items: center;
                padding: 20px;
                cursor: pointer;
                gap: 15px;
            }
            
            .issue-badge {
                padding: 6px 14px;
                border-radius: 20px;
                font-size: 0.8rem;
                font-weight: bold;
                text-transform: uppercase;
                min-width: 60px;
                text-align: center;
            }
            
            .severity-critical .issue-badge {
                background: #fef2f2;
                color: #dc2626;
            }
            
            .severity-high .issue-badge {
                background: #fef2f2;
                color: #ef4444;
            }
            
            .severity-medium .issue-badge {
                background: #fffbeb;
                color: #f59e0b;
            }
            
            .severity-low .issue-badge {
                background: #eff6ff;
                color: #3b82f6;
            }
            
            .issue-info {
                flex: 1;
            }
            
            .issue-category {
                font-size: 0.8rem;
                color: #64748b;
                margin-bottom: 4px;
            }
            
            .issue-message {
                color: #1e293b;
                font-weight: 500;
            }
            
            .issue-location {
                color: #64748b;
                font-size: 0.9rem;
                min-width: 80px;
                text-align: right;
            }
            
            .issue-toggle {
                color: #94a3b8;
                transition: transform 0.3s ease;
            }
            
            .issue-details {
                display: none;
                padding: 20px;
                background: #f8fafc;
                border-top: 1px solid #e2e8f0;
            }
            
            .issue-details.show {
                display: block;
            }
            
            .detail-section {
                margin-bottom: 20px;
            }
            
            .detail-section:last-child {
                margin-bottom: 0;
            }
            
            .detail-section h4 {
                color: #475569;
                margin-bottom: 10px;
                font-size: 0.95rem;
            }
            
            .detail-section p {
                color: #334155;
                line-height: 1.6;
            }
            
            .code-block {
                background: #1e293b;
                color: #e2e8f0;
                padding: 15px;
                border-radius: 8px;
                font-family: 'Fira Code', 'Consolas', monospace;
                font-size: 0.9rem;
                overflow-x: auto;
                white-space: pre-wrap;
                margin-top: 10px;
            }
            
            .code-block.optimized {
                background: #065f46;
                color: #d1fae5;
            }
            
            .no-issues {
                text-align: center;
                padding: 60px;
                color: #64748b;
            }
            
            .no-issues-icon {
                font-size: 4rem;
                margin-bottom: 20px;
            }
            
            .suggestions-container {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 20px;
            }
            
            .suggestion-card {
                background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
                padding: 25px;
                border-radius: 12px;
                border-left: 4px solid #0ea5e9;
            }
            
            .suggestion-title {
                font-weight: bold;
                color: #0c4a6e;
                margin-bottom: 15px;
                font-size: 1.1rem;
            }
            
            .suggestion-content p {
                margin: 8px 0;
                color: #374151;
                line-height: 1.5;
            }
            
            .complexity-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 20px;
            }
            
            .complexity-card {
                background: #f8fafc;
                padding: 25px;
                border-radius: 12px;
            }
            
            .complexity-card h4 {
                color: #475569;
                margin-bottom: 15px;
                padding-bottom: 10px;
                border-bottom: 2px solid #e2e8f0;
            }
            
            .complexity-card ul {
                list-style: none;
            }
            
            .complexity-card li {
                padding: 8px 0;
                color: #334155;
                border-bottom: 1px dashed #e2e8f0;
            }
            
            .complexity-card li:last-child {
                border-bottom: none;
            }
            
            .rating-display {
                text-align: center;
                padding: 20px;
            }
            
            .rating-display .rating-grade {
                font-size: 3rem;
                font-weight: bold;
                display: block;
            }
            
            .rating-display .rating-score {
                color: #64748b;
                font-size: 0.9rem;
            }
            
            .quality-summary {
                display: flex;
                justify-content: center;
                gap: 40px;
                margin-bottom: 30px;
                padding: 30px;
                background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%);
                border-radius: 12px;
            }
            
            .quality-score, .quality-grade {
                text-align: center;
            }
            
            .score-value, .grade-value {
                font-size: 2.5rem;
                font-weight: bold;
                display: block;
            }
            
            .score-value { color: #16a34a; }
            .score-label, .grade-label {
                color: #64748b;
                font-size: 0.9rem;
            }
            
            .patterns-container {
                display: flex;
                flex-direction: column;
                gap: 10px;
            }
            
            .patterns-container h4 {
                color: #475569;
                margin-bottom: 10px;
            }
            
            .pattern-card {
                display: flex;
                align-items: center;
                gap: 15px;
                padding: 15px 20px;
                background: #f8fafc;
                border-radius: 8px;
            }
            
            .pattern-icon {
                font-size: 1.5rem;
            }
            
            .pattern-name {
                font-weight: 500;
                color: #1e293b;
            }
            
            .pattern-desc {
                font-size: 0.85rem;
                color: #64748b;
            }
            
            .footer {
                background: #f8fafc;
                padding: 30px;
                text-align: center;
                color: #64748b;
            }
            
            .footer p:first-child {
                font-weight: bold;
                margin-bottom: 5px;
                color: #475569;
            }
            
            @media (max-width: 768px) {
                .header {
                    flex-direction: column;
                    text-align: center;
                    gap: 20px;
                }
                
                .header-meta {
                    text-align: center;
                }
                
                .rating-section {
                    flex-direction: column;
                }
                
                .summary-stats {
                    justify-content: stretch;
                }
                
                .stat-card {
                    flex: 1;
                }
                
                .issue-header {
                    flex-wrap: wrap;
                }
                
                .issue-location {
                    order: 3;
                    width: 100%;
                    text-align: left;
                    margin-top: 10px;
                }
            }
        """
    
    def _get_javascript(self) -> str:
        """获取JavaScript代码"""
        return """
            function toggleIssue(issueId) {
                const details = document.getElementById(issueId + '-details');
                const toggle = document.querySelector('#' + issueId + ' .issue-toggle');
                
                if (details.classList.contains('show')) {
                    details.classList.remove('show');
                    toggle.textContent = '▼';
                } else {
                    details.classList.add('show');
                    toggle.textContent = '▲';
                }
            }
            
            // 自动展开严重问题
            document.addEventListener('DOMContentLoaded', function() {
                const criticalIssues = document.querySelectorAll('.issue-card.severity-critical');
                criticalIssues.forEach(function(card) {
                    const issueId = card.id;
                    toggleIssue(issueId);
                });
                
                const highIssues = document.querySelectorAll('.issue-card.severity-high');
                highIssues.forEach(function(card) {
                    const issueId = card.id;
                    toggleIssue(issueId);
                });
            });
        """
    
    def _escape_html(self, text: str) -> str:
        """转义HTML特殊字符"""
        if not text:
            return ""
        
        html_escape_table = {
            "&": "&amp;",
            '"': "&quot;",
            "'": "&apos;",
            ">": "&gt;",
            "<": "&lt;",
        }
        
        return "".join(html_escape_table.get(c, c) for c in text)
    
    def _save_to_file(self, content: str, output_path: str):
        """保存到文件"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
