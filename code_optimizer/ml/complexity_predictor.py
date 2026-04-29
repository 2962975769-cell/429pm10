"""
复杂度预测器
============

分析和预测代码复杂度，提供重构建议。
使用圈复杂度、代码行数、嵌套深度等指标。
"""

import ast
import re
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from collections import defaultdict

from code_optimizer.config import Config, get_config


@dataclass
class ComplexityMetrics:
    """复杂度指标数据类"""
    # 基础指标
    total_lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    
    # 复杂度指标
    cyclomatic_complexity: int = 0
    cognitive_complexity: float = 0.0
    max_nesting_depth: int = 0
    average_nesting_depth: float = 0.0
    
    # 结构指标
    total_functions: int = 0
    total_classes: int = 0
    total_loops: int = 0
    total_conditionals: int = 0
    total_exceptions: int = 0
    
    # 函数级别指标
    function_metrics: List[Dict[str, Any]] = field(default_factory=list)
    
    # 评级
    complexity_rating: str = "A"
    maintainability_index: float = 100.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "basic_metrics": {
                "total_lines": self.total_lines,
                "code_lines": self.code_lines,
                "comment_lines": self.comment_lines,
                "blank_lines": self.blank_lines
            },
            "complexity_metrics": {
                "cyclomatic_complexity": self.cyclomatic_complexity,
                "cognitive_complexity": round(self.cognitive_complexity, 2),
                "max_nesting_depth": self.max_nesting_depth,
                "average_nesting_depth": round(self.average_nesting_depth, 2)
            },
            "structure_metrics": {
                "total_functions": self.total_functions,
                "total_classes": self.total_classes,
                "total_loops": self.total_loops,
                "total_conditionals": self.total_conditionals,
                "total_exceptions": self.total_exceptions
            },
            "function_metrics": self.function_metrics,
            "rating": {
                "complexity_rating": self.complexity_rating,
                "maintainability_index": round(self.maintainability_index, 2)
            }
        }


