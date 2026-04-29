"""
机器学习模块
============

提供轻量级的代码模式识别和智能优化建议功能。
使用统计方法和规则引擎，不需要重型机器学习框架。
"""

from code_optimizer.ml.pattern_recognizer import PatternRecognizer
from code_optimizer.ml.smart_suggester import SmartSuggester
from code_optimizer.ml.complexity_predictor import ComplexityPredictor

__all__ = ['PatternRecognizer', 'SmartSuggester', 'ComplexityPredictor']
