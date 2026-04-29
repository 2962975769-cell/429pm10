"""
智能代码优化助手系统
======================

一个通过静态代码分析和机器学习技术，自动检测Python代码中性能瓶颈、
资源泄漏及潜在错误的智能系统。结合代码上下文生成针对性优化建议，
提供可视化报告辅助开发者快速定位问题。

主要功能：
- 静态代码分析
- 性能瓶颈检测
- 资源泄漏检测
- 潜在错误检测
- 机器学习优化建议
- 可视化报告生成
- 初学者友好的解释

版本：0.1.0
"""

__version__ = '0.1.0'
__author__ = 'Code Optimizer Team'

from code_optimizer.analyzer import CodeAnalyzer
from code_optimizer.optimizer import CodeOptimizer
from code_optimizer.reporter import Reporter

__all__ = ['CodeAnalyzer', 'CodeOptimizer', 'Reporter']
