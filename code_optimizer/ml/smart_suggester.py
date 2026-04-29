"""
智能建议生成器
==============

基于代码模式和统计分析，生成智能优化建议。
使用轻量级的规则引擎和启发式方法。
"""

import ast
import re
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from collections import defaultdict

from code_optimizer.config import Config, get_config
from code_optimizer.utils import CodeIssue, AnalysisResult
from code_optimizer.ml.pattern_recognizer import PatternRecognizer


@dataclass
class SmartSuggestion:
    """智能建议数据类"""
    suggestion_id: str
    title: str
    category: str
    priority: str
    problem: str
    root_cause: str
    solution: str
    before_code: str
    after_code: str
    expected_benefit: str
    implementation_difficulty: str
    confidence: float
    references: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "suggestion_id": self.suggestion_id,
            "title": self.title,
            "category": self.category,
            "priority": self.priority,
            "problem": self.problem,
            "root_cause": self.root_cause,
            "solution": self.solution,
            "before_code": self.before_code,
            "after_code": self.after_code,
            "expected_benefit": self.expected_benefit,
            "implementation_difficulty": self.implementation_difficulty,
            "confidence": self.confidence,
            "references": self.references
        }


class SmartSuggester:
    """智能建议生成器"""
    
    def __init__(self, config: Config = None):
        """初始化智能建议生成器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
        self.pattern_recognizer = PatternRecognizer(self.config)
        
        # 启发式规则库
        self._initialize_heuristics()
    
    def _initialize_heuristics(self):
        """初始化启发式规则库"""
        self.performance_heuristics = {
            "loop_optimization": {
                "id": "HEUR-PERF-001",
                "title": "循环优化机会",
                "conditions": [
                    "检测到for循环",
                    "循环内部有列表append操作"
                ],
                "suggestion": {
                    "problem": "在循环中使用append构建列表",
                    "root_cause": "列表推导式在底层有优化，比显式循环+append更快",
                    "solution": "使用列表推导式替代循环+append",
                    "expected_benefit": "性能提升约1.5-2倍，代码更简洁",
                    "implementation_difficulty": "easy",
                    "confidence": 0.85
                }
            },
            "string_concat_optimization": {
                "id": "HEUR-PERF-002",
                "title": "字符串拼接优化",
                "conditions": [
                    "循环中使用+=操作符",
                    "操作数是字符串"
                ],
                "suggestion": {
                    "problem": "在循环中使用+=拼接字符串",
                    "root_cause": "Python字符串不可变，每次+=都会创建新字符串",
                    "solution": "使用str.join()方法批量拼接字符串",
                    "expected_benefit": "大数据量下性能提升显著（O(n)替代O(n²)）",
                    "implementation_difficulty": "easy",
                    "confidence": 0.9
                }
            },
            "nested_loop_optimization": {
                "id": "HEUR-PERF-003",
                "title": "嵌套循环优化",
                "conditions": [
                    "检测到两层或更多嵌套循环",
                    "内层循环用于查找匹配"
                ],
                "suggestion": {
                    "problem": "嵌套循环可能导致高时间复杂度",
                    "root_cause": "两层嵌套循环通常意味着O(n²)时间复杂度",
                    "solution": "考虑使用字典/集合进行O(1)查找",
                    "expected_benefit": "时间复杂度从O(n²)降到O(n)",
                    "implementation_difficulty": "medium",
                    "confidence": 0.75
                }
            }
        }
        
        self.maintainability_heuristics = {
            "function_refactoring": {
                "id": "HEUR-MAINT-001",
                "title": "函数重构机会",
                "conditions": [
                    "函数行数超过阈值",
                    "函数包含多个逻辑块"
                ],
                "suggestion": {
                    "problem": "函数过长，难以理解和维护",
                    "root_cause": "函数承担了过多职责",
                    "solution": "按单一职责原则拆分为多个函数",
                    "expected_benefit": "代码更易读、测试和维护",
                    "implementation_difficulty": "medium",
                    "confidence": 0.8
                }
            },
            "deep_nesting_refactoring": {
                "id": "HEUR-MAINT-002",
                "title": "深层嵌套重构",
                "conditions": [
                    "嵌套深度超过4层",
                    "使用if-else嵌套"
                ],
                "suggestion": {
                    "problem": "代码嵌套过深，难以理解",
                    "root_cause": "使用多层条件判断",
                    "solution": "使用卫语句早期返回，或提取方法",
                    "expected_benefit": "代码可读性显著提升",
                    "implementation_difficulty": "medium",
                    "confidence": 0.85
                }
            }
        }
        
        self.security_heuristics = {
            "sql_injection_prevention": {
                "id": "HEUR-SEC-001",
                "title": "SQL注入防护",
                "conditions": [
                    "使用字符串格式化构建SQL",
                    "包含用户输入变量"
                ],
                "suggestion": {
                    "problem": "SQL查询使用字符串格式化，存在注入风险",
                    "root_cause": "恶意用户可以通过输入执行任意SQL",
                    "solution": "使用参数化查询或ORM框架",
                    "expected_benefit": "消除SQL注入安全漏洞",
                    "implementation_difficulty": "medium",
                    "confidence": 0.9
                }
            },
            "eval_usage_warning": {
                "id": "HEUR-SEC-002",
                "title": "eval使用警告",
                "conditions": [
                    "使用eval()函数",
                    "参数来自外部输入"
                ],
                "suggestion": {
                    "problem": "使用eval()执行动态代码",
                    "root_cause": "eval()可以执行任意代码，存在严重安全风险",
                    "solution": "使用ast.literal_eval()或重新设计避免动态执行",
                    "expected_benefit": "消除代码执行安全漏洞",
                    "implementation_difficulty": "medium",
                    "confidence": 0.95
                }
            }
        }
    
    def generate_suggestions(self, tree: ast.AST, code: str, 
                             analysis_result: AnalysisResult = None) -> List[SmartSuggestion]:
        """生成智能建议
        
        Args:
            tree: AST根节点
            code: 源代码
            analysis_result: 分析结果（可选）
        
        Returns:
            智能建议列表
        """
        suggestions = []
        
        # 首先识别模式
        pattern_result = self.pattern_recognizer.recognize(tree, code)
        patterns = pattern_result.get("patterns", [])
        
        # 基于模式生成建议
        for pattern in patterns:
            if pattern["is_antipattern"]:
                suggestion = self._pattern_to_suggestion(pattern)
                if suggestion:
                    suggestions.append(suggestion)
        
        # 基于分析结果生成额外建议
        if analysis_result:
            analysis_suggestions = self._generate_from_analysis(analysis_result)
            suggestions.extend(analysis_suggestions)
        
        # 按优先级排序
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        suggestions.sort(key=lambda s: priority_order.get(s.priority, 4))
        
        # 去重
        unique_suggestions = self._deduplicate_suggestions(suggestions)
        
        return unique_suggestions
    
    def _pattern_to_suggestion(self, pattern: Dict) -> Optional[SmartSuggestion]:
        """将模式转换为智能建议"""
        if not pattern.get("is_antipattern"):
            return None
        
        # 确定优先级
        severity = pattern.get("severity", "medium")
        priority_map = {
            "critical": "critical",
            "high": "high",
            "medium": "medium",
            "low": "low"
        }
        
        # 构建建议
        suggestion = SmartSuggestion(
            suggestion_id=pattern.get("pattern_id", "UNKNOWN"),
            title=pattern.get("name", "未知模式"),
            category=pattern.get("category", "other"),
            priority=priority_map.get(severity, "medium"),
            problem=pattern.get("description", ""),
            root_cause=f"检测到反模式: {pattern.get('context', '')}",
            solution="\n".join(pattern.get("solutions", ["考虑重构代码"])),
            before_code=pattern.get("examples", [""])[0] if pattern.get("examples") else "",
            after_code="",
            expected_benefit=self._get_expected_benefit(pattern),
            implementation_difficulty=self._get_difficulty(pattern),
            confidence=pattern.get("confidence", 0.7),
            references=pattern.get("references", [])
        )
        
        return suggestion
    
    def _generate_from_analysis(self, result: AnalysisResult) -> List[SmartSuggestion]:
        """从分析结果生成建议"""
        suggestions = []
        
        # 统计各类问题
        issue_summary = self._summarize_issues(result)
        
        # 如果有多个性能问题，建议整体性能审查
        if issue_summary.get("performance", 0) >= 3:
            suggestions.append(SmartSuggestion(
                suggestion_id="SUGG-PERF-001",
                title="性能优化审查建议",
                category="performance",
                priority="medium",
                problem="检测到多个性能相关问题",
                root_cause="代码中存在多处可能影响性能的模式",
                solution="建议进行全面的性能审查，考虑使用性能分析工具",
                before_code="",
                after_code="",
                expected_benefit="识别并解决主要性能瓶颈",
                implementation_difficulty="medium",
                confidence=0.7
            ))
        
        # 如果有安全问题，强烈建议修复
        if issue_summary.get("resource_leak", 0) >= 1:
            suggestions.append(SmartSuggestion(
                suggestion_id="SUGG-SEC-001",
                title="资源管理问题",
                category="resource_leak",
                priority="high",
                problem="检测到资源泄漏风险",
                root_cause="代码中存在未正确管理的资源",
                solution="立即审查资源管理代码，确保所有资源正确释放",
                before_code="",
                after_code="",
                expected_benefit="防止资源耗尽和程序崩溃",
                implementation_difficulty="medium",
                confidence=0.85
            ))
        
        return suggestions
    
    def _summarize_issues(self, result: AnalysisResult) -> Dict[str, int]:
        """汇总问题统计"""
        summary = {}
        for category, issues in result.issues_by_category.items():
            summary[category] = len(issues)
        return summary
    
    def _get_expected_benefit(self, pattern: Dict) -> str:
        """获取预期收益"""
        category = pattern.get("category", "other")
        severity = pattern.get("severity", "medium")
        
        benefit_map = {
            ("performance", "critical"): "性能提升非常显著",
            ("performance", "high"): "性能提升显著",
            ("performance", "medium"): "性能有一定提升",
            ("performance", "low"): "性能有轻微提升",
            ("security", "critical"): "消除严重安全漏洞",
            ("security", "high"): "消除重要安全风险",
            ("maintainability", "high"): "代码可维护性大幅提升",
            ("maintainability", "medium"): "代码更易理解",
        }
        
        return benefit_map.get((category, severity), "代码质量有所改善")
    
    def _get_difficulty(self, pattern: Dict) -> str:
        """获取实现难度"""
        severity = pattern.get("severity", "medium")
        
        # 通常严重问题修复难度较大
        difficulty_map = {
            "critical": "hard",
            "high": "medium",
            "medium": "medium",
            "low": "easy"
        }
        
        return difficulty_map.get(severity, "medium")
    
    def _deduplicate_suggestions(self, suggestions: List[SmartSuggestion]) -> List[SmartSuggestion]:
        """去重建议"""
        seen = set()
        unique = []
        
        for suggestion in suggestions:
            key = (suggestion.suggestion_id, suggestion.title)
            if key not in seen:
                seen.add(key)
                unique.append(suggestion)
        
        return unique
    
    def get_prioritized_roadmap(self, suggestions: List[SmartSuggestion]) -> Dict[str, Any]:
        """获取优先级排序的优化路线图
        
        Args:
            suggestions: 建议列表
        
        Returns:
            路线图信息
        """
        # 按优先级分组
        by_priority = defaultdict(list)
        for suggestion in suggestions:
            by_priority[suggestion.priority].append(suggestion)
        
        # 生成路线图
        roadmap = {
            "immediate": {  # 立即处理
                "title": "立即处理（Critical）",
                "suggestions": [s.to_dict() for s in by_priority.get("critical", [])],
                "description": "这些问题需要立即修复，可能导致严重问题"
            },
            "short_term": {  # 短期处理
                "title": "短期处理（High）",
                "suggestions": [s.to_dict() for s in by_priority.get("high", [])],
                "description": "这些问题应该在近期修复"
            },
            "medium_term": {  # 中期处理
                "title": "中期处理（Medium）",
                "suggestions": [s.to_dict() for s in by_priority.get("medium", [])],
                "description": "这些问题可以在下次重构时处理"
            },
            "long_term": {  # 长期处理
                "title": "长期处理（Low）",
                "suggestions": [s.to_dict() for s in by_priority.get("low", [])],
                "description": "这些是改进建议，可以根据时间安排处理"
            }
        }
        
        # 添加统计信息
        roadmap["statistics"] = {
            "total_suggestions": len(suggestions),
            "by_priority": {
                "critical": len(by_priority.get("critical", [])),
                "high": len(by_priority.get("high", [])),
                "medium": len(by_priority.get("medium", [])),
                "low": len(by_priority.get("low", []))
            }
        }
        
        # 计算预计工作量
        difficulty_weights = {"easy": 1, "medium": 3, "hard": 5}
        total_effort = sum(
            difficulty_weights.get(s.implementation_difficulty, 2)
            for s in suggestions
        )
        
        roadmap["statistics"]["estimated_effort"] = {
            "total_points": total_effort,
            "description": f"预计需要约 {max(1, total_effort // 5)} 个工作日完成"
        }
        
        return roadmap
    
    def get_beginner_friendly_suggestions(self, suggestions: List[SmartSuggestion]) -> List[Dict[str, Any]]:
        """获取适合初学者的建议
        
        Args:
            suggestions: 建议列表
        
        Returns:
            初学者友好的建议列表
        """
        # 只返回容易实现的建议
        easy_suggestions = [
            s for s in suggestions 
            if s.implementation_difficulty == "easy"
        ]
        
        beginner_suggestions = []
        for s in easy_suggestions:
            beginner_suggestions.append({
                "title": s.title,
                "what_to_do": s.solution,
                "why_it_matters": s.problem,
                "expected_result": s.expected_benefit,
                "before": s.before_code,
                "after": s.after_code,
                "confidence": s.confidence
            })
        
        return beginner_suggestions
    
    def get_advanced_insights(self, suggestions: List[SmartSuggestion]) -> List[Dict[str, Any]]:
        """获取专业开发者的高级见解
        
        Args:
            suggestions: 建议列表
        
        Returns:
            高级见解列表
        """
        # 按类别分组
        by_category = defaultdict(list)
        for s in suggestions:
            by_category[s.category].append(s)
        
        insights = []
        for category, category_suggestions in by_category.items():
            if category_suggestions:
                # 计算该类别的统计
                severity_counts = defaultdict(int)
                for s in category_suggestions:
                    severity_counts[s.priority] += 1
                
                insights.append({
                    "category": category,
                    "total_suggestions": len(category_suggestions),
                    "by_severity": dict(severity_counts),
                    "top_issues": [
                        {
                            "title": s.title,
                            "priority": s.priority,
                            "solution": s.solution
                        }
                        for s in category_suggestions[:3]
                    ],
                    "recommendations": self._get_category_recommendations(category)
                })
        
        return insights
    
    def _get_category_recommendations(self, category: str) -> str:
        """获取类别的推荐"""
        recommendations = {
            "performance": "建议使用性能分析工具（如cProfile）确认瓶颈，"
                          "优先优化热点代码路径。",
            "security": "安全问题应优先处理，建议进行安全审计，"
                       "遵循OWASP安全编码指南。",
            "maintainability": "建议在下次重构时处理，遵循SOLID原则，"
                             "保持代码简洁和模块化。",
            "readability": "这些是风格改进，建议在代码审查时统一规范，"
                          "使用自动化工具（如autopep8）保持一致性。"
        }
        
        return recommendations.get(category, "建议根据具体情况制定优化计划。")
