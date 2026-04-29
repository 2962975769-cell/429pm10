"""
静态代码分析器
==============

核心分析模块，负责解析Python代码为AST，执行各类静态分析检测。
"""

import ast
import re
from typing import List, Dict, Any, Optional, Tuple, Union
from pathlib import Path
from dataclasses import dataclass

from code_optimizer.config import Config, get_config, SeverityLevel
from code_optimizer.utils import (
    CodeIssue,
    AnalysisResult,
    CodeParser,
    FileHandler,
    StatisticsCalculator
)


class BaseDetector:
    """检测器基类"""
    
    def __init__(self, config: Config = None):
        self.config = config or get_config()
        self.issues: List[CodeIssue] = []
    
    def detect(self, tree: ast.AST, code: str, file_path: str = "") -> List[CodeIssue]:
        """执行检测
        
        Args:
            tree: AST根节点
            code: 源代码字符串
            file_path: 文件路径
        
        Returns:
            检测到的问题列表
        """
        self.issues = []
        self._detect_impl(tree, code, file_path)
        return self.issues
    
    def _detect_impl(self, tree: ast.AST, code: str, file_path: str):
        """具体检测实现，由子类重写"""
        raise NotImplementedError("子类必须实现_detect_impl方法")
    
    def add_issue(
        self,
        issue_id: str,
        category: str,
        severity: str,
        line_number: int,
        column: int,
        message: str,
        explanation: str,
        suggestion: str,
        code_snippet: str,
        optimized_code: Optional[str] = None,
        confidence: float = 1.0,
        file_path: str = ""
    ):
        """添加问题
        
        Args:
            issue_id: 问题ID
            category: 类别 (performance, resource_leak, error, code_quality)
            severity: 严重程度 (low, medium, high, critical)
            line_number: 行号
            column: 列号
            message: 简短消息
            explanation: 详细解释（适合初学者）
            suggestion: 优化建议
            code_snippet: 问题代码片段
            optimized_code: 优化后的代码
            confidence: 置信度 (0.0-1.0)
            file_path: 文件路径
        """
        issue = CodeIssue(
            issue_id=issue_id,
            category=category,
            severity=severity,
            line_number=line_number,
            column=column,
            message=message,
            explanation=explanation,
            suggestion=suggestion,
            code_snippet=code_snippet,
            optimized_code=optimized_code,
            confidence=confidence,
            file_path=file_path
        )
        self.issues.append(issue)


class CodeStructureAnalyzer:
    """代码结构分析器"""
    
    def __init__(self, config: Config = None):
        self.config = config or get_config()
    
    def analyze(self, tree: ast.AST, code: str, file_path: str = "") -> Dict[str, Any]:
        """分析代码结构
        
        Args:
            tree: AST根节点
            code: 源代码
            file_path: 文件路径
        
        Returns:
            结构分析结果
        """
        analysis = {
            "functions": [],
            "classes": [],
            "imports": [],
            "variables": [],
            "statistics": {}
        }
        
        # 分析函数
        functions = CodeParser.get_function_definitions(tree)
        for func in functions:
            func_info = self._analyze_function(func, code)
            analysis["functions"].append(func_info)
        
        # 分析类
        classes = CodeParser.get_class_definitions(tree)
        for cls in classes:
            cls_info = self._analyze_class(cls, code)
            analysis["classes"].append(cls_info)
        
        # 分析导入
        imports = CodeParser.get_imports(tree)
        for imp in imports:
            imp_info = self._analyze_import(imp)
            analysis["imports"].append(imp_info)
        
        # 统计信息
        analysis["statistics"] = {
            "loc": StatisticsCalculator.calculate_loc(code),
            "complexity": StatisticsCalculator.calculate_complexity(tree)
        }
        
        return analysis
    
    def _analyze_function(self, func: ast.FunctionDef, code: str) -> Dict[str, Any]:
        """分析函数
        
        Args:
            func: 函数定义节点
            code: 源代码
        
        Returns:
            函数分析信息
        """
        return {
            "name": func.name,
            "line_number": func.lineno,
            "column": func.col_offset,
            "args_count": len(func.args.args),
            "has_return": any(isinstance(node, ast.Return) for node in ast.walk(func)),
            "has_raise": any(isinstance(node, ast.Raise) for node in ast.walk(func)),
            "decorators": [self._get_decorator_name(d) for d in func.decorator_list],
            "docstring": ast.get_docstring(func)
        }
    
    def _analyze_class(self, cls: ast.ClassDef, code: str) -> Dict[str, Any]:
        """分析类
        
        Args:
            cls: 类定义节点
            code: 源代码
        
        Returns:
            类分析信息
        """
        methods = []
        for node in cls.body:
            if isinstance(node, ast.FunctionDef):
                methods.append(node.name)
        
        return {
            "name": cls.name,
            "line_number": cls.lineno,
            "column": cls.col_offset,
            "bases": [self._get_base_name(base) for base in cls.bases],
            "methods": methods,
            "decorators": [self._get_decorator_name(d) for d in cls.decorator_list],
            "docstring": ast.get_docstring(cls)
        }
    
    def _analyze_import(self, imp: Union[ast.Import, ast.ImportFrom]) -> Dict[str, Any]:
        """分析导入语句
        
        Args:
            imp: 导入节点
        
        Returns:
            导入分析信息
        """
        if isinstance(imp, ast.Import):
            return {
                "type": "import",
                "modules": [alias.name for alias in imp.names],
                "line_number": imp.lineno
            }
        else:  # ImportFrom
            return {
                "type": "from_import",
                "module": imp.module,
                "names": [alias.name for alias in imp.names],
                "level": imp.level,
                "line_number": imp.lineno
            }
    
    def _get_decorator_name(self, decorator: ast.AST) -> str:
        """获取装饰器名称
        
        Args:
            decorator: 装饰器节点
        
        Returns:
            装饰器名称
        """
        if isinstance(decorator, ast.Name):
            return decorator.id
        elif isinstance(decorator, ast.Attribute):
            return f"{self._get_decorator_name(decorator.value)}.{decorator.attr}"
        elif isinstance(decorator, ast.Call):
            return self._get_decorator_name(decorator.func)
        return str(decorator)
    
    def _get_base_name(self, base: ast.AST) -> str:
        """获取基类名称
        
        Args:
            base: 基类节点
        
        Returns:
            基类名称
        """
        if isinstance(base, ast.Name):
            return base.id
        elif isinstance(base, ast.Attribute):
            return f"{self._get_base_name(base.value)}.{base.attr}"
        return str(base)


