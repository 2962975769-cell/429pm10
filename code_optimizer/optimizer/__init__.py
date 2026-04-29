"""
优化建议生成模块
================

根据检测到的问题生成针对性的优化建议和重构方案。
"""

from code_optimizer.optimizer.suggestion_generator import SuggestionGenerator, CodeOptimizer

__all__ = ['SuggestionGenerator', 'CodeOptimizer']
