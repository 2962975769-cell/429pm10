"""
JSON报告生成器
==============

生成结构化的JSON格式分析报告。
"""

import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from code_optimizer.config import Config, get_config
from code_optimizer.utils import AnalysisResult, CodeIssue


class JSONReporter:
    """JSON报告生成器"""
    
    def __init__(self, config: Config = None):
        """初始化JSON报告生成器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
    
    def generate(self, result: AnalysisResult, output_path: str = None,
                 suggestions: List[Dict] = None,
                 complexity_metrics: Dict = None,
                 pattern_analysis: Dict = None,
                 indent: int = 2) -> str:
        """生成JSON报告
        
        Args:
            result: 分析结果
            output_path: 输出文件路径（可选）
            suggestions: 优化建议列表（可选）
            complexity_metrics: 复杂度指标（可选）
            pattern_analysis: 模式分析结果（可选）
            indent: JSON缩进空格数
        
        Returns:
            JSON字符串
        """
        # 准备报告数据
        report_data = self._prepare_report_data(
            result, suggestions, complexity_metrics, pattern_analysis
        )
        
        # 生成JSON
        json_content = json.dumps(
            report_data,
            indent=indent,
            ensure_ascii=False,
            default=str
        )
        
        # 保存到文件（如果指定了路径）
        if output_path:
            self._save_to_file(json_content, output_path)
        
        return json_content
    
    def _prepare_report_data(self, result: AnalysisResult,
                            suggestions: List[Dict] = None,
                            complexity_metrics: Dict = None,
                            pattern_analysis: Dict = None) -> Dict[str, Any]:
        """准备报告数据"""
        # 收集所有问题
        issues_by_category = {}
        for category, issues in result.issues_by_category.items():
            issues_by_category[category] = [
                self._issue_to_dict(issue) for issue in issues
            ]
        
        # 统计信息
        category_counts = {
            cat: len(issues)
            for cat, issues in result.issues_by_category.items()
        }
        
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        all_issues = []
        for category_issues in result.issues_by_category.values():
            for issue in category_issues:
                severity_counts[issue.severity] += 1
                all_issues.append(self._issue_to_dict(issue))
        
        # 按严重程度排序
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_issues.sort(key=lambda x: severity_order.get(x["severity"], 4))
        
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
        
        # 构建报告数据
        report_data = {
            "metadata": {
                "version": "1.0.0",
                "generated_at": datetime.now().isoformat(),
                "tool": "Code Optimizer Assistant"
            },
            "analysis": {
                "file_path": result.file_path,
                "total_issues": result.total_issues,
                "rating": {
                    "grade": overall_rating,
                    "description": rating_description,
                    "severity_score": severity_score
                },
                "statistics": {
                    "by_category": category_counts,
                    "by_severity": severity_counts
                }
            },
            "issues": {
                "all": all_issues,
                "by_category": issues_by_category
            }
        }
        
        # 添加统计信息（如果有）
        if result.statistics:
            report_data["analysis"]["additional_statistics"] = result.statistics
        
        # 添加优化建议（如果有）
        if suggestions:
            report_data["suggestions"] = suggestions
        
        # 添加复杂度指标（如果有）
        if complexity_metrics:
            report_data["complexity"] = complexity_metrics
        
        # 添加模式分析（如果有）
        if pattern_analysis:
            report_data["pattern_analysis"] = pattern_analysis
        
        return report_data
    
    def _issue_to_dict(self, issue: CodeIssue) -> Dict[str, Any]:
        """将问题转换为字典"""
        return {
            "issue_id": issue.issue_id,
            "category": issue.category,
            "severity": issue.severity,
            "location": {
                "line_number": issue.line_number,
                "column": issue.column,
                "file_path": issue.file_path
            },
            "message": issue.message,
            "explanation": issue.explanation,
            "suggestion": issue.suggestion,
            "code_snippet": issue.code_snippet,
            "optimized_code": issue.optimized_code,
            "confidence": issue.confidence
        }
    
    def generate_summary(self, result: AnalysisResult) -> str:
        """生成摘要JSON
        
        Args:
            result: 分析结果
        
        Returns:
            摘要JSON字符串
        """
        # 统计信息
        category_counts = {
            cat: len(issues)
            for cat, issues in result.issues_by_category.items()
        }
        
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for category_issues in result.issues_by_category.values():
            for issue in category_issues:
                severity_counts[issue.severity] += 1
        
        # 收集关键问题（前10个）
        all_issues = []
        for category_issues in result.issues_by_category.values():
            for issue in category_issues:
                all_issues.append({
                    "line": issue.line_number,
                    "severity": issue.severity,
                    "category": issue.category,
                    "message": issue.message
                })
        
        # 按严重程度排序
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_issues.sort(key=lambda x: severity_order.get(x["severity"], 4))
        
        summary = {
            "file_path": result.file_path,
            "total_issues": result.total_issues,
            "by_category": category_counts,
            "by_severity": severity_counts,
            "key_issues": all_issues[:10]
        }
        
        return json.dumps(summary, indent=2, ensure_ascii=False)
    
    def generate_for_ci(self, result: AnalysisResult) -> str:
        """生成适用于CI/CD的简化JSON
        
        Args:
            result: 分析结果
        
        Returns:
            CI友好的JSON字符串
        """
        # 统计严重问题
        critical_count = 0
        high_count = 0
        
        for category_issues in result.issues_by_category.values():
            for issue in category_issues:
                if issue.severity == "critical":
                    critical_count += 1
                elif issue.severity == "high":
                    high_count += 1
        
        # 确定是否失败
        fail = critical_count > 0 or high_count > 3
        
        ci_report = {
            "success": not fail,
            "fail": fail,
            "file_path": result.file_path,
            "total_issues": result.total_issues,
            "critical_issues": critical_count,
            "high_issues": high_count,
            "summary": f"发现 {result.total_issues} 个问题（严重: {critical_count}, 高危: {high_count}）"
        }
        
        if fail:
            ci_report["error_message"] = "存在严重或过多的高危问题"
        
        return json.dumps(ci_report, indent=2, ensure_ascii=False)
    
    def _save_to_file(self, content: str, output_path: str):
        """保存到文件"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
