"""
工具函数模块
============

提供通用的辅助功能，包括文件处理、代码解析、格式化输出等。
"""

import ast
import os
import re
from typing import List, Dict, Any, Optional, Tuple, Union
from pathlib import Path
from dataclasses import dataclass, asdict
import json


@dataclass
class CodeIssue:
    """代码问题数据类"""
    issue_id: str
    category: str  # performance, resource_leak, error, code_quality
    severity: str   # low, medium, high, critical
    line_number: int
    column: int
    message: str
    explanation: str
    suggestion: str
    code_snippet: str
    optimized_code: Optional[str] = None
    confidence: float = 1.0
    file_path: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)


@dataclass
class AnalysisResult:
    """分析结果数据类"""
    file_path: str
    total_issues: int = 0
    issues_by_category: Dict[str, List[CodeIssue]] = None
    statistics: Dict[str, Any] = None
    suggestions: List[str] = None
    
    def __post_init__(self):
        if self.issues_by_category is None:
            self.issues_by_category = {
                "performance": [],
                "resource_leak": [],
                "error": [],
                "code_quality": []
            }
        if self.statistics is None:
            self.statistics = {}
        if self.suggestions is None:
            self.suggestions = []
    
    def add_issue(self, issue: CodeIssue):
        """添加问题"""
        category = issue.category
        if category not in self.issues_by_category:
            self.issues_by_category[category] = []
        self.issues_by_category[category].append(issue)
        self.total_issues += 1
    
    def get_issues_by_severity(self, severity: str) -> List[CodeIssue]:
        """按严重程度获取问题"""
        issues = []
        for category_issues in self.issues_by_category.values():
            issues.extend([i for i in category_issues if i.severity == severity])
        return issues
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = {
            "file_path": self.file_path,
            "total_issues": self.total_issues,
            "issues_by_category": {
                cat: [i.to_dict() for i in issues]
                for cat, issues in self.issues_by_category.items()
            },
            "statistics": self.statistics,
            "suggestions": self.suggestions
        }
        return result
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)


