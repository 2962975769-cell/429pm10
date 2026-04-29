"""
代码优化器主模块
================

整合所有功能，提供统一的优化接口。
"""

from typing import List, Dict, Any, Optional, Union
from pathlib import Path

from code_optimizer.config import Config, get_config
from code_optimizer.code_analyzer import CodeAnalyzer
from code_optimizer.analyzer.static_analyzer import StaticAnalyzer
from code_optimizer.detectors import (
    PerformanceDetector,
    ResourceLeakDetector,
    ErrorDetector,
    CodeQualityDetector
)
from code_optimizer.optimizer import CodeOptimizer as Optimizer
from code_optimizer.utils import AnalysisResult, CodeIssue


class CodeOptimizer:
    """代码优化器主类
    
    整合静态分析、问题检测、建议生成等所有功能。
    """
    
    def __init__(self, config: Union[Config, str] = None):
        """初始化代码优化器
        
        Args:
            config: 配置实例或分析级别字符串
        """
        # 处理配置
        if isinstance(config, str):
            self.config = get_config(config)
        else:
            self.config = config or get_config()
        
        # 创建分析器并注册检测器
        self.analyzer = CodeAnalyzer(self.config)
        self._register_detectors()
        
        # 创建优化器
        self.optimizer = Optimizer(self.config)
    
    def _register_detectors(self):
        """注册所有检测器"""
        # 性能检测器
        if self.config.detection_rules.enable_performance_detection:
            self.analyzer.register_detector(PerformanceDetector(self.config))
        
        # 资源泄漏检测器
        if self.config.detection_rules.enable_resource_leak_detection:
            self.analyzer.register_detector(ResourceLeakDetector(self.config))
        
        # 错误检测器
        if self.config.detection_rules.enable_error_detection:
            self.analyzer.register_detector(ErrorDetector(self.config))
        
        # 代码质量检测器
        if self.config.detection_rules.enable_code_quality:
            self.analyzer.register_detector(CodeQualityDetector(self.config))
    
    def analyze_file(self, file_path: str) -> Optional[AnalysisResult]:
        """分析单个文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            分析结果
        """
        return self.analyzer.analyze_file(file_path)
    
    def analyze_code(self, code: str, file_path: str = "<string>") -> Optional[AnalysisResult]:
        """分析代码字符串
        
        Args:
            code: Python源代码
            file_path: 虚拟文件路径
        
        Returns:
            分析结果
        """
        return self.analyzer.analyze_code(code, file_path)
    
    def analyze_directory(self, directory: str, recursive: bool = True) -> Dict[str, Optional[AnalysisResult]]:
        """分析目录
        
        Args:
            directory: 目录路径
            recursive: 是否递归分析
        
        Returns:
            文件路径到分析结果的映射
        """
        return self.analyzer.analyze_directory(directory, recursive)
    
    def optimize_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """分析并优化单个文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            优化方案
        """
        result = self.analyze_file(file_path)
        if result is None:
            return None
        
        return self.optimizer.optimize(result)
    
    def optimize_code(self, code: str, file_path: str = "<string>") -> Optional[Dict[str, Any]]:
        """分析并优化代码字符串
        
        Args:
            code: Python源代码
            file_path: 虚拟文件路径
        
        Returns:
            优化方案
        """
        result = self.analyze_code(code, file_path)
        if result is None:
            return None
        
        return self.optimizer.optimize(result)
    
    def get_quick_report(self, file_path: str) -> Dict[str, Any]:
        """获取快速分析报告
        
        Args:
            file_path: 文件路径
        
        Returns:
            简化的报告
        """
        result = self.analyze_file(file_path)
        if result is None:
            return {"success": False, "error": "无法分析文件"}
        
        return {
            "success": True,
            "file_path": result.file_path,
            "total_issues": result.total_issues,
            "by_category": {
                cat: len(issues)
                for cat, issues in result.issues_by_category.items()
            },
            "key_suggestions": self.optimizer.quick_optimize(result)
        }
    
    def get_beginner_guide(self, file_path: str) -> Dict[str, Any]:
        """获取初学者友好的优化指南
        
        Args:
            file_path: 文件路径
        
        Returns:
            初学者指南
        """
        result = self.analyze_file(file_path)
        if result is None:
            return {"success": False, "error": "无法分析文件"}
        
        guide = self.optimizer.get_beginner_guide(result)
        
        return {
            "success": True,
            "file_path": result.file_path,
            "total_suggestions": len(guide),
            "guide": guide
        }
    
    def get_advanced_insights(self, file_path: str) -> Dict[str, Any]:
        """获取专业开发者的高级见解
        
        Args:
            file_path: 文件路径
        
        Returns:
            高级见解
        """
        result = self.analyze_file(file_path)
        if result is None:
            return {"success": False, "error": "无法分析文件"}
        
        insights = self.optimizer.get_advanced_insights(result)
        
        return {
            "success": True,
            "file_path": result.file_path,
            "total_insights": len(insights),
            "insights": insights
        }
    
    def get_full_report(self, file_path: str, output_format: str = "dict") -> Union[Dict[str, Any], str]:
        """获取完整分析报告
        
        Args:
            file_path: 文件路径
            output_format: 输出格式 ('dict' 或 'json')
        
        Returns:
            完整报告
        """
        result = self.analyze_file(file_path)
        if result is None:
            error_report = {"success": False, "error": "无法分析文件"}
            if output_format == "json":
                import json
                return json.dumps(error_report, indent=2, ensure_ascii=False)
            return error_report
        
        optimization = self.optimizer.optimize(result)
        
        report = {
            "success": True,
            "file_path": result.file_path,
            "analysis_summary": {
                "total_issues": result.total_issues,
                "issues_by_category": {
                    cat: len(issues)
                    for cat, issues in result.issues_by_category.items()
                },
                "statistics": result.statistics
            },
            "optimization_summary": optimization.get("summary", {}),
            "suggestions": optimization.get("suggestions", [])
        }
        
        if output_format == "json":
            import json
            return json.dumps(report, indent=2, ensure_ascii=False)
        
        return report


# 便捷函数
def optimize_file(file_path: str, level: str = "standard") -> Optional[Dict[str, Any]]:
    """便捷函数：优化单个文件
    
    Args:
        file_path: 文件路径
        level: 分析级别
    
    Returns:
        优化方案
    """
    optimizer = CodeOptimizer(level)
    return optimizer.optimize_file(file_path)


def optimize_code(code: str, level: str = "standard") -> Optional[Dict[str, Any]]:
    """便捷函数：优化代码字符串
    
    Args:
        code: Python源代码
        level: 分析级别
    
    Returns:
        优化方案
    """
    optimizer = CodeOptimizer(level)
    return optimizer.optimize_code(code)


def quick_analyze(code: str) -> Dict[str, Any]:
    """便捷函数：快速分析代码
    
    Args:
        code: Python源代码
    
    Returns:
        快速分析结果
    """
    optimizer = CodeOptimizer("standard")
    result = optimizer.analyze_code(code)
    
    if result is None:
        return {"success": False, "error": "代码解析失败"}
    
    return {
        "success": True,
        "total_issues": result.total_issues,
        "by_category": {
            cat: len(issues)
            for cat, issues in result.issues_by_category.items()
        },
        "key_issues": [
            {
                "line": issue.line_number,
                "severity": issue.severity,
                "category": issue.category,
                "message": issue.message
            }
            for issues in result.issues_by_category.values()
            for issue in issues[:5]
        ]
    }