class StaticAnalyzer:
    """静态代码分析器主类"""
    
    def __init__(self, config: Config = None):
        """初始化静态分析器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
        self.structure_analyzer = CodeStructureAnalyzer(self.config)
        self._detectors: List[BaseDetector] = []
    
    def register_detector(self, detector: BaseDetector):
        """注册检测器
        
        Args:
            detector: 检测器实例
        """
        self._detectors.append(detector)
    
    def analyze_file(self, file_path: str) -> Optional[AnalysisResult]:
        """分析单个文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            分析结果，如果分析失败返回None
        """
        # 检查文件是否存在
        path = Path(file_path)
        if not path.exists():
            return None
        
        # 读取文件
        code = FileHandler.read_file(file_path)
        if code is None:
            return None
        
        # 解析AST
        tree = CodeParser.parse_code(code)
        if tree is None:
            return None
        
        return self._analyze(tree, code, file_path)
    
    def analyze_code(self, code: str, file_path: str = "<string>") -> Optional[AnalysisResult]:
        """分析代码字符串
        
        Args:
            code: Python源代码字符串
            file_path: 虚拟文件路径
        
        Returns:
            分析结果，如果分析失败返回None
        """
        # 解析AST
        tree = CodeParser.parse_code(code)
        if tree is None:
            return None
        
        return self._analyze(tree, code, file_path)
    
    def analyze_directory(self, directory: str, recursive: bool = True) -> Dict[str, Optional[AnalysisResult]]:
        """分析目录
        
        Args:
            directory: 目录路径
            recursive: 是否递归分析
        
        Returns:
            文件路径到分析结果的映射
        """
        results = {}
        
        # 获取所有Python文件
        python_files = FileHandler.get_python_files(
            directory,
            recursive,
            self.config.ignore_patterns
        )
        
        # 分析每个文件
        for file_path in python_files:
            result = self.analyze_file(file_path)
            results[file_path] = result
        
        return results
    
    def _analyze(self, tree: ast.AST, code: str, file_path: str) -> AnalysisResult:
        """执行核心分析
        
        Args:
            tree: AST根节点
            code: 源代码
            file_path: 文件路径
        
        Returns:
            分析结果
        """
        result = AnalysisResult(file_path=file_path)
        
        # 代码结构分析
        structure = self.structure_analyzer.analyze(tree, code, file_path)
        result.statistics = structure.get("statistics", {})
        
        # 执行所有检测器
        for detector in self._detectors:
            issues = detector.detect(tree, code, file_path)
            for issue in issues:
                result.add_issue(issue)
        
        # 生成统计信息
        all_issues = []
        for category_issues in result.issues_by_category.values():
            all_issues.extend(category_issues)
        
        if all_issues:
            issue_stats = StatisticsCalculator.calculate_issue_statistics(all_issues)
            result.statistics["issues"] = issue_stats
        
        return result
    
    def get_structure_analysis(self, file_path: str) -> Optional[Dict[str, Any]]:
        """获取代码结构分析（不执行检测）
        
        Args:
            file_path: 文件路径
        
        Returns:
            结构分析结果
        """
        code = FileHandler.read_file(file_path)
        if code is None:
            return None
        
        tree = CodeParser.parse_code(code)
        if tree is None:
            return None
        
        return self.structure_analyzer.analyze(tree, code, file_path)
