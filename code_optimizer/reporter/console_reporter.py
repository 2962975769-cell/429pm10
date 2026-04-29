"""
控制台报告生成器
================

生成终端友好的格式化报告输出。
"""

import sys
from typing import List, Dict, Any, Optional
from datetime import datetime

from code_optimizer.config import Config, get_config
from code_optimizer.utils import AnalysisResult, CodeIssue


class ConsoleReporter:
    """控制台报告生成器"""
    
    # ANSI颜色代码
    COLORS = {
        "reset": "\033[0m",
        "bold": "\033[1m",
        "dim": "\033[2m",
        "underline": "\033[4m",
        "blink": "\033[5m",
        "reverse": "\033[7m",
        "hidden": "\033[8m",
        
        # 前景色
        "black": "\033[30m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        
        # 背景色
        "bg_black": "\033[40m",
        "bg_red": "\033[41m",
        "bg_green": "\033[42m",
        "bg_yellow": "\033[43m",
        "bg_blue": "\033[44m",
        "bg_magenta": "\033[45m",
        "bg_cyan": "\033[46m",
        "bg_white": "\033[47m",
        
        # 亮色
        "bright_black": "\033[90m",
        "bright_red": "\033[91m",
        "bright_green": "\033[92m",
        "bright_yellow": "\033[93m",
        "bright_blue": "\033[94m",
        "bright_magenta": "\033[95m",
        "bright_cyan": "\033[96m",
        "bright_white": "\033[97m",
    }
    
    # 严重程度颜色映射
    SEVERITY_COLORS = {
        "critical": "bg_red",
        "high": "bright_red",
        "medium": "bright_yellow",
        "low": "bright_blue"
    }
    
    # 类别颜色映射
    CATEGORY_COLORS = {
        "performance": "bright_magenta",
        "resource_leak": "bright_red",
        "error": "bright_yellow",
        "code_quality": "bright_cyan"
    }
    
    # 类别标签
    CATEGORY_LABELS = {
        "performance": "性能问题",
        "resource_leak": "资源泄漏",
        "error": "潜在错误",
        "code_quality": "代码质量"
    }
    
    # 严重程度标签
    SEVERITY_LABELS = {
        "critical": "严重",
        "high": "高危",
        "medium": "中等",
        "low": "轻微"
    }
    
    def __init__(self, config: Config = None, use_colors: bool = None):
        """初始化控制台报告生成器
        
        Args:
            config: 配置实例
            use_colors: 是否使用颜色（默认自动检测）
        """
        self.config = config or get_config()
        self.beginner_friendly = self.config.reporting_config.beginner_friendly
        
        # 自动检测是否支持颜色
        if use_colors is None:
            self.use_colors = self._supports_color()
        else:
            self.use_colors = use_colors
    
    def _supports_color(self) -> bool:
        """检测终端是否支持颜色"""
        plat = sys.platform
        supported_platform = plat != 'Pocket PC' and (
            plat != 'win32' or 'ANSICON' in os.environ
        )
        
        is_a_tty = hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()
        
        return supported_platform and is_a_tty
    
    def colorize(self, text: str, *colors: str) -> str:
        """添加颜色
        
        Args:
            text: 文本
            colors: 颜色名称列表
        
        Returns:
            带颜色的文本
        """
        if not self.use_colors:
            return text
        
        color_codes = ''.join(self.COLORS.get(c, '') for c in colors)
        return f"{color_codes}{text}{self.COLORS['reset']}"
    
    def generate(self, result: AnalysisResult, detailed: bool = False) -> str:
        """生成控制台报告
        
        Args:
            result: 分析结果
            detailed: 是否显示详细信息
        
        Returns:
            格式化的报告字符串
        """
        lines = []
        
        # 标题
        lines.append(self._generate_header(result))
        lines.append("")
        
        # 总体评级
        lines.append(self._generate_rating(result))
        lines.append("")
        
        # 统计信息
        lines.append(self._generate_statistics(result))
        lines.append("")
        
        # 问题列表
        lines.append(self._generate_issues_list(result, detailed))
        lines.append("")
        
        # 摘要
        lines.append(self._generate_summary(result))
        
        return "\n".join(lines)
    
    def _generate_header(self, result: AnalysisResult) -> str:
        """生成报告头部"""
        header_lines = []
        
        # 标题
        title = "代码优化分析报告"
        separator = "=" * 60
        
        header_lines.append(self.colorize(separator, "bright_cyan"))
        header_lines.append(
            self.colorize(f"  {title}", "bright_cyan", "bold") +
            self.colorize(f"  -  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", "dim")
        )
        header_lines.append(self.colorize(separator, "bright_cyan"))
        
        # 文件路径
        header_lines.append(f"  文件: {result.file_path}")
        
        return "\n".join(header_lines)
    
    def _generate_rating(self, result: AnalysisResult) -> str:
        """生成总体评级"""
        # 计算严重程度分数
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for category_issues in result.issues_by_category.values():
            for issue in category_issues:
                severity_counts[issue.severity] += 1
        
        severity_weights = {"critical": 10, "high": 5, "medium": 3, "low": 1}
        severity_score = sum(
            severity_counts[sev] * severity_weights[sev]
            for sev in severity_counts
        )
        
        # 确定评级
        if severity_score == 0:
            grade = "A"
            grade_color = "bright_green"
            description = "优秀 - 未发现问题"
        elif severity_score <= 5:
            grade = "B"
            grade_color = "bright_blue"
            description = "良好 - 仅有轻微问题"
        elif severity_score <= 15:
            grade = "C"
            grade_color = "bright_yellow"
            description = "一般 - 建议优化"
        elif severity_score <= 30:
            grade = "D"
            grade_color = "bright_red"
            description = "较差 - 需要改进"
        else:
            grade = "F"
            grade_color = "red"
            description = "很差 - 存在严重问题"
        
        lines = []
        lines.append(self.colorize("  总体评级", "bold"))
        lines.append("  " + "-" * 30)
        
        # 评级显示
        grade_display = f"  等级: {self.colorize(grade, grade_color, 'bold')}"
        lines.append(grade_display)
        lines.append(f"  描述: {description}")
        lines.append(f"  严重程度分数: {severity_score}")
        
        return "\n".join(lines)
    
    def _generate_statistics(self, result: AnalysisResult) -> str:
        """生成统计信息"""
        lines = []
        lines.append(self.colorize("  统计信息", "bold"))
        lines.append("  " + "-" * 30)
        
        # 总问题数
        total_line = f"  总问题数: {self.colorize(str(result.total_issues), 'bright_yellow')}"
        lines.append(total_line)
        
        # 按类别统计
        lines.append("")
        lines.append("  按类别分布:")
        for category, issues in result.issues_by_category.items():
            count = len(issues)
            label = self.CATEGORY_LABELS.get(category, category)
            color = self.CATEGORY_COLORS.get(category, "white")
            
            if count > 0:
                lines.append(f"    {self.colorize(label, color)}: {count}")
        
        # 按严重程度统计
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for category_issues in result.issues_by_category.values():
            for issue in category_issues:
                severity_counts[issue.severity] += 1
        
        lines.append("")
        lines.append("  按严重程度分布:")
        for severity in ["critical", "high", "medium", "low"]:
            count = severity_counts[severity]
            label = self.SEVERITY_LABELS.get(severity, severity)
            color = self.SEVERITY_COLORS.get(severity, "white")
            
            if count > 0:
                lines.append(f"    {self.colorize(label, color)}: {count}")
        
        return "\n".join(lines)
    
    def _generate_issues_list(self, result: AnalysisResult, detailed: bool) -> str:
        """生成问题列表"""
        lines = []
        
        if result.total_issues == 0:
            lines.append(self.colorize("  太棒了！未发现任何问题", "bright_green", "bold"))
            return "\n".join(lines)
        
        lines.append(self.colorize("  问题详情", "bold"))
        lines.append("  " + "-" * 30)
        
        # 收集所有问题
        all_issues = []
        for category_issues in result.issues_by_category.values():
            all_issues.extend(category_issues)
        
        # 按严重程度排序
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_issues.sort(key=lambda x: severity_order.get(x.severity, 4))
        
        # 显示问题
        for i, issue in enumerate(all_issues, 1):
            lines.append("")
            lines.append(self._format_issue(issue, i, detailed))
        
        return "\n".join(lines)
    
    def _format_issue(self, issue: CodeIssue, index: int, detailed: bool) -> str:
        """格式化单个问题"""
        lines = []
        
        # 问题头部
        severity_label = self.SEVERITY_LABELS.get(issue.severity, issue.severity)
        severity_color = self.SEVERITY_COLORS.get(issue.severity, "white")
        category_label = self.CATEGORY_LABELS.get(issue.category, issue.category)
        category_color = self.CATEGORY_COLORS.get(issue.category, "white")
        
        header = (
            f"  [{self.colorize(severity_label, severity_color, 'bold')}] "
            f"{self.colorize(category_label, category_color)} - "
            f"第 {issue.line_number} 行"
        )
        lines.append(header)
        
        # 问题消息
        lines.append(f"      {issue.message}")
        
        # 详细信息
        if detailed:
            lines.append("")
            lines.append(f"      说明: {issue.explanation}")
            lines.append(f"      建议: {issue.suggestion}")
            
            # 代码片段
            if issue.code_snippet:
                lines.append("")
                lines.append("      问题代码:")
                for line in issue.code_snippet.split('\n'):
                    lines.append(f"        {self.colorize(line, 'dim')}")
            
            # 优化后代码
            if issue.optimized_code:
                lines.append("")
                lines.append("      优化后:")
                for line in issue.optimized_code.split('\n'):
                    lines.append(f"        {self.colorize(line, 'bright_green')}")
            
            # 初学者提示
            if self.beginner_friendly:
                lines.append("")
                lines.append(self.colorize("      💡 初学者提示:", "bright_cyan"))
                lines.append(f"         {issue.explanation}")
        
        return "\n".join(lines)
    
    def _generate_summary(self, result: AnalysisResult) -> str:
        """生成摘要"""
        lines = []
        lines.append(self.colorize("  " + "=" * 30, "dim"))
        
        if result.total_issues == 0:
            lines.append(self.colorize("  ✅ 代码质量良好，继续保持！", "bright_green", "bold"))
        else:
            # 统计严重问题
            critical_count = 0
            high_count = 0
            for category_issues in result.issues_by_category.values():
                for issue in category_issues:
                    if issue.severity == "critical":
                        critical_count += 1
                    elif issue.severity == "high":
                        high_count += 1
            
            if critical_count > 0 or high_count > 0:
                lines.append(self.colorize(
                    f"  ⚠️  发现 {critical_count} 个严重问题和 {high_count} 个高危问题，建议优先修复",
                    "bright_red", "bold"
                ))
            else:
                lines.append(self.colorize(
                    f"  ℹ️  发现 {result.total_issues} 个问题，建议进行优化",
                    "bright_yellow"
                ))
        
        lines.append(self.colorize("  " + "=" * 30, "dim"))
        
        return "\n".join(lines)
    
    def generate_quick_report(self, result: AnalysisResult) -> str:
        """生成快速报告（简洁版）
        
        Args:
            result: 分析结果
        
        Returns:
            简洁的报告字符串
        """
        # 统计严重问题
        severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for category_issues in result.issues_by_category.values():
            for issue in category_issues:
                severity_counts[issue.severity] += 1
        
        parts = []
        
        # 文件名
        parts.append(f"{result.file_path}")
        
        # 总问题数
        if result.total_issues == 0:
            parts.append(self.colorize("✅ 无问题", "bright_green"))
        else:
            parts.append(f"发现 {result.total_issues} 个问题")
            
            # 严重程度
            severity_parts = []
            if severity_counts["critical"] > 0:
                severity_parts.append(
                    self.colorize(f"严重: {severity_counts['critical']}", "bright_red")
                )
            if severity_counts["high"] > 0:
                severity_parts.append(
                    self.colorize(f"高危: {severity_counts['high']}", "red")
                )
            if severity_counts["medium"] > 0:
                severity_parts.append(
                    self.colorize(f"中等: {severity_counts['medium']}", "bright_yellow")
                )
            if severity_counts["low"] > 0:
                severity_parts.append(
                    self.colorize(f"轻微: {severity_counts['low']}", "bright_blue")
                )
            
            if severity_parts:
                parts.append(f"({', '.join(severity_parts)})")
        
        return " ".join(parts)
    
    def print_report(self, result: AnalysisResult, detailed: bool = False):
        """打印报告到控制台
        
        Args:
            result: 分析结果
            detailed: 是否显示详细信息
        """
        report = self.generate(result, detailed)
        print(report)
    
    def print_quick_report(self, result: AnalysisResult):
        """打印快速报告到控制台
        
        Args:
            result: 分析结果
        """
        report = self.generate_quick_report(result)
        print(report)
