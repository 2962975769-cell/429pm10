"""
优化建议生成器
==============

根据检测到的问题生成针对性的优化建议和重构方案。
提供初学者友好的解释和专业开发者的详细信息。
"""

import ast
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum

from code_optimizer.config import Config, get_config, SeverityLevel
from code_optimizer.utils import CodeIssue, AnalysisResult


class SuggestionPriority(Enum):
    """建议优先级"""
    CRITICAL = "critical"    # 必须立即修复
    HIGH = "high"            # 应该尽快修复
    MEDIUM = "medium"        # 建议修复
    LOW = "low"              # 可选修复


@dataclass
class OptimizationSuggestion:
    """优化建议数据类"""
    issue_id: str
    category: str
    priority: str
    title: str
    problem: str
    explanation: str
    suggestion: str
    before_code: str
    after_code: str
    difficulty: str  # easy, medium, hard
    impact: str      # low, medium, high
    beginner_tip: Optional[str] = None
    advanced_tip: Optional[str] = None
    references: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "issue_id": self.issue_id,
            "category": self.category,
            "priority": self.priority,
            "title": self.title,
            "problem": self.problem,
            "explanation": self.explanation,
            "suggestion": self.suggestion,
            "before_code": self.before_code,
            "after_code": self.after_code,
            "difficulty": self.difficulty,
            "impact": self.impact,
            "beginner_tip": self.beginner_tip,
            "advanced_tip": self.advanced_tip,
            "references": self.references
        }


class SuggestionGenerator:
    """优化建议生成器"""
    
    def __init__(self, config: Config = None):
        """初始化建议生成器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
        self.beginner_friendly = self.config.reporting_config.beginner_friendly
        
        # 问题ID到建议模板的映射
        self.suggestion_templates = self._build_templates()
    
    def _build_templates(self) -> Dict[str, Dict[str, Any]]:
        """构建建议模板"""
        return {
            # 性能问题
            "PERF-001": {
                "title": "循环中使用+=进行字符串拼接",
                "problem": "在循环中使用+=操作符拼接字符串效率低下",
                "explanation": "Python中的字符串是不可变对象。每次使用+=拼接字符串时，"
                             "Python都会创建一个新的字符串对象，并复制旧字符串的内容。"
                             "这导致每次拼接的时间复杂度为O(n)，在循环中会导致O(n²)的总时间复杂度。",
                "suggestion": "使用str.join()方法或列表推导式来构建字符串",
                "before_code": """result = ""
for item in items:
    result += str(item)""",
                "after_code": """result = ''.join(str(item) for item in items)""",
                "difficulty": "easy",
                "impact": "high",
                "beginner_tip": "想象一下每次拼接都要把所有已有的字重新写一遍，"
                               "join()方法会先计算总长度，然后一次性创建结果字符串。",
                "advanced_tip": "对于大量字符串拼接，str.join()的时间复杂度是O(n)，"
                               "因为它预先计算所有字符串的总长度，只分配一次内存。",
                "references": ["https://docs.python.org/3/library/stdtypes.html#str.join"]
            },
            "PERF-003": {
                "title": "循环中使用append构建列表",
                "problem": "在循环中反复调用list.append()",
                "explanation": "虽然list.append()本身是O(1)操作（均摊复杂度），但列表推导式"
                             "在底层有优化，执行速度通常比显式循环+append更快。",
                "suggestion": "使用列表推导式替代循环+append",
                "before_code": """result = []
