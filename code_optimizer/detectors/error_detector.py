"""
潜在错误检测器
==============

检测Python代码中的潜在错误，包括：
- 类型错误
- 边界条件问题
- 异常处理不当
- 未定义变量使用
- 除零错误风险
- 索引越界风险
- 逻辑错误
"""

import ast
import re
from typing import List, Dict, Any, Optional, Tuple, Set

from code_optimizer.analyzer.static_analyzer import BaseDetector
from code_optimizer.config import Config, get_config
from code_optimizer.utils import CodeIssue


class ErrorDetector(BaseDetector):
    """潜在错误检测器"""
    
    def __init__(self, config: Config = None):
        super().__init__(config)
        
        # 检测规则配置
        self.enable_type_error_detection = self.config.detection_rules.enable_type_error_detection
        self.enable_boundary_check = self.config.detection_rules.enable_boundary_check
        self.enable_exception_analysis = self.config.detection_rules.enable_exception_analysis
        
        # 错误模式
        self.error_patterns = {
            "undefined_variable": {
                "description": "使用未定义变量",
                "severity": "critical",
                "explanation": "使用未定义的变量会导致NameError，程序会崩溃。",
                "suggestion": "确保变量在使用前已定义，检查拼写是否正确。"
            },
            "division_by_zero": {
                "description": "除零风险",
                "severity": "high",
                "explanation": "除以零会导致ZeroDivisionError，程序会崩溃。",
                "suggestion": "在除法前检查除数是否为零，或使用try-except捕获异常。"
            },
            "index_out_of_bounds": {
                "description": "索引越界风险",
                "severity": "high",
                "explanation": "使用超出序列范围的索引会导致IndexError。",
                "suggestion": "检查索引是否在有效范围内，或使用切片操作。"
            },
            "bare_except": {
                "description": "裸except语句",
                "severity": "medium",
                "explanation": "使用裸except语句会捕获所有异常，包括KeyboardInterrupt和SystemExit，"
                            "这会使程序难以调试，并可能隐藏严重问题。",
                "suggestion": "指定要捕获的具体异常类型，如except ValueError:。"
            },
            "too_broad_exception": {
                "description": "捕获过于宽泛的异常",
                "severity": "medium",
                "explanation": "捕获Exception或BaseException可能会隐藏程序中的逻辑错误。",
                "suggestion": "捕获尽可能具体的异常类型。"
            },
            "silent_exception": {
                "description": "静默异常处理",
                "severity": "high",
                "explanation": "except块中没有任何代码（只有pass）会静默忽略异常，"
                            "这会隐藏bug并使调试变得困难。",
                "suggestion": "至少记录异常信息，或重新抛出异常。"
            },
            "return_in_finally": {
                "description": "finally块中的return语句",
                "severity": "medium",
                "explanation": "在finally块中使用return会掩盖异常，因为finally块总是执行，"
                            "其中的return会覆盖try块中的任何异常。",
                "suggestion": "避免在finally块中使用return或break语句。"
            },
            "unreachable_code": {
                "description": "不可达代码",
                "severity": "low",
                "explanation": "某些代码永远不会执行，这可能是逻辑错误或遗留代码。",
                "suggestion": "检查逻辑，删除或重构不可达代码。"
            },
            "comparison_with_none": {
                "description": "使用==比较None",
                "severity": "low",
                "explanation": "使用==或!=与None比较在大多数情况下有效，但约定俗成使用is/is not。"
                            "更重要的是，某些对象可能会重写__eq__，导致意外行为。",
                "suggestion": "使用is None或is not None进行比较。"
            },
            "mutable_default_argument": {
                "description": "可变默认参数",
                "severity": "medium",
                "explanation": "在Python中，函数的默认参数在函数定义时计算一次，而不是每次调用时。"
                            "这意味着使用列表、字典等可变对象作为默认参数会导致意外行为。",
                "suggestion": "使用None作为默认值，然后在函数内部初始化可变对象。"
            },
            "attribute_error_risk": {
                "description": "属性访问风险",
                "severity": "medium",
                "explanation": "访问可能不存在的属性会导致AttributeError。",
                "suggestion": "使用hasattr()检查，或使用getattr()提供默认值。"
            },
            "key_error_risk": {
                "description": "字典键访问风险",
                "severity": "medium",
                "explanation": "使用dict[key]访问不存在的键会导致KeyError。",
                "suggestion": "使用dict.get()方法，或使用collections.defaultdict。"
            }
        }
    
    def _detect_impl(self, tree: ast.AST, code: str, file_path: str):
        """执行错误检测"""
        # 收集变量定义和使用
        self.variables = self._collect_variables(tree)
        
        # 检测各种错误
        if self.enable_type_error_detection:
            self._detect_type_issues(tree, code, file_path)
        
        if self.enable_boundary_check:
            self._detect_boundary_issues(tree, code, file_path)
        
        if self.enable_exception_analysis:
            self._detect_exception_issues(tree, code, file_path)
        
        # 通用错误检测
        self._detect_undefined_variables(tree, code, file_path)
        self._detect_mutable_defaults(tree, code, file_path)
        self._detect_unreachable_code(tree, code, file_path)
        self._detect_none_comparison(tree, code, file_path)
        self._detect_attribute_and_key_risks(tree, code, file_path)
    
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
    
    def _collect_variables(self, tree: ast.AST) -> Dict[str, List[int]]:
        """收集所有变量定义"""
        variables = {}
        
        for node in ast.walk(tree):
            # 赋值语句
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        var_name = target.id
                        if var_name not in variables:
                            variables[var_name] = []
                        variables[var_name].append(node.lineno)
            
            # 增强赋值
            elif isinstance(node, ast.AugAssign):
                if isinstance(node.target, ast.Name):
                    var_name = node.target.id
                    if var_name not in variables:
                        variables[var_name] = []
                    variables[var_name].append(node.lineno)
            
            # for循环变量
            elif isinstance(node, ast.For):
                if isinstance(node.target, ast.Name):
                    var_name = node.target.id
                    if var_name not in variables:
                        variables[var_name] = []
                    variables[var_name].append(node.lineno)
            
            # with语句变量
            elif isinstance(node, ast.With):
                for item in node.items:
                    if item.optional_vars:
                        if isinstance(item.optional_vars, ast.Name):
                            var_name = item.optional_vars.id
                            if var_name not in variables:
                                variables[var_name] = []
                            variables[var_name].append(node.lineno)
            
            # 函数参数
            elif isinstance(node, ast.FunctionDef):
                for arg in node.args.args:
                    var_name = arg.arg
                    if var_name not in variables:
                        variables[var_name] = []
                    variables[var_name].append(node.lineno)
        
        return variables
    
    def _detect_type_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测类型相关问题"""
        # 检测除零风险
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp):
                if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
                    # 检查除数
                    divisor = node.right
                    
                    # 如果除数是常量0
                    if isinstance(divisor, ast.Constant) and divisor.value == 0:
                        pattern = self.error_patterns["division_by_zero"]
                        
                        self.add_issue(
                            issue_id="ERR-001",
                            category="error",
                            severity=pattern["severity"],
                            line_number=node.lineno,
                            column=node.col_offset,
                            message="检测到除零操作",
                            explanation=pattern["explanation"],
                            suggestion=pattern["suggestion"],
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            file_path=file_path
                        )
                    
                    # 如果除数是变量，标记为潜在风险
                    elif isinstance(divisor, ast.Name):
                        self.add_issue(
                            issue_id="ERR-002",
                            category="error",
                            severity="low",
                            line_number=node.lineno,
                            column=node.col_offset,
                            message=f"使用变量 '{divisor.id}' 作为除数，可能存在除零风险",
                            explanation="如果变量在运行时为零，会导致ZeroDivisionError。",
                            suggestion="在除法前检查变量是否为零，或使用try-except。",
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            file_path=file_path
                        )
        
        # 检测类型转换问题
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                    
                    # 检测可能失败的类型转换
                    risky_conversions = ['int', 'float', 'complex']
                    if func_name in risky_conversions:
                        if node.args:
                            arg = node.args[0]
                            # 如果参数不是常量，标记为潜在风险
                            if not isinstance(arg, ast.Constant):
                                self.add_issue(
                                    issue_id="ERR-003",
                                    category="error",
                                    severity="low",
                                    line_number=node.lineno,
                                    column=node.col_offset,
                                    message=f"{func_name}() 类型转换可能失败",
                                    explanation=f"如果输入值无法转换为{func_name}，会导致ValueError。",
                                    suggestion="使用try-except捕获异常，或验证输入值。",
                                    code_snippet=self._get_code_snippet(code, node.lineno),
                                    file_path=file_path
                                )
    
    def _detect_boundary_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测边界条件问题"""
        # 检测索引访问
        for node in ast.walk(tree):
            if isinstance(node, ast.Subscript):
                # 检查索引
                if isinstance(node.slice, ast.Constant):
                    index_value = node.slice.value
                    
                    # 负索引是合法的，但标记为需要注意
                    if isinstance(index_value, int) and index_value < 0:
                        self.add_issue(
                            issue_id="ERR-004",
                            category="error",
                            severity="low",
                            line_number=node.lineno,
                            column=node.col_offset,
                            message="使用负索引",
                            explanation="负索引从序列末尾开始计数。确保序列非空。",
                            suggestion="检查序列长度，或使用try-except捕获IndexError。",
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            file_path=file_path
                        )
                
                # 如果索引是变量，标记为潜在风险
                elif isinstance(node.slice, ast.Name):
                    pattern = self.error_patterns["index_out_of_bounds"]
                    
                    self.add_issue(
                        issue_id="ERR-005",
                        category="error",
                        severity="medium",
                        line_number=node.lineno,
                        column=node.col_offset,
                        message=f"使用变量 '{node.slice.id}' 作为索引，存在越界风险",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, node.lineno),
                        file_path=file_path
                    )
        
        # 检测循环边界
        for node in ast.walk(tree):
            if isinstance(node, ast.For):
                # 检查range调用
                if isinstance(node.iter, ast.Call):
                    if isinstance(node.iter.func, ast.Name):
                        if node.iter.func.id == 'range':
                            # 检查range的参数
                            args = node.iter.args
                            if len(args) >= 1:
                                if isinstance(args[0], ast.Name):
                                    self.add_issue(
                                        issue_id="ERR-006",
                                        category="error",
                                        severity="low",
                                        line_number=node.lineno,
                                        column=node.col_offset,
                                        message=f"range() 使用变量 '{args[0].id}'，确保值为非负",
                                        explanation="如果range参数为负数，循环可能不会按预期执行。",
                                        suggestion="验证参数值，或使用try-except。",
                                        code_snippet=self._get_code_snippet(code, node.lineno),
                                        file_path=file_path
                                    )
    
    def _detect_exception_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测异常处理问题"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Try):
                # 检测裸except
                for handler in node.handlers:
                    if handler.type is None:
                        pattern = self.error_patterns["bare_except"]
                        
                        self.add_issue(
                            issue_id="ERR-007",
                            category="error",
                            severity=pattern["severity"],
                            line_number=handler.lineno,
                            column=handler.col_offset,
                            message="使用裸except语句",
                            explanation=pattern["explanation"],
                            suggestion=pattern["suggestion"],
                            code_snippet=self._get_code_snippet(code, handler.lineno),
                            optimized_code="except ValueError as e:\n    # 处理异常",
                            file_path=file_path
                        )
                    
                    # 检测捕获过于宽泛的异常
                    elif isinstance(handler.type, ast.Name):
                        if handler.type.id in ['Exception', 'BaseException']:
                            pattern = self.error_patterns["too_broad_exception"]
                            
                            self.add_issue(
                                issue_id="ERR-008",
                                category="error",
                                severity=pattern["severity"],
                                line_number=handler.lineno,
                                column=handler.col_offset,
                                message=f"捕获过于宽泛的异常 '{handler.type.id}'",
                                explanation=pattern["explanation"],
                                suggestion=pattern["suggestion"],
                                code_snippet=self._get_code_snippet(code, handler.lineno),
                                file_path=file_path
                            )
                    
                    # 检测静默异常处理
                    if handler.body:
                        if len(handler.body) == 1 and isinstance(handler.body[0], ast.Pass):
                            pattern = self.error_patterns["silent_exception"]
                            
                            self.add_issue(
                                issue_id="ERR-009",
                                category="error",
                                severity=pattern["severity"],
                                line_number=handler.body[0].lineno,
                                column=handler.body[0].col_offset,
                                message="静默异常处理（只有pass）",
                                explanation=pattern["explanation"],
                                suggestion=pattern["suggestion"],
                                code_snippet=self._get_code_snippet(code, handler.body[0].lineno),
                                optimized_code="except ValueError as e:\n    print(f'Error: {e}')\n    # 或记录日志",
                                file_path=file_path
                            )
                
                # 检测finally块中的return
                if node.finalbody:
                    for final_node in node.finalbody:
                        if isinstance(final_node, (ast.Return, ast.Break, ast.Continue)):
                            pattern = self.error_patterns["return_in_finally"]
                            
                            stmt_type = "return" if isinstance(final_node, ast.Return) else \
                                        "break" if isinstance(final_node, ast.Break) else "continue"
                            
                            self.add_issue(
                                issue_id="ERR-010",
                                category="error",
                                severity=pattern["severity"],
                                line_number=final_node.lineno,
                                column=final_node.col_offset,
                                message=f"finally块中使用{stmt_type}语句",
                                explanation=pattern["explanation"],
                                suggestion=pattern["suggestion"],
                                code_snippet=self._get_code_snippet(code, final_node.lineno),
                                file_path=file_path
                            )
    
    def _detect_undefined_variables(self, tree: ast.AST, code: str, file_path: str):
        """检测未定义变量使用"""
        # 注意：这是简化实现，真正的未定义变量检测需要更复杂的作用域分析
        
        # 收集所有变量使用
        used_vars = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                used_vars.add((node.id, node.lineno, node.col_offset))
        
        # 检查是否是内置函数或模块
        builtins = set(__builtins__.keys()) if isinstance(__builtins__, dict) else set(dir(__builtins__))
        
        for var_name, lineno, col_offset in used_vars:
            # 跳过内置函数
            if var_name in builtins:
                continue
            
            # 跳过self, cls等约定名称
            if var_name in ['self', 'cls']:
                continue
            
            # 检查是否已定义
            if var_name not in self.variables:
                # 这可能是误报，因为可能是导入的模块或其他作用域的变量
                # 标记为潜在问题
                self.add_issue(
                    issue_id="ERR-011",
                    category="error",
                    severity="low",
                    line_number=lineno,
                    column=col_offset,
                    message=f"变量 '{var_name}' 可能未定义",
                    explanation="使用未定义的变量会导致NameError。",
                    suggestion="确保变量已定义，检查拼写是否正确。",
                    code_snippet=self._get_code_snippet(code, lineno),
                    file_path=file_path
                )
    
    def _detect_mutable_defaults(self, tree: ast.AST, code: str, file_path: str):
        """检测可变默认参数"""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                defaults = node.args.defaults
                args = node.args.args
                
                # 检查默认参数
                for i, default in enumerate(defaults):
                    # 计算对应的参数索引
                    arg_idx = len(args) - len(defaults) + i
                    
                    # 检查是否是可变对象
                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        pattern = self.error_patterns["mutable_default_argument"]
                        
                        arg_name = args[arg_idx].arg if arg_idx < len(args) else "unknown"
                        
                        self.add_issue(
                            issue_id="ERR-012",
                            category="error",
                            severity=pattern["severity"],
                            line_number=node.lineno,
                            column=node.col_offset,
                            message=f"参数 '{arg_name}' 使用可变默认值",
                            explanation=pattern["explanation"],
                            suggestion=pattern["suggestion"],
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            optimized_code=f"def func({arg_name}=None):\n    if {arg_name} is None:\n        {arg_name} = []",
                            file_path=file_path
                        )
    
    def _detect_unreachable_code(self, tree: ast.AST, code: str, file_path: str):
        """检测不可达代码"""
        # 检测return之后的代码
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.If, ast.For, ast.While)):
                for i, stmt in enumerate(node.body):
                    if isinstance(stmt, (ast.Return, ast.Break, ast.Continue, ast.Raise)):
                        # 检查后面是否还有语句
                        if i + 1 < len(node.body):
                            next_stmt = node.body[i + 1]
                            pattern = self.error_patterns["unreachable_code"]
                            
                            self.add_issue(
                                issue_id="ERR-013",
                                category="error",
                                severity=pattern["severity"],
                                line_number=next_stmt.lineno,
                                column=next_stmt.col_offset,
                                message="检测到不可达代码",
                                explanation=pattern["explanation"],
                                suggestion=pattern["suggestion"],
                                code_snippet=self._get_code_snippet(code, next_stmt.lineno),
                                file_path=file_path
                            )
    
    def _detect_none_comparison(self, tree: ast.AST, code: str, file_path: str):
        """检测使用==比较None"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                # 检查是否是与None比较
                for comparator in node.comparators:
                    if isinstance(comparator, ast.Constant) and comparator.value is None:
                        # 检查操作符
                        for op in node.ops:
                            if isinstance(op, (ast.Eq, ast.NotEq)):
                                pattern = self.error_patterns["comparison_with_none"]
                                
                                op_type = "==" if isinstance(op, ast.Eq) else "!="
                                
                                self.add_issue(
                                    issue_id="ERR-014",
                                    category="error",
                                    severity=pattern["severity"],
                                    line_number=node.lineno,
                                    column=node.col_offset,
                                    message=f"使用 {op_type} 与 None 比较",
                                    explanation=pattern["explanation"],
                                    suggestion=pattern["suggestion"],
                                    code_snippet=self._get_code_snippet(code, node.lineno),
                                    optimized_code="if x is None:\n    # 或 if x is not None:",
                                    file_path=file_path
                                )
    
    def _detect_attribute_and_key_risks(self, tree: ast.AST, code: str, file_path: str):
        """检测属性和字典键访问风险"""
        for node in ast.walk(tree):
            # 检测属性访问
            if isinstance(node, ast.Attribute):
                # 如果不是已知的安全属性访问，标记为风险
                # 这里简化处理：只报告深层属性访问
                if isinstance(node.value, ast.Attribute):
                    pattern = self.error_patterns["attribute_error_risk"]
                    
                    self.add_issue(
                        issue_id="ERR-015",
                        category="error",
                        severity="low",
                        line_number=node.lineno,
                        column=node.col_offset,
                        message=f"多层属性访问 '{node.attr}'，可能存在AttributeError风险",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, node.lineno),
                        file_path=file_path
                    )
            
            # 检测字典键访问
            elif isinstance(node, ast.Subscript):
                if isinstance(node.slice, (ast.Name, ast.Constant)):
                    # 检查是否可能是字典访问
                    # 简化处理：标记非字面量索引
                    if isinstance(node.slice, ast.Name):
                        pattern = self.error_patterns["key_error_risk"]
                        
                        self.add_issue(
                            issue_id="ERR-016",
                            category="error",
                            severity="low",
                            line_number=node.lineno,
                            column=node.col_offset,
                            message=f"使用变量 '{node.slice.id}' 作为字典键，可能存在KeyError风险",
                            explanation=pattern["explanation"],
                            suggestion=pattern["suggestion"],
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            file_path=file_path
                        )