class ComplexityPredictor:
    """复杂度预测器"""
    
    def __init__(self, config: Config = None):
        """初始化复杂度预测器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
        
        # 复杂度阈值配置
        self.thresholds = {
            "cyclomatic": {
                "low": 10,      # 简单
                "medium": 20,   # 中等
                "high": 50,     # 复杂
                "critical": 100 # 非常复杂
            },
            "function_lines": {
                "low": 20,
                "medium": 50,
                "high": 100,
                "critical": 200
            },
            "nesting": {
                "low": 2,
                "medium": 4,
                "high": 6,
                "critical": 8
            }
        }
    
    def analyze(self, tree: ast.AST, code: str) -> ComplexityMetrics:
        """分析代码复杂度
        
        Args:
            tree: AST根节点
            code: 源代码字符串
        
        Returns:
            复杂度指标
        """
        metrics = ComplexityMetrics()
        
        # 计算基础指标
        self._calculate_basic_metrics(metrics, code)
        
        # 计算结构指标
        self._calculate_structure_metrics(metrics, tree)
        
        # 计算复杂度指标
        self._calculate_complexity_metrics(metrics, tree)
        
        # 计算函数级别指标
        self._calculate_function_metrics(metrics, tree, code)
        
        # 计算评级
        self._calculate_rating(metrics)
        
        return metrics
    
    def _calculate_basic_metrics(self, metrics: ComplexityMetrics, code: str):
        """计算基础指标"""
        lines = code.split('\n')
        
        metrics.total_lines = len(lines)
        
        code_lines = 0
        comment_lines = 0
        blank_lines = 0
        in_docstring = False
        docstring_delimiter = None
        
        for line in lines:
            stripped = line.strip()
            
            # 空行
            if not stripped:
                blank_lines += 1
                continue
            
            # 文档字符串处理
            if in_docstring:
                comment_lines += 1
                if docstring_delimiter and stripped.endswith(docstring_delimiter):
                    in_docstring = False
                continue
            
            # 开始文档字符串
            if stripped.startswith('"""') or stripped.startswith("'''"):
                comment_lines += 1
                delimiter = stripped[:3]
                if not stripped.endswith(delimiter) or len(stripped) == 3:
                    in_docstring = True
                    docstring_delimiter = delimiter
                continue
            
            # 纯注释行
            if stripped.startswith('#'):
                comment_lines += 1
                continue
            
            # 代码行
            code_lines += 1
            
            # 检查行内注释
            if '#' in stripped:
                # 检查#是否在字符串中（简化处理）
                if not self._is_in_string(stripped, stripped.index('#')):
                    comment_lines += 1
        
        metrics.code_lines = code_lines
        metrics.comment_lines = comment_lines
        metrics.blank_lines = blank_lines
    
    def _is_in_string(self, line: str, position: int) -> bool:
        """检查位置是否在字符串中"""
        in_single = False
        in_double = False
        
        for i, char in enumerate(line[:position]):
            if char == "'" and not in_double:
                if i > 0 and line[i-1] == '\\':
                    continue
                in_single = not in_single
            elif char == '"' and not in_single:
                if i > 0 and line[i-1] == '\\':
                    continue
                in_double = not in_double
        
        return in_single or in_double
    
    def _calculate_structure_metrics(self, metrics: ComplexityMetrics, tree: ast.AST):
        """计算结构指标"""
        functions = 0
        classes = 0
        loops = 0
        conditionals = 0
        exceptions = 0
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions += 1
            elif isinstance(node, ast.ClassDef):
                classes += 1
            elif isinstance(node, (ast.For, ast.While, ast.AsyncFor)):
                loops += 1
            elif isinstance(node, ast.If):
                conditionals += 1
            elif isinstance(node, (ast.Try, ast.ExceptHandler)):
                exceptions += 1
        
        metrics.total_functions = functions
        metrics.total_classes = classes
        metrics.total_loops = loops
        metrics.total_conditionals = conditionals
        metrics.total_exceptions = exceptions
    
    def _calculate_complexity_metrics(self, metrics: ComplexityMetrics, tree: ast.AST):
        """计算复杂度指标"""
        # 计算圈复杂度
        metrics.cyclomatic_complexity = self._calculate_cyclomatic_complexity(tree)
        
        # 计算认知复杂度
        metrics.cognitive_complexity = self._calculate_cognitive_complexity(tree)
        
        # 计算嵌套深度
        nesting_info = self._calculate_nesting_depth(tree)
        metrics.max_nesting_depth = nesting_info["max_depth"]
        metrics.average_nesting_depth = nesting_info["avg_depth"]
    
    def _calculate_cyclomatic_complexity(self, tree: ast.AST) -> int:
        """计算圈复杂度
        
        圈复杂度 = 决策点数量 + 1
        决策点包括: if, for, while, try-except, and, or
        """
        complexity = 1  # 基础复杂度
        
        for node in ast.walk(tree):
            # 条件语句
            if isinstance(node, ast.If):
                complexity += 1
            
            # 循环
            elif isinstance(node, (ast.For, ast.While, ast.AsyncFor)):
                complexity += 1
            
            # 异常处理
            elif isinstance(node, ast.ExceptHandler):
                complexity += 1
            
            # 布尔运算中的决策点
            elif isinstance(node, ast.BoolOp):
                # 每个额外的操作符增加1
                complexity += len(node.values) - 1
            
            # 匹配语句 (Python 3.10+)
            elif hasattr(ast, 'Match') and isinstance(node, ast.Match):
                # 每个case分支
                for case in getattr(node, 'cases', []):
                    complexity += 1
        
        return complexity
    
    def _calculate_cognitive_complexity(self, tree: ast.AST) -> float:
        """计算认知复杂度（简化版）
        
        认知复杂度考虑：
        1. 嵌套深度
        2. 逻辑运算符数量
        3. 代码结构的可理解性
        """
        complexity = 0.0
        
        def analyze_node(node: ast.AST, depth: int = 0):
            nonlocal complexity
            
            # 基础复杂度
            base_complexity = 0
            
            # 条件语句
            if isinstance(node, ast.If):
                base_complexity = 1 + depth * 0.5
            
            # 循环
            elif isinstance(node, (ast.For, ast.While)):
                base_complexity = 1 + depth * 0.5
            
            # 异常处理
            elif isinstance(node, (ast.Try, ast.ExceptHandler)):
                base_complexity = 0.5 + depth * 0.3
            
            # 布尔运算
            elif isinstance(node, ast.BoolOp):
                base_complexity = (len(node.values) - 1) * 0.5
            
            complexity += base_complexity
            
            # 递归处理子节点
            # 某些节点会增加嵌套深度
            new_depth = depth
            if isinstance(node, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
                new_depth = depth + 1
            
            for child in ast.iter_child_nodes(node):
                analyze_node(child, new_depth)
        
        analyze_node(tree)
        
        return complexity
    
    def _calculate_nesting_depth(self, tree: ast.AST) -> Dict[str, Any]:
        """计算嵌套深度"""
        max_depth = 0
        total_depth = 0
        depth_count = 0
        
        nesting_nodes = (
            ast.If, ast.For, ast.While, ast.Try,
            ast.With, ast.AsyncWith, ast.AsyncFor
        )
        
        def traverse(node: ast.AST, current_depth: int = 0):
            nonlocal max_depth, total_depth, depth_count
            
            is_nesting_node = isinstance(node, nesting_nodes)
            
            if is_nesting_node:
                current_depth += 1
                max_depth = max(max_depth, current_depth)
                total_depth += current_depth
                depth_count += 1
            
            for child in ast.iter_child_nodes(node):
                if is_nesting_node:
                    traverse(child, current_depth)
                else:
                    traverse(child, current_depth)
        
        traverse(tree)
        
        avg_depth = total_depth / depth_count if depth_count > 0 else 0
        
        return {
            "max_depth": max_depth,
            "avg_depth": avg_depth,
            "total_nesting_nodes": depth_count
        }
    
    def _calculate_function_metrics(self, metrics: ComplexityMetrics, tree: ast.AST, code: str):
        """计算函数级别指标"""
        lines = code.split('\n')
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 计算函数行数
                start_line = node.lineno - 1  # 转换为0索引
                end_line = node.end_lineno - 1 if hasattr(node, 'end_lineno') else start_line
                
                func_lines = end_line - start_line + 1
                
                # 计算函数的圈复杂度
                func_complexity = self._calculate_cyclomatic_complexity(node)
                
                # 计算函数的嵌套深度
                nesting = self._calculate_nesting_depth(node)
                
                function_info = {
                    "name": node.name,
                    "line_number": node.lineno,
                    "total_lines": func_lines,
                    "arguments": len(node.args.args),
                    "cyclomatic_complexity": func_complexity,
                    "max_nesting_depth": nesting["max_depth"],
                    "has_docstring": ast.get_docstring(node) is not None,
                    "rating": self._get_function_rating(func_complexity, func_lines)
                }
                
                metrics.function_metrics.append(function_info)
    
    def _get_function_rating(self, complexity: int, lines: int) -> str:
        """获取函数复杂度评级"""
        # 综合考虑复杂度和行数
        score = complexity * 2 + lines / 10
        
        if score <= 15:
            return "A"
        elif score <= 30:
            return "B"
        elif score <= 50:
            return "C"
        elif score <= 80:
            return "D"
        else:
            return "F"
    
    def _calculate_rating(self, metrics: ComplexityMetrics):
        """计算整体评级"""
        # 计算可维护性指数（简化版）
        # 公式基于: 代码行数、圈复杂度、注释率
        
        # 归一化各项指标
        line_factor = min(metrics.code_lines / 100, 1.0)
        complexity_factor = min(metrics.cyclomatic_complexity / 50, 1.0)
        nesting_factor = min(metrics.max_nesting_depth / 8, 1.0)
        
        # 注释率因子（注释率越高越好）
        if metrics.code_lines > 0:
            comment_ratio = metrics.comment_lines / (metrics.code_lines + metrics.comment_lines)
        else:
            comment_ratio = 0
        
        comment_factor = 1.0 - comment_ratio  # 注释越少，因子越高（越差）
        
        # 计算总分（越低越好）
        total_score = (
            line_factor * 25 +
            complexity_factor * 35 +
            nesting_factor * 25 +
            comment_factor * 15
        )
        
        # 转换为可维护性指数（越高越好，0-100）
        maintainability_index = max(0, 100 - total_score)
        metrics.maintainability_index = maintainability_index
        
        # 确定评级
        if maintainability_index >= 80:
            metrics.complexity_rating = "A"
        elif maintainability_index >= 65:
            metrics.complexity_rating = "B"
        elif maintainability_index >= 50:
            metrics.complexity_rating = "C"
        elif maintainability_index >= 35:
            metrics.complexity_rating = "D"
        else:
            metrics.complexity_rating = "F"
    
    def get_refactoring_suggestions(self, metrics: ComplexityMetrics) -> List[Dict[str, Any]]:
        """获取重构建议
        
        Args:
            metrics: 复杂度指标
        
        Returns:
            重构建议列表
        """
        suggestions = []
        
        # 检查整体复杂度
        if metrics.cyclomatic_complexity > self.thresholds["cyclomatic"]["high"]:
            suggestions.append({
                "priority": "high",
                "category": "complexity",
                "title": "整体圈复杂度过高",
                "problem": f"圈复杂度为 {metrics.cyclomatic_complexity}，超过建议阈值",
                "solution": "考虑将大型函数拆分为多个小型函数，提取重复代码",
                "impact": "高 - 显著提升代码可维护性"
            })
        
        # 检查嵌套深度
        if metrics.max_nesting_depth > self.thresholds["nesting"]["medium"]:
            suggestions.append({
                "priority": "high",
                "category": "nesting",
                "title": "嵌套深度过深",
                "problem": f"最大嵌套深度为 {metrics.max_nesting_depth}，代码难以理解",
                "solution": "使用卫语句早期返回，提取方法减少嵌套",
                "impact": "高 - 大幅提升代码可读性"
            })
        
        # 检查函数指标
        for func_metric in metrics.function_metrics:
            func_suggestions = self._get_function_suggestions(func_metric)
            suggestions.extend(func_suggestions)
        
        # 检查可维护性指数
        if metrics.maintainability_index < 50:
            suggestions.append({
                "priority": "critical",
                "category": "maintainability",
                "title": "可维护性指数过低",
                "problem": f"可维护性指数为 {metrics.maintainability_index:.1f}，需要关注",
                "solution": "建议进行全面重构，遵循SOLID原则",
                "impact": "高 - 代码难以维护"
            })
        
        # 按优先级排序
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        suggestions.sort(key=lambda s: priority_order.get(s["priority"], 4))
        
        return suggestions
    
    def _get_function_suggestions(self, func_metric: Dict) -> List[Dict]:
        """获取单个函数的重构建议"""
        suggestions = []
        func_name = func_metric["name"]
        
        # 检查函数长度
        if func_metric["total_lines"] > self.thresholds["function_lines"]["medium"]:
            suggestions.append({
                "priority": "medium",
                "category": "function_size",
                "title": f"函数 '{func_name}' 过长",
                "problem": f"函数有 {func_metric['total_lines']} 行，超过建议长度",
                "solution": "按单一职责原则拆分为多个函数",
                "impact": "中 - 提升代码可维护性"
            })
        
        # 检查函数复杂度
        if func_metric["cyclomatic_complexity"] > self.thresholds["cyclomatic"]["medium"]:
            suggestions.append({
                "priority": "high",
                "category": "function_complexity",
                "title": f"函数 '{func_name}' 复杂度过高",
                "problem": f"圈复杂度为 {func_metric['cyclomatic_complexity']}",
                "solution": "提取条件逻辑，使用多态替代条件判断",
                "impact": "高 - 降低测试难度和出错风险"
            })
        
        # 检查函数评级
        if func_metric["rating"] in ["D", "F"]:
            suggestions.append({
                "priority": "high",
                "category": "function_rating",
                "title": f"函数 '{func_name}' 评级较差",
                "problem": f"函数评级为 {func_metric['rating']}",
                "solution": "建议优先重构此函数",
                "impact": "高 - 需要重点关注"
            })
        
        # 检查是否有文档字符串
        if not func_metric["has_docstring"] and func_metric["total_lines"] > 20:
            suggestions.append({
                "priority": "low",
                "category": "documentation",
                "title": f"函数 '{func_name}' 缺少文档字符串",
                "problem": "较长的函数应该有文档说明",
                "solution": "添加docstring描述函数用途、参数和返回值",
                "impact": "低 - 提升代码可理解性"
            })
        
        return suggestions
    
    def predict_refactoring_benefit(self, metrics: ComplexityMetrics) -> Dict[str, Any]:
        """预测重构收益
        
        Args:
            metrics: 复杂度指标
        
        Returns:
            收益预测
        """
        # 计算当前状态
        current_state = {
            "maintainability_index": metrics.maintainability_index,
            "cyclomatic_complexity": metrics.cyclomatic_complexity,
            "max_nesting_depth": metrics.max_nesting_depth,
            "rating": metrics.complexity_rating
        }
        
        # 计算潜在改进
        potential_improvements = {
            "maintainability_index_improvement": 0,
            "complexity_reduction": 0,
            "nesting_reduction": 0,
            "estimated_effort": "low"
        }
        
        # 估计重构后的改进
        if metrics.maintainability_index < 70:
            potential_improvements["maintainability_index_improvement"] = min(
                30, 70 - metrics.maintainability_index
            )
        
        if metrics.cyclomatic_complexity > 20:
            potential_improvements["complexity_reduction"] = metrics.cyclomatic_complexity * 0.4
        
        if metrics.max_nesting_depth > 3:
            potential_improvements["nesting_reduction"] = metrics.max_nesting_depth - 3
        
        # 估计工作量
        if metrics.maintainability_index < 40:
            potential_improvements["estimated_effort"] = "high"
        elif metrics.maintainability_index < 60:
            potential_improvements["estimated_effort"] = "medium"
        
        # 计算投资回报率（简化版）
        benefit_score = (
            potential_improvements["maintainability_index_improvement"] * 2 +
            potential_improvements["complexity_reduction"] * 1 +
            potential_improvements["nesting_reduction"] * 3
        )
        
        effort_multiplier = {
            "low": 1,
            "medium": 2,
            "high": 3
        }
        
        effort_score = effort_multiplier.get(potential_improvements["estimated_effort"], 2)
        roi_score = benefit_score / effort_score if effort_score > 0 else 0
        
        if roi_score >= 10:
            roi_rating = "excellent"
        elif roi_score >= 5:
            roi_rating = "good"
        elif roi_score >= 2:
            roi_rating = "fair"
        else:
            roi_rating = "low"
        
        return {
            "current_state": current_state,
            "potential_improvements": potential_improvements,
            "roi_analysis": {
                "score": round(roi_score, 2),
                "rating": roi_rating,
                "recommendation": self._get_roi_recommendation(roi_rating)
            }
        }
    
    def _get_roi_recommendation(self, roi_rating: str) -> str:
        """获取ROI推荐"""
        recommendations = {
            "excellent": "强烈建议立即进行重构，收益显著",
            "good": "建议进行重构，收益大于成本",
            "fair": "可以考虑重构，但建议优先处理高价值目标",
            "low": "重构收益可能有限，建议等待合适的重构时机"
        }
        
        return recommendations.get(roi_rating, "请根据具体情况评估")