for item in items:
    if condition(item):
        result.append(transform(item))""",
                "after_code": """result = [transform(item) for item in items if condition(item)]""",
                "difficulty": "easy",
                "impact": "medium",
                "beginner_tip": "列表推导式是Python的一种简洁写法，不仅更易读，执行速度也更快。",
                "advanced_tip": "列表推导式在C层面执行循环，比Python层面的for循环快约2倍。",
                "references": ["https://docs.python.org/3/tutorial/datastructures.html#list-comprehensions"]
            },
            "PERF-004": {
                "title": "嵌套循环检测",
                "problem": "检测到多层嵌套循环，可能存在O(n²)时间复杂度",
                "explanation": "嵌套循环的时间复杂度通常是各层循环复杂度的乘积。"
                             "两层嵌套循环通常意味着O(n²)的时间复杂度，对于大数据集性能很差。",
                "suggestion": "考虑使用字典/集合查找、内置函数或库函数来优化",
                "before_code": """for i in list_a:
    for j in list_b:
        if i == j:
            # 处理匹配项""",
                "after_code": """set_b = set(list_b)
for i in list_a:
    if i in set_b:
        # 处理匹配项""",
                "difficulty": "medium",
                "impact": "high",
                "beginner_tip": "把第二个列表转换成集合后，查找操作从O(n)变成了O(1)，"
                               "总时间复杂度从O(n²)降到了O(n)。",
                "advanced_tip": "集合的查找是平均O(1)，但有哈希冲突的最坏情况是O(n)。"
                               "对于极端情况，考虑使用bisect模块在排序后的列表上进行二分查找。",
                "references": ["https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset"]
            },
            "PERF-006": {
                "title": "循环中调用re.compile()",
                "problem": "在循环中重复编译相同的正则表达式",
                "explanation": "re.compile()是一个相对昂贵的操作，因为它需要解析正则表达式模式"
                             "并构建状态机。在循环中重复编译会导致严重的性能浪费。",
                "suggestion": "将正则表达式编译移到循环外部",
                "before_code": """for text in texts:
    pattern = re.compile(r'\\d+')
    matches = pattern.findall(text)""",
                "after_code": """pattern = re.compile(r'\\d+')
for text in texts:
    matches = pattern.findall(text)""",
                "difficulty": "easy",
                "impact": "high",
                "beginner_tip": "把正则表达式编译想象成准备一台复杂的机器。"
                               "你只需要准备一次，然后可以多次使用它。",
                "advanced_tip": "re模块内部有编译缓存，但显式使用re.compile()仍然更高效，"
                               "特别是在循环中使用时。缓存大小有限，复杂模式可能被逐出。",
                "references": ["https://docs.python.org/3/library/re.html#re.compile"]
            },
            # 资源泄漏问题
            "RES-001": {
                "title": "文件句柄可能未关闭",
                "problem": "打开文件后没有确保正确关闭",
                "explanation": "文件句柄是有限的系统资源。如果程序打开了很多文件但不关闭，"
                             "最终会耗尽系统的文件描述符，导致无法打开更多文件。",
                "suggestion": "使用with语句（上下文管理器）自动管理文件",
                "before_code": """f = open('file.txt', 'r')
content = f.read()
# 可能忘记关闭，或者在异常时不会关闭
f.close()""",
                "after_code": """with open('file.txt', 'r') as f:
    content = f.read()
# with块结束时自动关闭文件""",
                "difficulty": "easy",
                "impact": "high",
                "beginner_tip": "with语句就像一个负责任的管家：你告诉它要打开文件，"
                               "它会确保用完后自动关闭，即使中间出了问题。",
                "advanced_tip": "with语句实际上调用了对象的__enter__()和__exit__()方法。"
                               "__exit__()方法即使在发生异常时也会被调用，确保资源被正确释放。",
                "references": ["https://docs.python.org/3/reference/compound_stmts.html#the-with-statement"]
            },
            # 错误问题
            "ERR-007": {
                "title": "裸except语句",
                "problem": "使用没有指定异常类型的except语句",
                "explanation": "裸except语句会捕获所有异常，包括KeyboardInterrupt（用户按Ctrl+C）"
                             "和SystemExit（程序退出）。这会使程序难以停止，并可能隐藏严重问题。",
                "suggestion": "指定要捕获的具体异常类型",
                "before_code": """try:
    risky_operation()
except:
    print('出错了')""",
                "after_code": """try:
    risky_operation()
except ValueError as e:
    print(f'值错误: {e}')
except TypeError as e:
    print(f'类型错误: {e}')""",
                "difficulty": "easy",
                "impact": "medium",
                "beginner_tip": "想象你去医院，告诉医生'我不舒服'。医生需要知道具体哪里不舒服"
                               "才能正确治疗。同样，Python需要知道具体是什么错误才能正确处理。",
                "advanced_tip": "如果你确实需要捕获所有异常（通常不推荐），应该使用except Exception:"
                               "这样至少还允许KeyboardInterrupt和SystemExit通过。",
                "references": ["https://docs.python.org/3/tutorial/errors.html#handling-exceptions"]
            },
            "ERR-009": {
                "title": "静默异常处理",
                "problem": "except块中只有pass语句",
                "explanation": "静默地忽略异常是非常危险的做法。这会隐藏程序中的bug，"
                             "使问题在很久之后才显现，或者导致数据损坏而不被察觉。",
                "suggestion": "至少记录异常信息，或重新抛出异常",
                "before_code": """try:
    important_operation()
except:
    pass  # 静默忽略所有错误""",
                "after_code": """import logging

try:
    important_operation()
except Exception as e:
    logging.error(f'操作失败: {e}')
    # 或者重新抛出
    # raise""",
                "difficulty": "easy",
                "impact": "high",
                "beginner_tip": "这就像汽车的仪表盘上有一个警告灯，但你用胶布把它贴住了。"
                               "问题仍然存在，但你再也看不到它了。",
                "advanced_tip": "在极少数情况下，静默异常处理是合理的（如清理代码中的预期错误）。"
                               "但即使如此，也应该添加注释说明为什么可以安全忽略。",
                "references": ["https://docs.python.org/3/howto/logging.html"]
            },
            "ERR-012": {
                "title": "可变默认参数",
                "problem": "函数使用列表、字典等可变对象作为默认参数",
                "explanation": "Python的函数默认参数在函数定义时计算一次，而不是每次调用时。"
                             "这意味着如果默认参数是可变对象，所有调用都会共享同一个对象。",
                "suggestion": "使用None作为默认值，然后在函数内部初始化",
                "before_code": """def func(items=[]):
    items.append(1)
    return items

# 第一次调用: [1]
# 第二次调用: [1, 1] - 问题！""",
                "after_code": """def func(items=None):
    if items is None:
        items = []
    items.append(1)
    return items

# 每次调用都返回 [1]""",
                "difficulty": "medium",
                "impact": "medium",
                "beginner_tip": "想象一下你和朋友共用一个笔记本。如果你在上面写东西，"
                               "你的朋友看到的也是你写过的内容。这就是可变默认参数的问题。",
                "advanced_tip": "这个行为的原因是Python在定义函数时创建默认参数对象，"
                               "而不是在调用时。这是Python最常见的新手陷阱之一。",
                "references": ["https://docs.python-guide.org/writing/gotchas/#mutable-default-arguments"]
            },
            # 代码质量问题
            "QUAL-003": {
                "title": "函数过长",
                "problem": "函数代码行数过多",
                "explanation": "过长的函数难以理解、测试和维护。"
                             "单一职责原则建议每个函数只做一件事，并且把它做好。",
                "suggestion": "将函数拆分为多个更小、更专注的函数",
                "before_code": """def process_data(data):
    # 50行代码：验证数据
    # 50行代码：转换数据
    # 50行代码：保存数据
    # 50行代码：发送通知""",
                "after_code": """def validate_data(data):
    # 验证数据

def transform_data(data):
    # 转换数据

def save_data(data):
    # 保存数据

def send_notification(data):
    # 发送通知

def process_data(data):
    validate_data(data)
    transformed = transform_data(data)
    save_data(transformed)
    send_notification(transformed)""",
                "difficulty": "medium",
                "impact": "medium",
                "beginner_tip": "想象你在写一篇文章。如果一个段落有1000字，"
                               "读者很难理解。把它分成几个短段落会更容易阅读。函数也是一样。",
                "advanced_tip": "一个好的经验法则是：如果一个函数需要滚动才能看完，"
                               "或者你需要用'和'来描述它的功能，那它可能就太长了。",
                "references": ["https://en.wikipedia.org/wiki/Single-responsibility_principle"]
            },
            "QUAL-005": {
                "title": "嵌套过深",
                "problem": "代码嵌套层次过多",
                "explanation": "过深的嵌套使代码难以阅读和理解。"
                             "人的大脑一次只能处理有限的嵌套层次。",
                "suggestion": "使用早期返回、提取方法或重构条件表达式",
                "before_code": """def process_user(user):
    if user is not None:
        if user.is_active:
            if user.has_permission:
                # 处理用户
            else:
                raise PermissionError()
        else:
            raise InactiveUserError()
    else:
        raise ValueError('用户不能为空')""",
                "after_code": """def process_user(user):
    if user is None:
        raise ValueError('用户不能为空')
    
    if not user.is_active:
        raise InactiveUserError()
    
    if not user.has_permission:
        raise PermissionError()
    
    # 处理用户""",
                "difficulty": "medium",
                "impact": "medium",
                "beginner_tip": "早期返回就像在门口检查证件。如果证件不对，"
                               "立即告诉访客离开，而不是让他们进入多个房间后再拒绝。",
                "advanced_tip": "这种模式称为'卫语句'(Guard Clauses)。"
                               "它可以降低圈复杂度，使代码的正常流程更加清晰。",
                "references": ["https://refactoring.com/catalog/replaceNestedConditionalWithGuardClauses.html"]
            }
        }
    
    def generate_suggestion(self, issue: CodeIssue) -> Optional[OptimizationSuggestion]:
        """为单个问题生成优化建议
        
        Args:
            issue: 问题实例
        
        Returns:
            优化建议，如果没有对应模板返回None
        """
        template = self.suggestion_templates.get(issue.issue_id)
        
        if template is None:
            # 使用问题中的信息生成通用建议
            return self._generate_generic_suggestion(issue)
        
        # 创建建议实例
        suggestion = OptimizationSuggestion(
            issue_id=issue.issue_id,
            category=issue.category,
            priority=issue.severity,
            title=template["title"],
            problem=template["problem"],
            explanation=template["explanation"],
            suggestion=template["suggestion"],
            before_code=issue.code_snippet or template["before_code"],
            after_code=issue.optimized_code or template["after_code"],
            difficulty=template["difficulty"],
            impact=template["impact"],
            beginner_tip=template.get("beginner_tip") if self.beginner_friendly else None,
            advanced_tip=template.get("advanced_tip"),
            references=template.get("references", [])
        )
        
        return suggestion
    
    def _generate_generic_suggestion(self, issue: CodeIssue) -> OptimizationSuggestion:
        """生成通用建议（当没有专用模板时）
        
        Args:
            issue: 问题实例
        
        Returns:
            通用优化建议
        """
        # 根据类别和严重程度确定影响和难度
        impact_map = {
            "critical": "high",
            "high": "high",
            "medium": "medium",
            "low": "low"
        }
        
        difficulty_map = {
            "critical": "hard",
            "high": "medium",
            "medium": "medium",
            "low": "easy"
        }
        
        category_titles = {
            "performance": "性能优化建议",
            "resource_leak": "资源管理建议",
            "error": "错误修复建议",
            "code_quality": "代码质量改进建议"
        }
        
        return OptimizationSuggestion(
            issue_id=issue.issue_id,
            category=issue.category,
            priority=issue.severity,
            title=category_titles.get(issue.category, "优化建议"),
            problem=issue.message,
            explanation=issue.explanation,
            suggestion=issue.suggestion,
            before_code=issue.code_snippet or "",
            after_code=issue.optimized_code or "",
            difficulty=difficulty_map.get(issue.severity, "medium"),
            impact=impact_map.get(issue.severity, "medium"),
            beginner_tip=issue.explanation if self.beginner_friendly else None,
            advanced_tip=None,
            references=[]
        )
    
    def generate_all_suggestions(self, result: AnalysisResult) -> List[OptimizationSuggestion]:
        """为分析结果中的所有问题生成建议
        
        Args:
            result: 分析结果
        
        Returns:
            优化建议列表
        """
        suggestions = []
        
        # 收集所有问题
        all_issues = []
        for category_issues in result.issues_by_category.values():
            all_issues.extend(category_issues)
        
        # 按严重程度排序
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        all_issues.sort(key=lambda x: severity_order.get(x.severity, 4))
        
        # 为每个问题生成建议
        for issue in all_issues:
            suggestion = self.generate_suggestion(issue)
            if suggestion:
                suggestions.append(suggestion)
        
        return suggestions
    
    def get_summary(self, suggestions: List[OptimizationSuggestion]) -> Dict[str, Any]:
        """获取建议摘要
        
        Args:
            suggestions: 建议列表
        
        Returns:
            摘要信息
        """
        summary = {
            "total_suggestions": len(suggestions),
            "by_category": {},
            "by_priority": {},
            "by_difficulty": {},
            "impact_estimate": {}
        }
        
        for suggestion in suggestions:
            # 按类别统计
            category = suggestion.category
            if category not in summary["by_category"]:
                summary["by_category"][category] = 0
            summary["by_category"][category] += 1
            
            # 按优先级统计
            priority = suggestion.priority
            if priority not in summary["by_priority"]:
                summary["by_priority"][priority] = 0
            summary["by_priority"][priority] += 1
            
            # 按难度统计
            difficulty = suggestion.difficulty
            if difficulty not in summary["by_difficulty"]:
                summary["by_difficulty"][difficulty] = 0
            summary["by_difficulty"][difficulty] += 1
        
        # 估计影响
        impact_scores = {"low": 1, "medium": 3, "high": 5}
        total_impact = sum(
            impact_scores.get(s.impact, 1) for s in suggestions
        )
        summary["impact_estimate"] = {
            "total_score": total_impact,
            "description": self._describe_impact(total_impact, len(suggestions))
        }
        
        return summary
    
    def _describe_impact(self, total_score: int, count: int) -> str:
        """描述影响程度"""
        if count == 0:
            return "没有发现需要优化的问题"
        
        avg_score = total_score / count
        
        if avg_score >= 4.0:
            return "优化后预计会有显著的性能提升和代码质量改善"
        elif avg_score >= 2.5:
            return "优化后预计会有中等程度的改善"
        else:
            return "这些是轻微的改进建议，对整体性能影响较小"


