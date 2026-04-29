"""
主报告器类
==========

整合所有报告生成器，提供统一的报告接口。
"""

from typing import List, Dict, Any, Optional, Union
from pathlib import Path

from code_optimizer.config import Config, get_config
from code_optimizer.utils import AnalysisResult, CodeIssue
from code_optimizer.reporter.html_reporter import HTMLReporter
from code_optimizer.reporter.json_reporter import JSONReporter
from code_optimizer.reporter.console_reporter import ConsoleReporter


class Reporter:
    """主报告器类"""
    
    # 支持的输出格式
    SUPPORTED_FORMATS = ['html', 'json', 'console']
    
    def __init__(self, config: Config = None):
        """初始化报告器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
        
        # 初始化各个报告生成器
        self.html_reporter = HTMLReporter(self.config)
        self.json_reporter = JSONReporter(self.config)
        self.console_reporter = ConsoleReporter(self.config)
    
    def generate(self, result: AnalysisResult,
                 output_format: str = None,
                 output_path: str = None,
                 suggestions: List[Dict] = None,
                 complexity_metrics: Dict = None,
                 pattern_analysis: Dict = None,
                 detailed: bool = False) -> Union[str, None]:
        """生成报告
        
        Args:
            result: 分析结果
            output_format: 输出格式 (html, json, console)
            output_path: 输出文件路径（可选）
            suggestions: 优化建议列表（可选）
            complexity_metrics: 复杂度指标（可选）
            pattern_analysis: 模式分析结果（可选）
            detailed: 是否显示详细信息（仅console格式）
        
        Returns:
            报告内容（console格式返回None，直接打印）
        """
        # 如果没有指定格式，使用配置中的默认值
        if output_format is None:
            output_format = self.config.reporting_config.output_format
        
        # 验证格式
        output_format = output_format.lower()
        if output_format not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"不支持的输出格式: {output_format}. "
                f"支持的格式: {', '.join(self.SUPPORTED_FORMATS)}"
            )
        
        # 根据格式生成报告
        if output_format == 'html':
            return self.html_reporter.generate(
                result, output_path, suggestions, complexity_metrics, pattern_analysis
            )
        elif output_format == 'json':
            return self.json_reporter.generate(
                result, output_path, suggestions, complexity_metrics, pattern_analysis
            )
        elif output_format == 'console':
            self.console_reporter.print_report(result, detailed)
            return None
    
    def generate_html(self, result: AnalysisResult,
                      output_path: str = None,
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
        return self.html_reporter.generate(
            result, output_path, suggestions, complexity_metrics, pattern_analysis
        )
    
    def generate_json(self, result: AnalysisResult,
                      output_path: str = None,
                      suggestions: List[Dict] = None,
                      complexity_metrics: Dict = None,
                      pattern_analysis: Dict = None,
                      summary_only: bool = False,
                      ci_mode: bool = False) -> str:
        """生成JSON报告
        
        Args:
            result: 分析结果
            output_path: 输出文件路径（可选）
            suggestions: 优化建议列表（可选）
            complexity_metrics: 复杂度指标（可选）
            pattern_analysis: 模式分析结果（可选）
            summary_only: 是否只生成摘要
            ci_mode: 是否生成CI友好的格式
        
        Returns:
            JSON字符串
        """
        if ci_mode:
            return self.json_reporter.generate_for_ci(result)
        elif summary_only:
            return self.json_reporter.generate_summary(result)
        else:
            return self.json_reporter.generate(
                result, output_path, suggestions, complexity_metrics, pattern_analysis
            )
    
    def generate_console(self, result: AnalysisResult,
                         detailed: bool = False,
                         quick: bool = False) -> str:
        """生成控制台报告
        
        Args:
            result: 分析结果
            detailed: 是否显示详细信息
            quick: 是否生成快速报告
        
        Returns:
            控制台报告字符串
        """
        if quick:
            return self.console_reporter.generate_quick_report(result)
        else:
            return self.console_reporter.generate(result, detailed)
    
    def print_report(self, result: AnalysisResult,
                     format: str = 'console',
                     detailed: bool = False,
                     output_path: str = None,
                     suggestions: List[Dict] = None,
                     complexity_metrics: Dict = None,
                     pattern_analysis: Dict = None):
        """打印或保存报告
        
        Args:
            result: 分析结果
            format: 输出格式
            detailed: 是否显示详细信息
            output_path: 输出文件路径
            suggestions: 优化建议列表
            complexity_metrics: 复杂度指标
            pattern_analysis: 模式分析结果
        """
        format = format.lower()
        
        if format == 'console':
            self.console_reporter.print_report(result, detailed)
        elif format == 'html':
            if output_path is None:
                raise ValueError("HTML格式需要指定output_path")
            self.html_reporter.generate(
                result, output_path, suggestions, complexity_metrics, pattern_analysis
            )
            print(f"HTML报告已保存到: {output_path}")
        elif format == 'json':
            if output_path:
                self.json_reporter.generate(
                    result, output_path, suggestions, complexity_metrics, pattern_analysis
                )
                print(f"JSON报告已保存到: {output_path}")
            else:
                json_str = self.json_reporter.generate(
                    result, None, suggestions, complexity_metrics, pattern_analysis
                )
                print(json_str)
    
    def generate_batch_report(self, results: Dict[str, Optional[AnalysisResult]],
                              output_format: str = 'html',
                              output_dir: str = None) -> Dict[str, str]:
        """批量生成报告
        
        Args:
            results: 文件路径到分析结果的映射
            output_format: 输出格式
            output_dir: 输出目录
        
        Returns:
            文件路径到报告路径的映射
        """
        report_paths = {}
        
        if output_dir:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
        
        for file_path, result in results.items():
            if result is None:
                continue
            
            # 生成输出文件名
            if output_dir:
                file_name = Path(file_path).stem
                report_file = output_path / f"{file_name}_report.{output_format}"
                report_path = str(report_file)
            else:
                report_path = None
            
            # 生成报告
            if output_format == 'html':
                self.html_reporter.generate(result, report_path)
            elif output_format == 'json':
                self.json_reporter.generate(result, report_path)
            
            if report_path:
                report_paths[file_path] = report_path
        
        return report_paths
    
    def get_summary(self, result: AnalysisResult) -> Dict[str, Any]:
        """获取分析摘要
        
        Args:
            result: 分析结果
        
        Returns:
            摘要信息字典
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
        
        # 计算严重程度分数
        severity_weights = {"critical": 10, "high": 5, "medium": 3, "low": 1}
        severity_score = sum(
            severity_counts[sev] * severity_weights[sev]
            for sev in severity_counts
        )
        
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
        
        # 收集关键问题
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
        
        return {
            "file_path": result.file_path,
            "total_issues": result.total_issues,
            "rating": {
                "grade": grade,
                "description": description,
                "severity_score": severity_score
            },
            "statistics": {
                "by_category": category_counts,
                "by_severity": severity_counts
            },
            "key_issues": all_issues[:10]
        }


# 便捷函数
def create_reporter(config: Config = None) -> Reporter:
    """创建报告器实例
    
    Args:
        config: 配置实例
    
    Returns:
        报告器实例
    """
    return Reporter(config)


def generate_report(result: AnalysisResult,
                    format: str = 'console',
                    output_path: str = None,
                    config: Config = None) -> Union[str, None]:
    """便捷函数：生成报告
    
    Args:
        result: 分析结果
        format: 输出格式
        output_path: 输出文件路径
        config: 配置实例
    
    Returns:
        报告内容
    """
    reporter = Reporter(config)
    return reporter.generate(result, format, output_path)
