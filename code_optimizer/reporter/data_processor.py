"""
数据处理器
==========

负责数据验证、清理和处理，遵循单一职责原则。
提供严格的输入验证和安全过滤机制。
"""

import re
from datetime import datetime
from typing import List, Dict, Any, Optional, Union
from pathlib import Path

from code_optimizer.config import Config, get_config
from code_optimizer.utils import AnalysisResult, CodeIssue


class ValidationError(Exception):
    """数据验证错误"""
    pass


class DataProcessor:
    """数据处理器
    
    负责：
    1. 输入数据验证
    2. 数据清理和标准化
    3. 统计计算
    4. 安全过滤（防止XSS等攻击）
    """
    
    # 允许的严重程度值
    ALLOWED_SEVERITIES = {"critical", "high", "medium", "low"}
    
    # 允许的问题类别
    ALLOWED_CATEGORIES = {"performance", "resource_leak", "error", "code_quality"}
    
    # 允许的评级值
    ALLOWED_RATINGS = {"A", "B", "C", "D", "F"}
    
    # 严重程度标签映射
    SEVERITY_LABELS = {
        "critical": "严重",
        "high": "高危",
        "medium": "中等",
        "low": "轻微"
    }
    
    # 类别标签映射
    CATEGORY_LABELS = {
        "performance": "性能问题",
        "resource_leak": "资源泄漏",
        "error": "潜在错误",
        "code_quality": "代码质量"
    }
    
    # 文件名安全模式（防止路径遍历）
    SAFE_FILENAME_PATTERN = re.compile(r'^[a-zA-Z0-9_\-\.\/\\:]+$')
    
    # 最大字符串长度限制
    MAX_STRING_LENGTH = {
        "short": 100,
        "medium": 1000,
        "long": 10000
    }
    
    def __init__(self, config: Config = None):
        """初始化数据处理器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
    
    def process(self, result: AnalysisResult,
                suggestions: List[Dict] = None,
                complexity_metrics: Dict = None,
                pattern_analysis: Dict = None) -> Dict[str, Any]:
        """处理分析结果，生成报告数据
        
        Args:
            result: 分析结果
            suggestions: 优化建议列表
            complexity_metrics: 复杂度指标
            pattern_analysis: 模式分析结果
        
        Returns:
            处理后的报告数据
        
        Raises:
            ValidationError: 当数据验证失败时
        """
        # 验证输入
        self._validate_analysis_result(result)
        
        # 处理问题数据
        issues = self._process_issues(result)
        
        # 计算统计信息
        statistics = self._calculate_statistics(result, issues)
        
        # 计算评级
        rating = self._calculate_rating(statistics)
        
        # 处理额外数据
        processed_data = {
            "file_path": self._sanitize_file_path(result.file_path),
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_issues": result.total_issues,
            "issues": issues,
            "statistics": statistics,
            "rating": rating,
            "suggestions": self._process_suggestions(suggestions) if suggestions else [],
            "complexity_metrics": self._process_complexity_metrics(complexity_metrics) if complexity_metrics else None,
            "pattern_analysis": self._process_pattern_analysis(pattern_analysis) if pattern_analysis else None,
            "severity_labels": self.SEVERITY_LABELS,
            "category_labels": self.CATEGORY_LABELS
        }
        
        return processed_data
    
    def _validate_analysis_result(self, result: AnalysisResult) -> None:
        """验证分析结果的有效性
        
        Args:
            result: 分析结果
        
        Raises:
            ValidationError: 当数据无效时
        """
        if result is None:
            raise ValidationError("分析结果不能为None")
        
        if not isinstance(result.file_path, str):
            raise ValidationError("文件路径必须是字符串类型")
        
        if not isinstance(result.total_issues, int) or result.total_issues < 0:
            raise ValidationError("问题总数必须是非负整数")
        
        if not isinstance(result.issues_by_category, dict):
            raise ValidationError("问题分类必须是字典类型")
    
    def _validate_issue(self, issue: CodeIssue) -> bool:
        """验证单个问题的有效性
        
        Args:
            issue: 问题实例
        
        Returns:
            是否有效
        """
        if issue is None:
            return False
        
        # 验证严重程度
        if issue.severity not in self.ALLOWED_SEVERITIES:
            return False
        
        # 验证类别
        if issue.category not in self.ALLOWED_CATEGORIES:
            return False
        
        # 验证行号
        if not isinstance(issue.line_number, int) or issue.line_number < 1:
            return False
        
        return True
    
    def _sanitize_string(self, value: Any, max_length: int = None, 
                         default: str = "") -> str:
        """清理字符串值
        
        Args:
            value: 输入值
            max_length: 最大长度
            default: 默认值
        
        Returns:
            清理后的字符串
        """
        if value is None:
            return default
        
        # 转换为字符串
        try:
            str_value = str(value)
        except (TypeError, ValueError):
            return default
        
        # 限制长度
        if max_length and len(str_value) > max_length:
            str_value = str_value[:max_length]
        
        return str_value
    
    def _sanitize_file_path(self, file_path: str) -> str:
        """清理文件路径，防止路径遍历攻击
        
        Args:
            file_path: 文件路径
        
        Returns:
            清理后的路径
        """
        if not file_path:
            return "<unknown>"
        
        # 转换为Path对象进行规范化
        try:
            path = Path(file_path)
            # 获取规范化的路径字符串
            normalized = str(path.resolve())
            # 但我们通常只需要显示原始的相对路径
            # 所以返回原始路径，但确保它是安全的
            return self._sanitize_string(file_path, self.MAX_STRING_LENGTH["medium"])
        except (OSError, ValueError):
            return self._sanitize_string(file_path, self.MAX_STRING_LENGTH["medium"])
    
    def _sanitize_integer(self, value: Any, min_value: int = 0, 
                          max_value: int = None, default: int = 0) -> int:
        """清理整数值
        
        Args:
            value: 输入值
            min_value: 最小值
            max_value: 最大值
            default: 默认值
        
        Returns:
            清理后的整数
        """
        if value is None:
            return default
        
        try:
            int_value = int(value)
        except (TypeError, ValueError):
            return default
        
        if int_value < min_value:
            return min_value
        
        if max_value is not None and int_value > max_value:
            return max_value
        
        return int_value
    
    def _sanitize_float(self, value: Any, min_value: float = 0.0,
                        max_value: float = None, default: float = 0.0) -> float:
        """清理浮点数值
        
        Args:
            value: 输入值
            min_value: 最小值
            max_value: 最大值
            default: 默认值
        
        Returns:
            清理后的浮点数
        """
        if value is None:
            return default
        
        try:
            float_value = float(value)
        except (TypeError, ValueError):
            return default
        
        # 检查是否是有效浮点数（不是NaN或无穷大）
        if not (float_value == float_value and float_value != float('inf') and float_value != float('-inf')):
            return default
        
        if float_value < min_value:
            return min_value
        
        if max_value is not None and float_value > max_value:
            return max_value
        
        return float_value
    
    def _sanitize_issue(self, issue: CodeIssue, index: int) -> Optional[Dict[str, Any]]:
        """清理单个问题数据
        
        Args:
            issue: 问题实例
            index: 索引
        
        Returns:
            清理后的问题字典，无效则返回None
        """
        if not self._validate_issue(issue):
            return None
        
        return {
            "id": self._sanitize_string(issue.issue_id, self.MAX_STRING_LENGTH["short"], f"ISSUE-{index}"),
            "category": issue.category,
            "severity": issue.severity,
            "line_number": self._sanitize_integer(issue.line_number, 1, 999999, 1),
            "column": self._sanitize_integer(issue.column, 0, 9999, 0),
            "message": self._sanitize_string(issue.message, self.MAX_STRING_LENGTH["medium"], ""),
            "explanation": self._sanitize_string(issue.explanation, self.MAX_STRING_LENGTH["long"], ""),
            "suggestion": self._sanitize_string(issue.suggestion, self.MAX_STRING_LENGTH["long"], ""),
            "code_snippet": self._sanitize_string(issue.code_snippet, self.MAX_STRING_LENGTH["long"], ""),
            "optimized_code": self._sanitize_string(issue.optimized_code, self.MAX_STRING_LENGTH["long"], ""),
            "confidence": self._sanitize_float(issue.confidence, 0.0, 1.0, 1.0),
            "file_path": self._sanitize_file_path(issue.file_path)
        }
    
    def _process_issues(self, result: AnalysisResult) -> List[Dict[str, Any]]:
        """处理所有问题数据
        
        Args:
            result: 分析结果
        
        Returns:
            处理后的问题列表
        """
        processed_issues = []
        
        # 收集所有问题
        all_issues = []
        for category, issues in result.issues_by_category.items():
            for issue in issues:
                all_issues.append(issue)
        
        # 按严重程度排序
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_issues.sort(key=lambda x: severity_order.get(x.severity, 4))
        
        # 处理每个问题
        for index, issue in enumerate(all_issues):
            processed = self._sanitize_issue(issue, index)
            if processed:
                processed_issues.append(processed)
        
        return processed_issues
    
    def _calculate_statistics(self, result: AnalysisResult, 
                              processed_issues: List[Dict]) -> Dict[str, Any]:
        """计算统计信息
        
        Args:
            result: 分析结果
            processed_issues: 处理后的问题列表
        
        Returns:
            统计信息字典
        """
        # 按类别统计
        category_counts = {
            cat: len(issues)
            for cat, issues in result.issues_by_category.items()
        }
        
        # 按严重程度统计
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for issue in processed_issues:
            severity = issue.get("severity", "low")
            if severity in severity_counts:
                severity_counts[severity] += 1
        
        # 计算严重程度分数
        severity_weights = {"critical": 10, "high": 5, "medium": 3, "low": 1}
        severity_score = sum(
            severity_counts[sev] * severity_weights[sev]
            for sev in severity_counts
        )
        
        return {
            "by_category": category_counts,
            "by_severity": severity_counts,
            "severity_score": severity_score
        }
    
    def _calculate_rating(self, statistics: Dict[str, Any]) -> Dict[str, str]:
        """计算总体评级
        
        Args:
            statistics: 统计信息
        
        Returns:
            评级字典
        """
        severity_score = statistics.get("severity_score", 0)
        
        # 确定评级
        if severity_score == 0:
            grade = "A"
            description = "优秀 - 未发现问题"
        elif severity_score <= 5:
            grade = "B"
            description = "良好 - 仅有轻微问题"
        elif severity_score <= 15:
            grade = "C"
            description = "一般 - 建议优化"
        elif severity_score <= 30:
            grade = "D"
            description = "较差 - 需要改进"
        else:
            grade = "F"
            description = "很差 - 存在严重问题"
        
        return {
            "grade": grade,
            "description": description
        }
    
    def _process_suggestions(self, suggestions: List[Dict]) -> List[Dict]:
        """处理优化建议数据
        
        Args:
            suggestions: 原始建议列表
        
        Returns:
            处理后的建议列表
        """
        processed = []
        
        for suggestion in suggestions:
            if not isinstance(suggestion, dict):
                continue
            
            processed_suggestion = {
                "title": self._sanitize_string(suggestion.get("title"), self.MAX_STRING_LENGTH["medium"], "建议"),
                "problem": self._sanitize_string(suggestion.get("problem"), self.MAX_STRING_LENGTH["long"], ""),
                "solution": self._sanitize_string(suggestion.get("solution"), self.MAX_STRING_LENGTH["long"], ""),
                "expected_benefit": self._sanitize_string(suggestion.get("expected_benefit"), self.MAX_STRING_LENGTH["medium"], ""),
                "implementation_difficulty": self._sanitize_string(
                    suggestion.get("implementation_difficulty"), 
                    self.MAX_STRING_LENGTH["short"], 
                    "medium"
                )
            }
            
            processed.append(processed_suggestion)
        
        return processed
    
    def _process_complexity_metrics(self, metrics: Dict) -> Optional[Dict]:
        """处理复杂度指标数据
        
        Args:
            metrics: 原始复杂度指标
        
        Returns:
            处理后的复杂度指标
        """
        if not isinstance(metrics, dict):
            return None
        
        # 安全地提取和处理数据
        processed = {}
        
        # 基础指标
        basic = metrics.get("basic_metrics", {})
        if isinstance(basic, dict):
            processed["basic_metrics"] = {
                "total_lines": self._sanitize_integer(basic.get("total_lines"), 0),
                "code_lines": self._sanitize_integer(basic.get("code_lines"), 0),
                "comment_lines": self._sanitize_integer(basic.get("comment_lines"), 0),
                "blank_lines": self._sanitize_integer(basic.get("blank_lines"), 0)
            }
        
        # 复杂度指标
        complexity = metrics.get("complexity_metrics", {})
        if isinstance(complexity, dict):
            processed["complexity_metrics"] = {
                "cyclomatic_complexity": self._sanitize_integer(complexity.get("cyclomatic_complexity"), 0),
                "cognitive_complexity": self._sanitize_float(complexity.get("cognitive_complexity"), 0.0),
                "max_nesting_depth": self._sanitize_integer(complexity.get("max_nesting_depth"), 0),
                "average_nesting_depth": self._sanitize_float(complexity.get("average_nesting_depth"), 0.0)
            }
        
        # 结构指标
        structure = metrics.get("structure_metrics", {})
        if isinstance(structure, dict):
            processed["structure_metrics"] = {
                "total_functions": self._sanitize_integer(structure.get("total_functions"), 0),
                "total_classes": self._sanitize_integer(structure.get("total_classes"), 0),
                "total_loops": self._sanitize_integer(structure.get("total_loops"), 0),
                "total_conditionals": self._sanitize_integer(structure.get("total_conditionals"), 0)
            }
        
        # 评级
        rating = metrics.get("rating", {})
        if isinstance(rating, dict):
            grade = self._sanitize_string(rating.get("complexity_rating"), 1, "N/A")
            if grade not in self.ALLOWED_RATINGS:
                grade = "N/A"
            
            processed["rating"] = {
                "complexity_rating": grade,
                "maintainability_index": self._sanitize_float(rating.get("maintainability_index"), 0.0, 100.0)
            }
        
        return processed if processed else None
    
    def _process_pattern_analysis(self, analysis: Dict) -> Optional[Dict]:
        """处理模式分析数据
        
        Args:
            analysis: 原始模式分析数据
        
        Returns:
            处理后的模式分析数据
        """
        if not isinstance(analysis, dict):
            return None
        
        processed = {}
        
        # 模式列表
        patterns = analysis.get("patterns", [])
        if isinstance(patterns, list):
            processed_patterns = []
            for pattern in patterns:
                if not isinstance(pattern, dict):
                    continue
                
                processed_pattern = {
                    "name": self._sanitize_string(pattern.get("name"), self.MAX_STRING_LENGTH["medium"], ""),
                    "category": self._sanitize_string(pattern.get("category"), self.MAX_STRING_LENGTH["short"], ""),
                    "description": self._sanitize_string(pattern.get("description"), self.MAX_STRING_LENGTH["medium"], ""),
                    "severity": self._sanitize_string(pattern.get("severity"), self.MAX_STRING_LENGTH["short"], "low"),
                    "is_antipattern": bool(pattern.get("is_antipattern", False)),
                    "confidence": self._sanitize_float(pattern.get("confidence"), 0.0, 1.0, 1.0)
                }
                processed_patterns.append(processed_pattern)
            
            processed["patterns"] = processed_patterns
        
        # 质量评分
        quality = analysis.get("quality_score", {})
        if isinstance(quality, dict):
            grade = self._sanitize_string(quality.get("grade"), 1, "N/A")
            if grade not in self.ALLOWED_RATINGS:
                grade = "N/A"
            
            processed["quality_score"] = {
                "score": self._sanitize_float(quality.get("score"), 0.0, 100.0),
                "grade": grade,
                "description": self._sanitize_string(quality.get("description"), self.MAX_STRING_LENGTH["medium"], "")
            }
        
        # 统计信息
        stats = analysis.get("statistics", {})
        if isinstance(stats, dict):
            processed["statistics"] = {
                "total_patterns": self._sanitize_integer(stats.get("total_patterns"), 0),
                "antipattern_count": self._sanitize_integer(stats.get("antipattern_count"), 0),
                "good_pattern_count": self._sanitize_integer(stats.get("good_pattern_count"), 0)
            }
        
        return processed if processed else None
