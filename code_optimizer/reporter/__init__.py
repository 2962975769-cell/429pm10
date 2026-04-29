"""
报告生成模块
============

生成可视化分析报告，支持多种输出格式。

重构后的架构遵循单一职责原则：
- DataProcessor: 数据验证、清理和统计计算
- TemplateRenderer: Jinja2模板加载和渲染
- HTMLReporter: 协调数据处理和视图渲染
"""

from code_optimizer.reporter.html_reporter import HTMLReporter
from code_optimizer.reporter.json_reporter import JSONReporter
from code_optimizer.reporter.console_reporter import ConsoleReporter
from code_optimizer.reporter.reporter import Reporter
from code_optimizer.reporter.data_processor import DataProcessor, ValidationError
from code_optimizer.reporter.template_renderer import TemplateRenderer, TemplateError

__all__ = [
    'HTMLReporter', 
    'JSONReporter', 
    'ConsoleReporter', 
    'Reporter',
    'DataProcessor',
    'TemplateRenderer',
    'ValidationError',
    'TemplateError'
]
