"""
检测器模块
==========

包含各种代码问题检测器：
- performance_detector: 性能瓶颈检测
- resource_detector: 资源泄漏检测
- error_detector: 潜在错误检测
- quality_detector: 代码质量检测
"""

from code_optimizer.detectors.performance_detector import PerformanceDetector
from code_optimizer.detectors.resource_detector import ResourceLeakDetector
from code_optimizer.detectors.error_detector import ErrorDetector
from code_optimizer.detectors.quality_detector import CodeQualityDetector

__all__ = [
    'PerformanceDetector',
    'ResourceLeakDetector',
    'ErrorDetector',
    'CodeQualityDetector'
]