class CodeOptimizer:
    """代码优化器主类
    
    整合建议生成功能，提供便捷的优化接口。
    """
    
    def __init__(self, config: Config = None):
        """初始化代码优化器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
        self.suggestion_generator = SuggestionGenerator(self.config)
    
    def optimize(self, result: AnalysisResult) -> Dict[str, Any]:
        """分析结果生成优化方案
        
        Args:
            result: 分析结果
        
        Returns:
            包含建议和摘要的优化方案
        """
        suggestions = self.suggestion_generator.generate_all_suggestions(result)
        summary = self.suggestion_generator.get_summary(suggestions)
        
        return {
            "file_path": result.file_path,
            "summary": summary,
            "suggestions": [s.to_dict() for s in suggestions],
            "statistics": result.statistics
        }
    
    def quick_optimize(self, result: AnalysisResult) -> List[Dict[str, Any]]:
        """快速获取关键优化建议
        
        Args:
            result: 分析结果
        
        Returns:
            关键建议列表（按优先级排序）
        """
        suggestions = self.suggestion_generator.generate_all_suggestions(result)
        
        # 只返回高优先级的建议
        high_priority = [s for s in suggestions if s.priority in ["critical", "high"]]
        
        return [s.to_dict() for s in high_priority]
    
    def get_beginner_guide(self, result: AnalysisResult) -> List[Dict[str, Any]]:
        """获取初学者友好的优化指南
        
        Args:
            result: 分析结果
        
        Returns:
            适合初学者的建议列表
        """
        suggestions = self.suggestion_generator.generate_all_suggestions(result)
        
        # 按难度过滤，只保留简单的
        easy_suggestions = [s for s in suggestions if s.difficulty == "easy"]
        
        guide = []
        for s in easy_suggestions:
            guide.append({
                "title": s.title,
                "problem": s.problem,
                "beginner_tip": s.beginner_tip or s.explanation,
                "before": s.before_code,
                "after": s.after_code
            })
        
        return guide
    
    def get_advanced_insights(self, result: AnalysisResult) -> List[Dict[str, Any]]:
        """获取专业开发者的高级见解
        
        Args:
            result: 分析结果
        
        Returns:
            高级建议列表
        """
        suggestions = self.suggestion_generator.generate_all_suggestions(result)
        
        insights = []
        for s in suggestions:
            if s.advanced_tip or s.impact in ["high", "medium"]:
                insights.append({
                    "title": s.title,
                    "impact": s.impact,
                    "advanced_tip": s.advanced_tip,
                    "references": s.references,
                    "before": s.before_code,
                    "after": s.after_code
                })
        
        return insights
