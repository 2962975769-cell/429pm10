"""
性能瓶颈检测器
==============

检测Python代码中的性能问题，包括：
- 低效循环模式
- 字符串拼接低效
- 嵌套循环（高时间复杂度）
- 循环中的昂贵操作
- 全局变量频繁访问
- 可以使用内置函数优化的情况
- 不必要的列表创建
"""

import ast
import re
from typing import List, Dict, Any, Optional, Tuple, Set

from code_optimizer.analyzer.static_analyzer import BaseDetector
from code_optimizer.config import Config, get_config
from code_optimizer.utils import CodeIssue


class PerformanceDetector(BaseDetector):
    """性能瓶颈检测器"""
    
    def __init__(self, config: Config = None):
        super().__init__(config)
        
        # 检测规则配置
        self.enable_loop_optimization = self.config.detection_rules.enable_loop_optimization
        self.enable_memory_optimization = self.config.detection_rules.enable_memory_optimization
        self.enable_algorithm_analysis = self.config.detection_rules.enable_algorithm_analysis
        
        # 低效模式模式
        self.inefficient_patterns = {
            "string_concat_plus": {
                "description": "使用+进行字符串拼接",
                "severity": "medium",
                "explanation": "在Python中，字符串是不可变的。每次使用+拼接字符串时，"
                            "都会创建一个新的字符串对象。当在循环中大量使用+拼接时，"
                            "会导致大量的内存分配和复制操作，严重影响性能。",
                "suggestion": "使用str.join()方法或f-string进行字符串拼接。"
            },
            "loop_append_list": {
                "description": "循环中使用append构建列表",
                "severity": "low",
                "explanation": "虽然append本身是O(1)操作，但在循环中重复调用append "
                            "不如列表推导式高效。列表推导式在底层有优化，执行速度更快。",
                "suggestion": "考虑使用列表推导式或生成器表达式替代循环append。"
            },
            "nested_loops": {
                "description": "嵌套循环（可能的高时间复杂度）",
                "severity": "medium",
                "explanation": "嵌套循环通常意味着O(n²)或更高的时间复杂度。"
                            "当处理大量数据时，这会导致性能急剧下降。",
                "suggestion": "考虑优化算法，使用字典/集合查找、内置函数或库函数替代嵌套循环。"
            },
            "global_in_loop": {
                "description": "循环中访问全局变量",
                "severity": "low",
                "explanation": "访问全局变量比访问局部变量慢，因为Python需要在全局命名空间中查找。"
                            "在循环中频繁访问全局变量会累积性能开销。",
                "suggestion": "将全局变量赋值给局部变量，或重构代码减少全局变量的使用。"
            },
            "regex_compile_in_loop": {
                "description": "循环中编译正则表达式",
                "severity": "high",
                "explanation": "re.compile()是一个相对昂贵的操作。在循环中重复编译相同的正则表达式"
                            "会导致严重的性能浪费。",
                "suggestion": "将正则表达式编译移到循环外部，或使用re模块的缓存版本。"
            },
            "sum_with_loop": {
                "description": "手动累加而不是使用sum()",
                "severity": "low",
                "explanation": "Python内置的sum()函数是用C实现的，比纯Python的累加循环快得多。",
                "suggestion": "使用内置的sum()函数进行数值累加。"
            },
            "unnecessary_list": {
                "description": "不必要的列表创建",
                "severity": "low",
                "explanation": "当只需要迭代时，创建完整的列表会浪费内存。"
                            "特别是对于大数据集，这可能导致内存不足。",
                "suggestion": "考虑使用生成器表达式或迭代器替代列表推导式。"
            },
            "attribute_lookup_in_loop": {
                "description": "循环中重复的属性查找",
                "severity": "low",
                "explanation": "每次访问对象属性都需要进行查找操作。在循环中重复访问"
                            "相同属性会累积性能开销。",
                "suggestion": "在循环外部将属性赋值给局部变量。"
            },
            "function_def_in_loop": {
                "description": "循环中定义函数",
                "severity": "medium",
                "explanation": "在循环中定义函数意味着每次迭代都要创建新的函数对象，"
                            "这是不必要的开销。",
                "suggestion": "将函数定义移到循环外部，或使用闭包。"
            },
            "inefficient_import": {
                "description": "函数内部导入模块",
                "severity": "low",
                "explanation": "虽然Python会缓存导入的模块，但在函数内部导入仍然有轻微的开销，"
                            "特别是当函数被频繁调用时。",
                "suggestion": "将导入语句移到模块顶部。"
            }
        }
    
    def _detect_impl(self, tree: ast.AST, code: str, file_path: str):
        """执行性能检测"""
        # 检测各种性能问题
        self._detect_string_concat(tree, code, file_path)
        self._detect_loop_append(tree, code, file_path)
        self._detect_nested_loops(tree, code, file_path)
        self._detect_global_in_loop(tree, code, file_path)
        self._detect_regex_compile_in_loop(tree, code, file_path)
        self._detect_sum_with_loop(tree, code, file_path)
        self._detect_unnecessary_list(tree, code, file_path)
        self._detect_attribute_lookup_in_loop(tree, code, file_path)
        self._detect_function_def_in_loop(tree, code, file_path)
        self._detect_inefficient_import(tree, code, file_path)
        
        # 如果启用了算法分析，检测更复杂的模式
        if self.enable_algorithm_analysis:
            self._detect_algorithm_issues(tree, code, file_path)
    
    def _get_code_snippet(self, code: str, line_number: int, context: int = 2) -> str:
        """获取代码片段"""
        lines = code.split('\n')
        start = max(0, line_number - context - 1)
        end = min(len(lines), line_number + context)
        
        snippet_lines = []
        for i in range(start, end):
            line_num = i + 1
            marker = ">>>" if line_num == line_number else "   "
            snippet_lines.append(f"{marker} {line_num:4d}: {lines[i]}")
        
        return '\n'.join(snippet_lines)
    
    def _detect_string_concat(self, tree: ast.AST, code: str, file_path: str):
        """检测字符串拼接低效问题"""
        # 检测循环中的字符串+=操作
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                # 检查循环体中的字符串拼接
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.AugAssign):
                        # 检测 += 操作
                        if isinstance(body_node.op, ast.Add):
                            # 检查是否是字符串拼接
                            # 这里我们检查目标是否在循环外定义
                            pattern = self.inefficient_patterns["string_concat_plus"]
                            
                            self.add_issue(
                                issue_id="PERF-001",
                                category="performance",
                                severity=pattern["severity"],
                                line_number=body_node.lineno,
                                column=body_node.col_offset,
                                message="循环中使用+=进行字符串拼接",
                                explanation=pattern["explanation"],
                                suggestion=pattern["suggestion"],
                                code_snippet=self._get_code_snippet(code, body_node.lineno),
                                optimized_code="使用str.join(): result = ''.join(items)",
                                file_path=file_path
                            )
        
        # 检测多个+拼接字符串
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp):
                if isinstance(node.op, ast.Add):
                    # 检查是否有连续的+操作
                    left = node.left
                    right = node.right
                    
                    # 检查是否涉及字符串字面量
                    has_string = False
                    if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                        has_string = True
                    if isinstance(node.right, ast.Constant) and isinstance(node.right.value, str):
                        has_string = True
                    
                    if has_string:
                        pattern = self.inefficient_patterns["string_concat_plus"]
                        
                        self.add_issue(
                            issue_id="PERF-002",
                            category="performance",
                            severity="low",
                            line_number=node.lineno,
                            column=node.col_offset,
                            message="使用+进行多个字符串拼接",
                            explanation=pattern["explanation"],
                            suggestion="考虑使用f-string或str.format()替代。",
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            file_path=file_path
                        )
    
    def _detect_loop_append(self, tree: ast.AST, code: str, file_path: str):
        """检测循环中使用append构建列表"""
        # 检测模式: for ...: list.append(...)
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                # 检查循环体中的append调用
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.Expr):
                        if isinstance(body_node.value, ast.Call):
                            call = body_node.value
                            if isinstance(call.func, ast.Attribute):
                                if call.func.attr == 'append':
                                    # 检测到append调用
                                    pattern = self.inefficient_patterns["loop_append_list"]
                                    
                                    self.add_issue(
                                        issue_id="PERF-003",
                                        category="performance",
                                        severity=pattern["severity"],
                                        line_number=call.lineno,
                                        column=call.col_offset,
                                        message="循环中使用append构建列表",
                                        explanation=pattern["explanation"],
                                        suggestion=pattern["suggestion"],
                                        code_snippet=self._get_code_snippet(code, call.lineno),
                                        optimized_code="使用列表推导式: result = [x for x in items]",
                                        file_path=file_path
                                    )
    
    def _detect_nested_loops(self, tree: ast.AST, code: str, file_path: str):
        """检测嵌套循环"""
        def find_nested_loops(node, depth=0, parent_loops=None):
            if parent_loops is None:
                parent_loops = []
            
            if isinstance(node, (ast.For, ast.While)):
                # 这是一个循环
                if depth >= 1:
                    # 嵌套循环
                    loop_type = "for" if isinstance(node, ast.For) else "while"
                    pattern = self.inefficient_patterns["nested_loops"]
                    
                    self.add_issue(
                        issue_id="PERF-004",
                        category="performance",
                        severity=pattern["severity"],
                        line_number=node.lineno,
                        column=node.col_offset,
                        message=f"检测到{depth+1}层嵌套{loop_type}循环",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, node.lineno),
                        file_path=file_path
                    )
                
                # 继续检查子节点，深度+1
                for child in ast.iter_child_nodes(node):
                    find_nested_loops(child, depth + 1, parent_loops + [node])
            else:
                # 非循环节点，继续检查
                for child in ast.iter_child_nodes(node):
                    find_nested_loops(child, depth, parent_loops)
        
        find_nested_loops(tree)
    
    def _detect_global_in_loop(self, tree: ast.AST, code: str, file_path: str):
        """检测循环中访问全局变量"""
        # 首先收集所有全局声明
        global_vars = set()
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Global):
                global_vars.update(node.names)
            elif isinstance(node, ast.Nonlocal):
                global_vars.update(node.names)
        
        # 检测循环中的全局变量访问
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.Name):
                        if body_node.id in global_vars:
                            # 检查这是读取还是写入
                            # 这里简化处理，所有全局变量访问都标记
                            pattern = self.inefficient_patterns["global_in_loop"]
                            
                            self.add_issue(
                                issue_id="PERF-005",
                                category="performance",
                                severity=pattern["severity"],
                                line_number=body_node.lineno,
                                column=body_node.col_offset,
                                message=f"循环中访问全局变量 '{body_node.id}'",
                                explanation=pattern["explanation"],
                                suggestion=pattern["suggestion"],
                                code_snippet=self._get_code_snippet(code, body_node.lineno),
                                file_path=file_path
                            )
    
    def _detect_regex_compile_in_loop(self, tree: ast.AST, code: str, file_path: str):
        """检测循环中编译正则表达式"""
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.Call):
                        # 检查是否是re.compile调用
                        if isinstance(body_node.func, ast.Attribute):
                            if body_node.func.attr == 'compile':
                                # 检查是否是re模块
                                if isinstance(body_node.func.value, ast.Name):
                                    if body_node.func.value.id == 're':
                                        pattern = self.inefficient_patterns["regex_compile_in_loop"]
                                        
                                        self.add_issue(
                                            issue_id="PERF-006",
                                            category="performance",
                                            severity=pattern["severity"],
                                            line_number=body_node.lineno,
                                            column=body_node.col_offset,
                                            message="循环中调用re.compile()",
                                            explanation=pattern["explanation"],
                                            suggestion=pattern["suggestion"],
                                            code_snippet=self._get_code_snippet(code, body_node.lineno),
                                            optimized_code="在循环外编译: pattern = re.compile(r'...')",
                                            file_path=file_path
                                        )
    
    def _detect_sum_with_loop(self, tree: ast.AST, code: str, file_path: str):
        """检测手动累加而不是使用sum()"""
        # 检测模式: total = 0; for ...: total += x
        # 这是一个启发式检测
        
        # 首先查找赋值为0的变量
        zero_assignments = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                if isinstance(node.value, ast.Constant) and node.value.value == 0:
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            zero_assignments[target.id] = node.lineno
        
        # 然后查找循环中的+=操作
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.AugAssign):
                        if isinstance(body_node.op, ast.Add):
                            if isinstance(body_node.target, ast.Name):
                                var_name = body_node.target.id
                                if var_name in zero_assignments:
                                    pattern = self.inefficient_patterns["sum_with_loop"]
                                    
                                    self.add_issue(
                                        issue_id="PERF-007",
                                        category="performance",
                                        severity=pattern["severity"],
                                        line_number=body_node.lineno,
                                        column=body_node.col_offset,
                                        message="手动累加，考虑使用sum()",
                                        explanation=pattern["explanation"],
                                        suggestion=pattern["suggestion"],
                                        code_snippet=self._get_code_snippet(code, body_node.lineno),
                                        optimized_code="使用sum(): total = sum(items)",
                                        file_path=file_path
                                    )
    
    def _detect_unnecessary_list(self, tree: ast.AST, code: str, file_path: str):
        """检测不必要的列表创建"""
        # 检测在只需要迭代时使用列表推导式
        # 例如: for x in [i for i in range(10)]: 可以改为 for x in range(10):
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.comprehension)):
                # 检查for循环的迭代器
                if isinstance(node, ast.For):
                    iter_obj = node.iter
                else:  # comprehension
                    iter_obj = node.iter
                
                # 检查是否是列表推导式
                if isinstance(iter_obj, ast.ListComp):
                    pattern = self.inefficient_patterns["unnecessary_list"]
                    
                    self.add_issue(
                        issue_id="PERF-008",
                        category="performance",
                        severity=pattern["severity"],
                        line_number=iter_obj.lineno,
                        column=iter_obj.col_offset,
                        message="不必要的列表创建（可使用生成器）",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, iter_obj.lineno),
                        optimized_code="使用生成器表达式: (x for x in items)",
                        file_path=file_path
                    )
                
                # 检测list()包装的可迭代对象
                if isinstance(iter_obj, ast.Call):
                    if isinstance(iter_obj.func, ast.Name):
                        if iter_obj.func.id == 'list':
                            pattern = self.inefficient_patterns["unnecessary_list"]
                            
                            self.add_issue(
                                issue_id="PERF-009",
                                category="performance",
                                severity=pattern["severity"],
                                line_number=iter_obj.lineno,
                                column=iter_obj.col_offset,
                                message="使用list()包装可迭代对象，可能不必要",
                                explanation=pattern["explanation"],
                                suggestion="如果只需要迭代，可以直接使用可迭代对象。",
                                code_snippet=self._get_code_snippet(code, iter_obj.lineno),
                                file_path=file_path
                            )
    
    def _detect_attribute_lookup_in_loop(self, tree: ast.AST, code: str, file_path: str):
        """检测循环中重复的属性查找"""
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                # 收集循环中的属性访问
                attribute_accesses = {}
                
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.Attribute):
                        # 检查这是否是方法调用的一部分
                        # 简化：只检查深度>1的属性访问
                        if isinstance(body_node.value, ast.Attribute):
                            attr_name = f"{self._get_attribute_path(body_node)}"
                            if attr_name not in attribute_accesses:
                                attribute_accesses[attr_name] = {
                                    "count": 0,
                                    "line": body_node.lineno,
                                    "col": body_node.col_offset
                                }
                            attribute_accesses[attr_name]["count"] += 1
                
                # 报告重复的属性访问
                for attr_name, info in attribute_accesses.items():
                    if info["count"] >= 2:
                        pattern = self.inefficient_patterns["attribute_lookup_in_loop"]
                        
                        self.add_issue(
                            issue_id="PERF-010",
                            category="performance",
                            severity=pattern["severity"],
                            line_number=info["line"],
                            column=info["col"],
                            message=f"循环中重复访问属性 '{attr_name}'",
                            explanation=pattern["explanation"],
                            suggestion=pattern["suggestion"],
                            code_snippet=self._get_code_snippet(code, info["line"]),
                            file_path=file_path
                        )
    
    def _get_attribute_path(self, node: ast.Attribute) -> str:
        """获取属性访问的完整路径"""
        parts = []
        current = node
        
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value
        
        if isinstance(current, ast.Name):
            parts.append(current.id)
        
        return '.'.join(reversed(parts))
    
    def _detect_function_def_in_loop(self, tree: ast.AST, code: str, file_path: str):
        """检测循环中定义函数"""
        def check_for_nested_defs(node, in_loop=False):
            if isinstance(node, (ast.For, ast.While)):
                # 进入循环
                for child in ast.iter_child_nodes(node):
                    check_for_nested_defs(child, in_loop=True)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if in_loop:
                    # 循环中定义函数
                    pattern = self.inefficient_patterns["function_def_in_loop"]
                    
                    self.add_issue(
                        issue_id="PERF-011",
                        category="performance",
                        severity=pattern["severity"],
                        line_number=node.lineno,
                        column=node.col_offset,
                        message=f"循环中定义函数 '{node.name}'",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, node.lineno),
                        file_path=file_path
                    )
                
                # 检查函数内部
                for child in ast.iter_child_nodes(node):
                    check_for_nested_defs(child, in_loop=False)
            else:
                # 继续检查
                for child in ast.iter_child_nodes(node):
                    check_for_nested_defs(child, in_loop)
        
        check_for_nested_defs(tree)
    
    def _detect_inefficient_import(self, tree: ast.AST, code: str, file_path: str):
        """检测函数内部导入模块"""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                for body_node in ast.walk(node):
                    if isinstance(body_node, (ast.Import, ast.ImportFrom)):
                        pattern = self.inefficient_patterns["inefficient_import"]
                        
                        import_type = "import" if isinstance(body_node, ast.Import) else "from import"
                        
                        self.add_issue(
                            issue_id="PERF-012",
                            category="performance",
                            severity=pattern["severity"],
                            line_number=body_node.lineno,
                            column=body_node.col_offset,
                            message=f"函数 '{node.name}' 内部使用{import_type}",
                            explanation=pattern["explanation"],
                            suggestion=pattern["suggestion"],
                            code_snippet=self._get_code_snippet(code, body_node.lineno),
                            file_path=file_path
                        )
    
    def _detect_algorithm_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测更复杂的算法问题"""
        # 检测在循环中使用list.index()或list.count()
        # 这些操作是O(n)的，在循环中使用会导致O(n²)
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.Call):
                        if isinstance(body_node.func, ast.Attribute):
                            attr_name = body_node.func.attr
                            
                            if attr_name in ['index', 'count']:
                                # 检查是否是列表方法
                                self.add_issue(
                                    issue_id="PERF-013",
                                    category="performance",
                                    severity="high",
                                    line_number=body_node.lineno,
                                    column=body_node.col_offset,
                                    message=f"循环中使用list.{attr_name}()，可能导致O(n²)复杂度",
                                    explanation=f"list.{attr_name}()是O(n)操作，在循环中使用会导致整体复杂度为O(n²)。"
                                              f"对于大量数据，这会导致严重的性能问题。",
                                    suggestion="考虑使用字典进行O(1)查找，或预先计算所需信息。",
                                    code_snippet=self._get_code_snippet(code, body_node.lineno),
                                    file_path=file_path
                                )
        
        # 检测在循环中对列表进行排序
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                for body_node in ast.walk(node):
                    if isinstance(body_node, ast.Call):
                        if isinstance(body_node.func, ast.Attribute):
                            if body_node.func.attr == 'sort':
                                self.add_issue(
                                    issue_id="PERF-014",
                                    category="performance",
                                    severity="high",
                                    line_number=body_node.lineno,
                                    column=body_node.col_offset,
                                    message="循环中调用list.sort()",
                                    explanation="list.sort()是O(n log n)操作，在循环中使用会导致严重的性能问题。",
                                    suggestion="在循环外部进行一次排序，或使用heapq等数据结构。",
                                    code_snippet=self._get_code_snippet(code, body_node.lineno),
                                    file_path=file_path
                                )
