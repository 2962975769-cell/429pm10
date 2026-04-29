"""
代码分析器主入口
================

提供便捷的代码分析接口，整合所有检测功能。
"""

from typing import List, Dict, Any, Optional, Union
from pathlib import Path

from code_optimizer.config import Config, get_config
from code_optimizer.analyzer.static_analyzer import (
    StaticAnalyzer,
    BaseDetector,
    CodeStructureAnalyzer
)
from code_optimizer.utils import (
    CodeIssue,
    AnalysisResult,
    CodeParser,
    FileHandler,
    StatisticsCalculator
)


class CodeAnalyzer:
    """代码分析器主类
    
    整合所有分析功能，提供便捷的接口。
    """
    
    def __init__(self, config: Union[Config, str] = None):
        """初始化代码分析器
        
        Args:
            config: 配置实例或分析级别字符串
                   (basic, standard, advanced, aggressive)
        """
        # 处理配置
        if isinstance(config, str):
            self.config = get_config(config)
        else:
            self.config = config or get_config()
        
        # 创建静态分析器
        self.analyzer = StaticAnalyzer(self.config)
    
    def register_detector(self, detector: BaseDetector):
        """注册检测器
        
        Args:
            detector: 检测器实例
        """
        self.analyzer.register_detector(detector)
    
    def analyze_file(self, file_path: str) -> Optional[AnalysisResult]:
        """分析单个Python文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            分析结果，如果分析失败返回None
        
        Example:
            >>> analyzer = CodeAnalyzer()
            >>> result = analyzer.analyze_file("my_code.py")
            >>> print(f"发现 {result.total_issues} 个问题")
        """
        return self.analyzer.analyze_file(file_path)
    
    def analyze_code(self, code: str, file_path: str = "<string>") -> Optional[AnalysisResult]:
        """分析代码字符串
        
        Args:
            code: Python源代码字符串
            file_path: 虚拟文件路径（用于报告显示）
        
        Returns:
            分析结果，如果分析失败返回None
        
        Example:
            >>> analyzer = CodeAnalyzer()
            >>> code = '''
            ... def slow_function():
            ...     result = []
            ...     for i in range(1000):
            ...         result.append(i)
            ...     return result
            ... '''
            >>> result = analyzer.analyze_code(code)
        """
        return self.analyzer.analyze_code(code, file_path)
    
    def analyze_directory(self, directory: str, recursive: bool = True) -> Dict[str, Optional[AnalysisResult]]:
        """分析目录下的所有Python文件
        
        Args:
            directory: 目录路径
            recursive: 是否递归分析子目录
        
        Returns:
            文件路径到分析结果的映射
        
        Example:
            >>> analyzer = CodeAnalyzer()
            >>> results = analyzer.analyze_directory("my_project/")
            >>> for file_path, result in results.items():
            ...     if result:
            ...         print(f"{file_path}: {result.total_issues} 个问题")
        """
        return self.analyzer.analyze_directory(directory, recursive)
    
    def get_structure(self, file_path: str) -> Optional[Dict[str, Any]]:
        """获取代码结构信息（不执行检测）
        
        Args:
            file_path: 文件路径
        
        Returns:
            代码结构信息
        """
        return self.analyzer.get_structure_analysis(file_path)
    
    def quick_analyze(self, code: str) -> Dict[str, Any]:
        """快速分析（简化接口）
        
        Args:
            code: Python源代码字符串
        
        Returns:
            简化的分析结果
        """
        result = self.analyze_code(code)
        
        if result is None:
            return {
                "success": False,
                "error": "代码解析失败"
            }
        
        summary = {
            "success": True,
            "total_issues": result.total_issues,
            "by_category": {
                cat: len(issues)
                for cat, issues in result.issues_by_category.items()
            },
            "issues": []
        }
        
        # 收集前10个问题的摘要
        all_issues = []
        for category_issues in result.issues_by_category.values():
            all_issues.extend(category_issues)
        
        # 按严重程度排序
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_issues.sort(key=lambda x: severity_order.get(x.severity, 4))
        
        for issue in all_issues[:10]:
            summary["issues"].append({
                "line": issue.line_number,
                "severity": issue.severity,
                "category": issue.category,
                "message": issue.message
            })
        
        return summary


def analyze_file(file_path: str, level: str = "standard") -> Optional[AnalysisResult]:
    """便捷函数：分析单个文件
    
    Args:
        file_path: 文件路径
        level: 分析级别 (basic, standard, advanced, aggressive)
    
    Returns:
        分析结果
    """
    analyzer = CodeAnalyzer(level)
    return analyzer.analyze_file(file_path)


def analyze_code(code: str, level: str = "standard") -> Optional[AnalysisResult]:
    """便捷函数：分析代码字符串
    
    Args:
        code: Python源代码
        level: 分析级别
    
    Returns:
        分析结果
    """
    analyzer = CodeAnalyzer(level)
    return analyzer.analyze_code(code)


def get_quick_summary(code: str) -> Dict[str, Any]:
    """便捷函数：快速获取分析摘要
    
    Args:
        code: Python源代码
    
    Returns:
        分析摘要
    """
    analyzer = CodeAnalyzer("standard")
    return analyzer.quick_analyze(code)
