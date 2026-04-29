"""
配置模块
========

管理系统配置参数，包括分析级别、检测规则、优化策略等。
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class AnalysisLevel(Enum):
    """分析级别枚举"""
    BASIC = "basic"      # 基础分析，适合初学者
    STANDARD = "standard"  # 标准分析
    ADVANCED = "advanced"  # 高级分析，适合专业开发者
    AGGRESSIVE = "aggressive"  # 激进分析，全面检测


class SeverityLevel(Enum):
    """严重程度枚举"""
    LOW = "low"        # 低级问题，建议优化
    MEDIUM = "medium"   # 中级问题，推荐优化
    HIGH = "high"       # 高级问题，应该优化
    CRITICAL = "critical"  # 严重问题，必须优化


@dataclass
class DetectionRules:
    """检测规则配置"""
    # 性能检测规则
    enable_performance_detection: bool = True
    enable_loop_optimization: bool = True
    enable_memory_optimization: bool = True
    enable_algorithm_analysis: bool = True
    
    # 资源泄漏检测规则
    enable_resource_leak_detection: bool = True
    enable_file_handle_detection: bool = True
    enable_connection_detection: bool = True
    enable_thread_detection: bool = True
    
    # 错误检测规则
    enable_error_detection: bool = True
    enable_type_error_detection: bool = True
    enable_boundary_check: bool = True
    enable_exception_analysis: bool = True
    
    # 代码质量检测规则
    enable_code_quality: bool = True
    enable_duplicate_code: bool = True
    enable_dead_code: bool = True
    enable_style_issues: bool = True


@dataclass
class MLConfig:
    """机器学习模块配置"""
    enable_ml_recommendations: bool = True
    model_type: str = "lightweight"  # lightweight, standard
    confidence_threshold: float = 0.7
    max_recommendations: int = 10
    enable_pattern_matching: bool = True
    enable_refactoring_suggestions: bool = True


@dataclass
class ReportingConfig:
    """报告生成配置"""
    output_format: str = "html"  # html, json, console
    include_details: bool = True
    include_explanations: bool = True
    beginner_friendly: bool = True
    show_statistics: bool = True
    color_output: bool = True
    max_issues_per_category: int = 20


@dataclass
class Config:
    """主配置类"""
    # 分析级别
    analysis_level: AnalysisLevel = AnalysisLevel.STANDARD
    
    # 检测规则
    detection_rules: DetectionRules = field(default_factory=DetectionRules)
    
    # 机器学习配置
    ml_config: MLConfig = field(default_factory=MLConfig)
    
    # 报告配置
    reporting_config: ReportingConfig = field(default_factory=ReportingConfig)
    
    # 高级配置
    max_line_length: int = 100
    max_function_lines: int = 50
    max_nesting_depth: int = 4
    ignore_patterns: List[str] = field(default_factory=lambda: [
        r"__pycache__",
        r"\.pyc$",
        r"\.git",
        r"venv",
        r"\.venv",
        r"node_modules",
    ])
    
    # 自定义规则
    custom_rules: Dict[str, Any] = field(default_factory=dict)
    
    def apply_analysis_level(self, level: AnalysisLevel):
        """根据分析级别应用预设配置"""
        self.analysis_level = level
        
        if level == AnalysisLevel.BASIC:
            # 基础级别：只检测最常见的问题
            self.detection_rules.enable_algorithm_analysis = False
            self.detection_rules.enable_advanced_performance = False
            self.ml_config.enable_ml_recommendations = False
            self.reporting_config.beginner_friendly = True
            self.reporting_config.include_explanations = True
            
        elif level == AnalysisLevel.STANDARD:
            # 标准级别：平衡检测
            pass  # 使用默认值
            
        elif level == AnalysisLevel.ADVANCED:
            # 高级级别：全面检测
            self.detection_rules.enable_algorithm_analysis = True
            self.ml_config.enable_ml_recommendations = True
            self.ml_config.confidence_threshold = 0.6
            self.reporting_config.beginner_friendly = False
            
        elif level == AnalysisLevel.AGGRESSIVE:
            # 激进级别：最大检测
            self.detection_rules.enable_algorithm_analysis = True
            self.detection_rules.enable_performance_detection = True
            self.detection_rules.enable_resource_leak_detection = True
            self.detection_rules.enable_error_detection = True
            self.detection_rules.enable_code_quality = True
            self.ml_config.enable_ml_recommendations = True
            self.ml_config.confidence_threshold = 0.5
            self.reporting_config.include_details = True
            self.reporting_config.show_statistics = True


# 默认配置实例
default_config = Config()


def get_config(level: Optional[str] = None) -> Config:
    """获取配置实例
    
    Args:
        level: 分析级别名称 (basic, standard, advanced, aggressive)
    
    Returns:
        配置实例
    """
    config = Config()
    
    if level:
        level_map = {
            "basic": AnalysisLevel.BASIC,
            "standard": AnalysisLevel.STANDARD,
            "advanced": AnalysisLevel.ADVANCED,
            "aggressive": AnalysisLevel.AGGRESSIVE,
        }
        if level in level_map:
            config.apply_analysis_level(level_map[level])
    
    return config