class CodeParser:
    """代码解析器"""
    
    @staticmethod
    def parse_code(code: str) -> Optional[ast.AST]:
        """解析代码为AST
        
        Args:
            code: Python源代码字符串
        
        Returns:
            AST节点，如果解析失败返回None
        """
        try:
            return ast.parse(code)
        except SyntaxError:
            return None
    
    @staticmethod
    def parse_file(file_path: str) -> Optional[ast.AST]:
        """解析文件为AST
        
        Args:
            file_path: 文件路径
        
        Returns:
            AST节点，如果解析失败返回None
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                code = f.read()
            return ast.parse(code)
        except (SyntaxError, IOError, UnicodeDecodeError):
            return None
    
    @staticmethod
    def get_function_definitions(tree: ast.AST) -> List[ast.FunctionDef]:
        """获取所有函数定义
        
        Args:
            tree: AST根节点
        
        Returns:
            函数定义节点列表
        """
        functions = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions.append(node)
        return functions
    
    @staticmethod
    def get_class_definitions(tree: ast.AST) -> List[ast.ClassDef]:
        """获取所有类定义
        
        Args:
            tree: AST根节点
        
        Returns:
            类定义节点列表
        """
        classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append(node)
        return classes
    
    @staticmethod
    def get_imports(tree: ast.AST) -> List[Union[ast.Import, ast.ImportFrom]]:
        """获取所有导入语句
        
        Args:
            tree: AST根节点
        
        Returns:
            导入节点列表
        """
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.append(node)
        return imports
    
    @staticmethod
    def get_calls(tree: ast.AST) -> List[ast.Call]:
        """获取所有函数调用
        
        Args:
            tree: AST根节点
        
        Returns:
            调用节点列表
        """
        calls = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                calls.append(node)
        return calls
    
    @staticmethod
    def get_loops(tree: ast.AST) -> List[Union[ast.For, ast.While]]:
        """获取所有循环
        
        Args:
            tree: AST根节点
        
        Returns:
            循环节点列表
        """
        loops = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                loops.append(node)
        return loops
    
    @staticmethod
    def get_variables(tree: ast.AST) -> Dict[str, List[ast.AST]]:
        """获取变量定义
        
        Args:
            tree: AST根节点
        
        Returns:
            变量名到定义节点的映射
        """
        variables = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        var_name = target.id
                        if var_name not in variables:
                            variables[var_name] = []
                        variables[var_name].append(node)
        return variables


class FileHandler:
    """文件处理器"""
    
    @staticmethod
    def is_python_file(file_path: str) -> bool:
        """检查是否是Python文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            是否是Python文件
        """
        return file_path.endswith('.py')
    
    @staticmethod
    def get_python_files(directory: str, recursive: bool = True, ignore_patterns: List[str] = None) -> List[str]:
        """获取目录下的所有Python文件
        
        Args:
            directory: 目录路径
            recursive: 是否递归查找
            ignore_patterns: 忽略的模式列表
        
        Returns:
            Python文件路径列表
        """
        if ignore_patterns is None:
            ignore_patterns = []
        
        python_files = []
        directory_path = Path(directory)
        
        if recursive:
            glob_pattern = '**/*.py'
        else:
            glob_pattern = '*.py'
        
        for file_path in directory_path.glob(glob_pattern):
            file_str = str(file_path)
            
            # 检查是否匹配忽略模式
            should_ignore = False
            for pattern in ignore_patterns:
                if re.search(pattern, file_str):
                    should_ignore = True
                    break
            
            if not should_ignore:
                python_files.append(file_str)
        
        return python_files
    
    @staticmethod
    def read_file(file_path: str) -> Optional[str]:
        """读取文件内容
        
        Args:
            file_path: 文件路径
        
        Returns:
            文件内容，如果读取失败返回None
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except (IOError, UnicodeDecodeError):
            return None
    
    @staticmethod
    def get_file_info(file_path: str) -> Dict[str, Any]:
        """获取文件信息
        
        Args:
            file_path: 文件路径
        
        Returns:
            文件信息字典
        """
        path = Path(file_path)
        if not path.exists():
            return {}
        
        stat = path.stat()
        return {
            "name": path.name,
            "size": stat.st_size,
            "modified": stat.st_mtime,
            "extension": path.suffix,
            "is_python": path.suffix == '.py'
        }


class TextFormatter:
    """文本格式化器"""
    
    @staticmethod
    def format_code_snippet(code: str, line_number: int = 1, context: int = 2) -> str:
        """格式化代码片段，显示上下文
        
        Args:
            code: 完整代码
            line_number: 目标行号
            context: 上下文行数
        
        Returns:
            格式化的代码片段
        """
        lines = code.split('\n')
        start = max(0, line_number - context - 1)
        end = min(len(lines), line_number + context)
        
        snippet_lines = []
        for i in range(start, end):
            line_num = i + 1
            marker = ">>>" if line_num == line_number else "   "
            snippet_lines.append(f"{marker} {line_num:4d}: {lines[i]}")
        
        return '\n'.join(snippet_lines)
    
    @staticmethod
    def highlight_issue(message: str, severity: str) -> str:
        """根据严重程度高亮问题消息
        
        Args:
            message: 问题消息
            severity: 严重程度
        
        Returns:
            带颜色标记的消息
        """
        severity_colors = {
            "low": "\033[94m",      # 蓝色
            "medium": "\033[93m",   # 黄色
            "high": "\033[91m",     # 红色
            "critical": "\033[41m", # 红底
        }
        reset = "\033[0m"
        
        color = severity_colors.get(severity, "")
        return f"{color}{message}{reset}"
    
    @staticmethod
    def generate_severity_bar(severity: str, width: int = 20) -> str:
        """生成严重程度进度条
        
        Args:
            severity: 严重程度
            width: 进度条宽度
        
        Returns:
            进度条字符串
        """
        severity_levels = {
            "low": 0.25,
            "medium": 0.5,
            "high": 0.75,
            "critical": 1.0
        }
        
        level = severity_levels.get(severity, 0.5)
        filled = int(width * level)
        empty = width - filled
        
        bar = "█" * filled + "░" * empty
        return f"[{bar}] {severity.upper()}"


