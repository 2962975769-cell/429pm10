"""
代码模式识别器
==============

识别Python代码中的常见模式和反模式。
使用轻量级的统计方法和规则引擎。
"""

import ast
import re
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from collections import defaultdict, Counter

from code_optimizer.config import Config, get_config
from code_optimizer.utils import CodeIssue


@dataclass
class CodePattern:
    """代码模式数据类"""
    pattern_id: str
    name: str
    category: str  # performance, readability, maintainability, security
    description: str
    severity: str  # low, medium, high, critical
    is_antipattern: bool  # 是否是反模式
    examples: List[str] = field(default_factory=list)
    solutions: List[str] = field(default_factory=list)
    confidence: float = 1.0


class PatternRecognizer:
    """代码模式识别器"""
    
    def __init__(self, config: Config = None):
        """初始化模式识别器
        
        Args:
            config: 配置实例
        """
        self.config = config or get_config()
        self._initialize_patterns()
    
    def _initialize_patterns(self):
        """初始化已知模式库"""
        # 性能相关的反模式
        self.performance_antipatterns = {
            "loop_string_concat": CodePattern(
                pattern_id="PAT-PERF-001",
                name="循环中的字符串拼接",
                category="performance",
                description="在循环中使用+=拼接字符串",
                severity="high",
                is_antipattern=True,
                examples=[
                    """result = ""
for item in items:
    result += str(item)""",
                ],
                solutions=[
                    "使用str.join(): result = ''.join(str(item) for item in items)"
                ],
                confidence=0.9
            ),
            "nested_loops_3plus": CodePattern(
                pattern_id="PAT-PERF-002",
                name="三层或更多嵌套循环",
                category="performance",
                description="检测到三层或更多层的嵌套循环",
                severity="high",
                is_antipattern=True,
                examples=[
                    """for i in range(n):
    for j in range(n):
        for k in range(n):
            # O(n^3) 复杂度""",
                ],
                solutions=[
                    "考虑使用字典/集合优化查找",
                    "使用numpy等库进行向量化操作",
                    "重构算法降低时间复杂度"
                ],
                confidence=0.85
            ),
            "global_in_loop": CodePattern(
                pattern_id="PAT-PERF-003",
                name="循环中访问全局变量",
                category="performance",
                description="在循环中频繁访问全局变量",
                severity="low",
                is_antipattern=True,
                examples=[
                    """count = 0
def process(items):
    for item in items:
        global count
        count += 1""",
                ],
                solutions=[
                    "将全局变量赋值给局部变量",
                    "使用类和实例变量替代全局变量"
                ],
                confidence=0.7
            ),
            "list_comprehension_as_generator": CodePattern(
                pattern_id="PAT-PERF-004",
                name="不必要的列表推导式",
                category="performance",
                description="在只需要迭代时使用列表推导式",
                severity="low",
                is_antipattern=True,
                examples=[
                    """for x in [i*2 for i in range(1000)]:
    process(x)""",
                ],
                solutions=[
                    "使用生成器表达式: for x in (i*2 for i in range(1000))",
                    "直接迭代可迭代对象"
                ],
                confidence=0.8
            )
        }
        
        # 可读性相关的模式
        self.readability_patterns = {
            "guard_clauses": CodePattern(
                pattern_id="PAT-READ-001",
                name="卫语句模式",
                category="readability",
                description="使用早期返回替代嵌套条件",
                severity="low",
                is_antipattern=False,
                examples=[
                    """def process(user):
    if user is None:
        return
    if not user.active:
        return
    # 处理用户""",
                ],
                solutions=[],
                confidence=0.9
            ),
            "list_comprehension": CodePattern(
                pattern_id="PAT-READ-002",
                name="列表推导式",
                category="readability",
                description="使用列表推导式替代循环+append",
                severity="low",
                is_antipattern=False,
                examples=[
                    """result = [x*2 for x in items if x > 0]""",
                ],
                solutions=[],
                confidence=0.95
            )
        }
        
        # 可维护性相关的反模式
        self.maintainability_antipatterns = {
            "god_function": CodePattern(
                pattern_id="PAT-MAINT-001",
                name="上帝函数",
                category="maintainability",
                description="一个函数做太多事情",
                severity="medium",
                is_antipattern=True,
                examples=[
                    """def process_everything(data):
    # 验证数据（50行）
    # 转换数据（50行）
    # 保存数据（50行）
    # 发送通知（50行）""",
                ],
                solutions=[
                    "按职责拆分为多个函数",
                    "使用单一职责原则"
                ],
                confidence=0.75
            ),
            "magic_numbers": CodePattern(
                pattern_id="PAT-MAINT-002",
                name="魔法数字",
                category="maintainability",
                description="代码中直接使用未解释的数字常量",
                severity="low",
                is_antipattern=True,
                examples=[
                    """if status == 404:
    print('未找到')

timeout = 30""",
                ],
                solutions=[
                    "使用命名常量: NOT_FOUND = 404",
                    "使用枚举类型"
                ],
                confidence=0.8
            ),
            "deep_nesting": CodePattern(
                pattern_id="PAT-MAINT-003",
                name="深层嵌套",
                category="maintainability",
                description="代码嵌套层次过深",
                severity="medium",
                is_antipattern=True,
                examples=[
                    """if condition1:
    if condition2:
        if condition3:
            if condition4:
                # 处理逻辑""",
                ],
                solutions=[
                    "使用卫语句早期返回",
                    "提取方法简化嵌套",
                    "使用多态替代条件"
                ],
                confidence=0.85
            )
        }
        
        # 安全相关的反模式
        self.security_antipatterns = {
            "string_format_sql": CodePattern(
                pattern_id="PAT-SEC-001",
                name="字符串格式化SQL",
                category="security",
                description="使用字符串格式化构建SQL查询",
                severity="critical",
                is_antipattern=True,
                examples=[
                    """query = f"SELECT * FROM users WHERE id = {user_id}"
cursor.execute(query)""",
                ],
                solutions=[
                    "使用参数化查询: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))",
                    "使用ORM框架"
                ],
                confidence=0.9
            ),
            "bare_except": CodePattern(
                pattern_id="PAT-SEC-002",
                name="裸except语句",
                category="security",
                description="使用没有指定异常类型的except",
                severity="high",
                is_antipattern=True,
                examples=[
                    """try:
    risky_operation()
except:
    pass""",
                ],
                solutions=[
                    "指定具体的异常类型",
                    "至少使用except Exception:"
                ],
                confidence=0.95
            ),
            "eval_usage": CodePattern(
                pattern_id="PAT-SEC-003",
                name="使用eval()",
                category="security",
                description="使用eval()执行动态代码",
                severity="critical",
                is_antipattern=True,
                examples=[
                    """result = eval(user_input)""",
                ],
                solutions=[
                    "使用ast.literal_eval()处理安全的字面量",
                    "使用json.loads()处理JSON数据",
                    "重新设计避免动态代码执行"
                ],
                confidence=0.95
            )
        }
    
    def recognize(self, tree: ast.AST, code: str) -> List[Dict[str, Any]]:
        """识别代码中的模式
        
        Args:
            tree: AST根节点
            code: 源代码字符串
        
        Returns:
            识别到的模式列表
        """
        recognized_patterns = []
        
        # 检测性能反模式
        perf_patterns = self._detect_performance_patterns(tree, code)
        recognized_patterns.extend(perf_patterns)
        
        # 检测可读性模式
        read_patterns = self._detect_readability_patterns(tree, code)
        recognized_patterns.extend(read_patterns)
        
        # 检测可维护性反模式
        maint_patterns = self._detect_maintainability_patterns(tree, code)
        recognized_patterns.extend(maint_patterns)
        
        # 检测安全反模式
        sec_patterns = self._detect_security_patterns(tree, code)
        recognized_patterns.extend(sec_patterns)
        
        # 计算模式统计
        pattern_stats = self._calculate_pattern_stats(recognized_patterns)
        
        return {
            "patterns": recognized_patterns,
            "statistics": pattern_stats
        }
    
    def _detect_performance_patterns(self, tree: ast.AST, code: str) -> List[Dict[str, Any]]:
        """检测性能相关模式"""
        patterns = []
        
        # 检测循环中的字符串拼接
        if self._has_loop_string_concat(tree):
            pattern = self.performance_antipatterns["loop_string_concat"]
            patterns.append(self._pattern_to_dict(pattern, "detected"))
        
        # 检测三层或更多嵌套循环
        nesting_depth = self._calculate_max_nesting(tree)
        if nesting_depth >= 3:
            pattern = self.performance_antipatterns["nested_loops_3plus"]
            patterns.append(self._pattern_to_dict(
                pattern, 
                f"检测到{nesting_depth}层嵌套"
            ))
        
        # 检测循环中访问全局变量
        if self._has_global_in_loop(tree):
            pattern = self.performance_antipatterns["global_in_loop"]
            patterns.append(self._pattern_to_dict(pattern, "detected"))
        
        # 检测不必要的列表推导式
        if self._has_unnecessary_list_comp(tree):
            pattern = self.performance_antipatterns["list_comprehension_as_generator"]
            patterns.append(self._pattern_to_dict(pattern, "detected"))
        
        return patterns
    
    def _detect_readability_patterns(self, tree: ast.AST, code: str) -> List[Dict[str, Any]]:
        """检测可读性相关模式"""
        patterns = []
        
        # 检测卫语句模式
        guard_count = self._count_guard_clauses(tree)
        if guard_count > 0:
            pattern = self.readability_patterns["guard_clauses"]
            patterns.append(self._pattern_to_dict(
                pattern, 
                f"发现{guard_count}个卫语句"
            ))
        
        # 检测列表推导式
        list_comp_count = self._count_list_comprehensions(tree)
        if list_comp_count > 0:
            pattern = self.readability_patterns["list_comprehension"]
            patterns.append(self._pattern_to_dict(
                pattern, 
                f"发现{list_comp_count}个列表推导式"
            ))
        
        return patterns
    
    def _detect_maintainability_patterns(self, tree: ast.AST, code: str) -> List[Dict[str, Any]]:
        """检测可维护性相关模式"""
        patterns = []
        
        # 检测上帝函数（过长函数）
        long_functions = self._find_long_functions(tree)
        if long_functions:
            pattern = self.maintainability_antipatterns["god_function"]
            for func_name, line_count in long_functions.items():
                patterns.append(self._pattern_to_dict(
                    pattern, 
                    f"函数 '{func_name}' 有{line_count}行"
                ))
        
        # 检测魔法数字
        magic_numbers = self._find_magic_numbers(tree, code)
        if magic_numbers:
            pattern = self.maintainability_antipatterns["magic_numbers"]
            patterns.append(self._pattern_to_dict(
                pattern, 
                f"发现{len(magic_numbers)}个潜在魔法数字"
            ))
        
        # 检测深层嵌套
        nesting_depth = self._calculate_max_nesting(tree)
        if nesting_depth >= 4:
            pattern = self.maintainability_antipatterns["deep_nesting"]
            patterns.append(self._pattern_to_dict(
                pattern, 
                f"最大嵌套深度为{nesting_depth}"
            ))
        
        return patterns
    
    def _detect_security_patterns(self, tree: ast.AST, code: str) -> List[Dict[str, Any]]:
        """检测安全相关模式"""
        patterns = []
        
        # 检测字符串格式化SQL
        if self._has_string_format_sql(code):
            pattern = self.security_antipatterns["string_format_sql"]
            patterns.append(self._pattern_to_dict(pattern, "detected"))
        
        # 检测裸except
        if self._has_bare_except(tree):
            pattern = self.security_antipatterns["bare_except"]
            patterns.append(self._pattern_to_dict(pattern, "detected"))
        
        # 检测eval使用
        if self._has_eval_usage(tree):
            pattern = self.security_antipatterns["eval_usage"]
            patterns.append(self._pattern_to_dict(pattern, "detected"))
        
        return patterns
    
    def _has_loop_string_concat(self, tree: ast.AST) -> bool:
        """检测循环中的字符串拼接"""
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.AugAssign):
                        if isinstance(body_node.op, ast.Add):
                            return True
        return False
    
    def _calculate_max_nesting(self, tree: ast.AST) -> int:
        """计算最大嵌套深度"""
        max_depth = 0
        
        def traverse(node, depth=0):
            nonlocal max_depth
            
            nesting_nodes = (ast.If, ast.For, ast.While, ast.Try, 
                           ast.With, ast.AsyncWith, ast.AsyncFor)
            
            if isinstance(node, nesting_nodes):
                depth += 1
                max_depth = max(max_depth, depth)
            
            for child in ast.iter_child_nodes(node):
                if isinstance(node, nesting_nodes):
                    traverse(child, depth)
                else:
                    traverse(child, depth)
        
        traverse(tree)
        return max_depth
    
    def _has_global_in_loop(self, tree: ast.AST) -> bool:
        """检测循环中访问全局变量"""
        global_vars = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Global):
                global_vars.update(node.names)
        
        if not global_vars:
            return False
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.Name):
                        if body_node.id in global_vars:
                            return True
        
        return False
    
    def _has_unnecessary_list_comp(self, tree: ast.AST) -> bool:
        """检测不必要的列表推导式"""
        for node in ast.walk(tree):
            if isinstance(node, ast.For):
                if isinstance(node.iter, ast.ListComp):
                    return True
            elif isinstance(node, ast.comprehension):
                if isinstance(node.iter, ast.ListComp):
                    return True
        return False
    
    def _count_guard_clauses(self, tree: ast.AST) -> int:
        """计数卫语句"""
        count = 0
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 检查函数开头的条件返回
                for i, stmt in enumerate(node.body):
                    if isinstance(stmt, ast.If):
                        # 检查if块是否只有return/raise
                        if len(stmt.body) == 1:
                            if isinstance(stmt.body[0], (ast.Return, ast.Raise)):
                                count += 1
        
        return count
    
    def _count_list_comprehensions(self, tree: ast.AST) -> int:
        """计数列表推导式"""
        count = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.ListComp):
                count += 1
        return count
    
    def _find_long_functions(self, tree: ast.AST) -> Dict[str, int]:
        """查找过长函数"""
        long_funcs = {}
        max_lines = self.config.max_function_lines
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                end_line = node.end_lineno if hasattr(node, 'end_lineno') else node.lineno
                line_count = end_line - node.lineno + 1
                
                if line_count > max_lines:
                    long_funcs[node.name] = line_count
        
        return long_funcs
    
    def _find_magic_numbers(self, tree: ast.AST, code: str) -> List[Tuple[int, Any]]:
        """查找魔法数字"""
        magic_numbers = []
        
        # 常见的非魔法数字
        safe_numbers = {0, 1, 2, -1, 10, 100, 1000}
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant):
                value = node.value
                if isinstance(value, (int, float)):
                    if value not in safe_numbers:
                        # 检查是否在赋值给常量（全大写变量）
                        parent = self._find_parent_assignment(tree, node)
                        if parent:
                            if isinstance(parent.targets[0], ast.Name):
                                var_name = parent.targets[0].id
                                if var_name.isupper():
                                    continue  # 跳过命名常量
                        
                        magic_numbers.append((node.lineno, value))
        
        return magic_numbers
    
    def _find_parent_assignment(self, tree: ast.AST, target_node: ast.AST) -> Optional[ast.Assign]:
        """查找目标节点的父赋值节点"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                if target_node in ast.walk(node.value):
                    return node
        return None
    
    def _has_string_format_sql(self, code: str) -> bool:
        """检测字符串格式化SQL"""
        # 简化检测：查找常见的SQL关键字和字符串格式化
        sql_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'FROM', 'WHERE']
        format_patterns = [
            r'f["\'].*\{.*\}.*["\']',  # f-string
            r'%s|%d|%f',                # %格式化
            r'\.format\s*\(',            # .format()
        ]
        
        code_upper = code.upper()
        has_sql = any(kw in code_upper for kw in sql_keywords)
        
        if has_sql:
            for pattern in format_patterns:
                if re.search(pattern, code):
                    return True
        
        return False
    
    def _has_bare_except(self, tree: ast.AST) -> bool:
        """检测裸except"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Try):
                for handler in node.handlers:
                    if handler.type is None:
                        return True
        return False
    
    def _has_eval_usage(self, tree: ast.AST) -> bool:
        """检测eval使用"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id == 'eval':
                        return True
        return False
    
    def _pattern_to_dict(self, pattern: CodePattern, context: str) -> Dict[str, Any]:
        """将模式转换为字典"""
        return {
            "pattern_id": pattern.pattern_id,
            "name": pattern.name,
            "category": pattern.category,
            "description": pattern.description,
            "severity": pattern.severity,
            "is_antipattern": pattern.is_antipattern,
            "context": context,
            "confidence": pattern.confidence,
            "examples": pattern.examples,
            "solutions": pattern.solutions
        }
    
    def _calculate_pattern_stats(self, patterns: List[Dict]) -> Dict[str, Any]:
        """计算模式统计"""
        stats = {
            "total_patterns": len(patterns),
            "by_category": defaultdict(int),
            "by_severity": defaultdict(int),
            "antipattern_count": 0,
            "good_pattern_count": 0
        }
        
        for pattern in patterns:
            stats["by_category"][pattern["category"]] += 1
            stats["by_severity"][pattern["severity"]] += 1
            
            if pattern["is_antipattern"]:
                stats["antipattern_count"] += 1
            else:
                stats["good_pattern_count"] += 1
        
        # 转换为普通字典
        stats["by_category"] = dict(stats["by_category"])
        stats["by_severity"] = dict(stats["by_severity"])
        
        return stats
    
    def get_pattern_analysis(self, tree: ast.AST, code: str) -> Dict[str, Any]:
        """获取完整的模式分析
        
        Args:
            tree: AST根节点
            code: 源代码
        
        Returns:
            模式分析结果
        """
        result = self.recognize(tree, code)
        
        # 添加质量评分
        score = self._calculate_quality_score(result)
        result["quality_score"] = score
        
        return result
    
    def _calculate_quality_score(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """计算质量评分"""
        stats = result.get("statistics", {})
        patterns = result.get("patterns", [])
        
        # 基础分
        base_score = 100
        
        # 反模式扣分
        severity_penalty = {
            "critical": 20,
            "high": 10,
            "medium": 5,
            "low": 2
        }
        
        total_penalty = 0
        for pattern in patterns:
            if pattern["is_antipattern"]:
                penalty = severity_penalty.get(pattern["severity"], 5)
                total_penalty += penalty * pattern.get("confidence", 1.0)
        
        final_score = max(0, base_score - total_penalty)
        
        # 确定评级
        if final_score >= 90:
            grade = "A"
            description = "优秀 - 代码质量很高"
        elif final_score >= 75:
            grade = "B"
            description = "良好 - 有少量可改进之处"
        elif final_score >= 60:
            grade = "C"
            description = "一般 - 建议进行优化"
        elif final_score >= 40:
            grade = "D"
            description = "较差 - 需要显著改进"
        else:
            grade = "F"
            description = "很差 - 存在严重问题"
        
        return {
            "score": round(final_score, 1),
            "grade": grade,
            "description": description,
            "base_score": base_score,
            "total_penalty": round(total_penalty, 1)
        }