class StatisticsCalculator:
    """统计计算器"""
    
    @staticmethod
    def calculate_loc(code: str) -> Dict[str, int]:
        """计算代码行数统计
        
        Args:
            code: 源代码
        
        Returns:
            行数统计字典
        """
        lines = code.split('\n')
        total_lines = len(lines)
        
        blank_lines = 0
        comment_lines = 0
        code_lines = 0
        docstring_lines = 0
        
        in_docstring = False
        docstring_delimiter = None
        
        for line in lines:
            stripped = line.strip()
            
            # 空行
            if not stripped:
                blank_lines += 1
                continue
            
            # 文档字符串检测
            if in_docstring:
                docstring_lines += 1
                if docstring_delimiter and stripped.endswith(docstring_delimiter):
                    in_docstring = False
                continue
            
            # 开始文档字符串
            if stripped.startswith('"""') or stripped.startswith("'''"):
                docstring_lines += 1
                delimiter = stripped[:3]
                if not stripped.endswith(delimiter) or len(stripped) == 3:
                    in_docstring = True
                    docstring_delimiter = delimiter
                continue
            
            # 注释行
            if stripped.startswith('#'):
                comment_lines += 1
                continue
            
            # 代码行
            code_lines += 1
            # 检查行内注释
            if '#' in stripped:
                comment_lines += 1
        
        return {
            "total_lines": total_lines,
            "code_lines": code_lines,
            "comment_lines": comment_lines,
            "blank_lines": blank_lines,
            "docstring_lines": docstring_lines
        }
    
    @staticmethod
    def calculate_complexity(tree: ast.AST) -> Dict[str, int]:
        """计算代码复杂度
        
        Args:
            tree: AST根节点
        
        Returns:
            复杂度统计字典
        """
        complexity = {
            "total_functions": 0,
            "total_classes": 0,
            "total_loops": 0,
            "total_conditionals": 0,
            "total_exceptions": 0,
            "max_nesting_depth": 0
        }
        
        def calculate_nesting(node: ast.AST, current_depth: int = 0) -> int:
            """计算嵌套深度"""
            max_depth = current_depth
            
            if isinstance(node, (ast.For, ast.While, ast.If, ast.Try, ast.With)):
                current_depth += 1
                max_depth = current_depth
            
            for child in ast.iter_child_nodes(node):
                child_depth = calculate_nesting(child, current_depth)
                max_depth = max(max_depth, child_depth)
            
            return max_depth
        
        # 统计各种节点
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                complexity["total_functions"] += 1
            elif isinstance(node, ast.ClassDef):
                complexity["total_classes"] += 1
            elif isinstance(node, (ast.For, ast.While)):
                complexity["total_loops"] += 1
            elif isinstance(node, ast.If):
                complexity["total_conditionals"] += 1
            elif isinstance(node, (ast.Try, ast.ExceptHandler)):
                complexity["total_exceptions"] += 1
        
        # 计算最大嵌套深度
        complexity["max_nesting_depth"] = calculate_nesting(tree)
        
        return complexity
    
    @staticmethod
    def calculate_issue_statistics(issues: List[CodeIssue]) -> Dict[str, Any]:
        """计算问题统计
        
        Args:
            issues: 问题列表
        
        Returns:
            统计字典
        """
        stats = {
            "total": len(issues),
            "by_category": {},
            "by_severity": {}
        }
        
        for issue in issues:
            # 按类别统计
            category = issue.category
            if category not in stats["by_category"]:
                stats["by_category"][category] = 0
            stats["by_category"][category] += 1
            
            # 按严重程度统计
            severity = issue.severity
            if severity not in stats["by_severity"]:
                stats["by_severity"][severity] = 0
            stats["by_severity"][severity] += 1
        
        # 计算严重程度分数
        severity_weights = {
            "low": 1,
            "medium": 3,
            "high": 5,
            "critical": 10
        }
        
        total_weight = 0
        for issue in issues:
            total_weight += severity_weights.get(issue.severity, 1)
        
        stats["severity_score"] = total_weight
        
        return stats
