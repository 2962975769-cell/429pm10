"""
代码质量检测器
==============

检测Python代码中的质量问题，包括：
- 重复代码
- 死代码
- 代码风格问题
- 过长的函数/类
- 过深的嵌套
- 命名规范问题
- 复杂度过高
"""

import ast
import re
from typing import List, Dict, Any, Optional, Tuple, Set
from collections import defaultdict

from code_optimizer.analyzer.static_analyzer import BaseDetector
from code_optimizer.config import Config, get_config
from code_optimizer.utils import CodeIssue


class CodeQualityDetector(BaseDetector):
    """代码质量检测器"""
    
    def __init__(self, config: Config = None):
        super().__init__(config)
        
        # 配置参数
        self.max_line_length = self.config.max_line_length
        self.max_function_lines = self.config.max_function_lines
        self.max_nesting_depth = self.config.max_nesting_depth
        
        # 检测规则
        self.enable_duplicate_code = self.config.detection_rules.enable_duplicate_code
        self.enable_dead_code = self.config.detection_rules.enable_dead_code
        self.enable_style_issues = self.config.detection_rules.enable_style_issues
        
        # 命名规范正则
        self.camel_case_pattern = re.compile(r'^[A-Z][a-zA-Z0-9]*$')
        self.snake_case_pattern = re.compile(r'^[a-z][a-z0-9_]*$')
        self.const_pattern = re.compile(r'^[A-Z][A-Z0-9_]*$')
        
        # 代码质量问题模式
        self.quality_patterns = {
            "too_long_function": {
                "description": "函数过长",
                "severity": "medium",
                "explanation": "过长的函数难以理解、测试和维护。"
                            "单一职责原则建议每个函数只做一件事。",
                "suggestion": "考虑将函数拆分为多个更小的函数。"
            },
            "too_deep_nesting": {
                "description": "嵌套过深",
                "severity": "medium",
                "explanation": "过深的嵌套使代码难以阅读和理解，"
                            "增加了出错的可能性。",
                "suggestion": "使用早期返回、提取方法或重构条件表达式。"
            },
            "too_many_arguments": {
                "description": "参数过多",
                "severity": "medium",
                "explanation": "过多的参数使函数调用复杂，增加了出错的可能性。",
                "suggestion": "考虑使用数据类或命名元组来分组相关参数。"
            },
            "dead_code": {
                "description": "死代码",
                "severity": "low",
                "explanation": "死代码是永远不会执行的代码，它会增加维护负担"
                            "并可能使开发者困惑。",
                "suggestion": "删除死代码，或注释说明为什么保留。"
            },
            "unused_import": {
                "description": "未使用的导入",
                "severity": "low",
                "explanation": "未使用的导入会增加模块加载时间并使代码混乱。",
                "suggestion": "删除未使用的导入。"
            },
            "unused_variable": {
                "description": "未使用的变量",
                "severity": "low",
                "explanation": "未使用的变量可能是重构遗留，也可能是逻辑错误。",
                "suggestion": "删除未使用的变量，或使用下划线前缀表示有意不使用。"
            },
            "line_too_long": {
                "description": "行过长",
                "severity": "low",
                "explanation": "过长的代码行难以阅读，需要水平滚动。",
                "suggestion": "拆分为多行，使用括号或反斜杠续行。"
            },
            "naming_issue": {
                "description": "命名规范问题",
                "severity": "low",
                "explanation": "不一致的命名规范使代码难以阅读和理解。",
                "suggestion": "遵循Python的PEP 8命名规范。"
            },
            "duplicate_code": {
                "description": "重复代码",
                "severity": "medium",
                "explanation": "重复代码增加维护成本，修改时需要同时修改多处。",
                "suggestion": "提取重复代码为函数或方法。"
            },
            "todo_comment": {
                "description": "TODO/FIXME注释",
                "severity": "low",
                "explanation": "TODO或FIXME注释表示存在未完成的工作或已知问题。",
                "suggestion": "完成TODO项或记录在问题跟踪系统中。"
            },
            "print_statement": {
                "description": "调试print语句",
                "severity": "low",
                "explanation": "print语句通常用于调试，不应留在生产代码中。",
                "suggestion": "使用日志模块或删除调试语句。"
            }
        }
    
    def _detect_impl(self, tree: ast.AST, code: str, file_path: str):
        """执行代码质量检测"""
        # 分行代码
        self.lines = code.split('\n')
        
        # 收集信息
        self.imports = self._collect_imports(tree)
        self.variables = self._collect_variables_with_scope(tree)
        
        # 检测各种质量问题
        if self.enable_style_issues:
            self._detect_style_issues(tree, code, file_path)
        
        self._detect_function_issues(tree, code, file_path)
        self._detect_nesting_issues(tree, code, file_path)
        self._detect_naming_issues(tree, code, file_path)
        
        if self.enable_dead_code:
            self._detect_dead_code(tree, code, file_path)
        
        self._detect_unused_items(tree, code, file_path)
        
        if self.enable_duplicate_code:
            self._detect_duplicate_code(tree, code, file_path)
        
        self._detect_comment_issues(code, file_path)
        self._detect_print_statements(tree, code, file_path)
    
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
    
    def _collect_imports(self, tree: ast.AST) -> Dict[str, int]:
        """收集所有导入"""
        imports = {}
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name
                    imports[name] = node.lineno
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    name = alias.asname or alias.name
                    imports[name] = node.lineno
        
        return imports
    
    def _collect_variables_with_scope(self, tree: ast.AST) -> Dict[str, List[Tuple[int, str]]]:
        """收集变量及其作用域"""
        variables = defaultdict(list)
        
        def visit_node(node, scope="global"):
            if isinstance(node, ast.FunctionDef):
                # 函数参数
                for arg in node.args.args:
                    variables[arg.arg].append((node.lineno, f"param:{node.name}"))
                # 递归访问函数体
                for child in ast.iter_child_nodes(node):
                    visit_node(child, f"function:{node.name}")
            elif isinstance(node, ast.ClassDef):
                for child in ast.iter_child_nodes(node):
                    visit_node(child, f"class:{node.name}")
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        variables[target.id].append((node.lineno, scope))
            elif isinstance(node, ast.For):
                if isinstance(node.target, ast.Name):
                    variables[node.target.id].append((node.lineno, scope))
            elif isinstance(node, ast.With):
                for item in node.items:
                    if item.optional_vars:
                        if isinstance(item.optional_vars, ast.Name):
                            variables[item.optional_vars.id].append((node.lineno, scope))
            else:
                for child in ast.iter_child_nodes(node):
                    visit_node(child, scope)
        
        visit_node(tree)
        return dict(variables)
    
    def _detect_style_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测代码风格问题"""
        for i, line in enumerate(self.lines, 1):
            # 检测行过长
            if len(line) > self.max_line_length:
                # 跳过注释和字符串
                stripped = line.strip()
                if not (stripped.startswith('#') or stripped.startswith('"""') or stripped.startswith("'''")):
                    pattern = self.quality_patterns["line_too_long"]
                    
                    self.add_issue(
                        issue_id="QUAL-001",
                        category="code_quality",
                        severity=pattern["severity"],
                        line_number=i,
                        column=0,
                        message=f"行过长 ({len(line)} 字符，限制 {self.max_line_length})",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, i),
                        file_path=file_path
                    )
            
            # 检测行尾空白
            if line.rstrip() != line:
                self.add_issue(
                    issue_id="QUAL-002",
                    category="code_quality",
                    severity="low",
                    line_number=i,
                    column=len(line.rstrip()),
                    message="行尾有多余空白",
                    explanation="行尾空白是不必要的，某些编辑器可能会显示警告。",
                    suggestion="删除行尾空白。",
                    code_snippet=self._get_code_snippet(code, i),
                    file_path=file_path
                )
    
    def _detect_function_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测函数相关问题"""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 计算函数行数
                start_line = node.lineno
                end_line = node.end_lineno if hasattr(node, 'end_lineno') else start_line
                func_lines = end_line - start_line + 1
                
                # 检测函数过长
                if func_lines > self.max_function_lines:
                    pattern = self.quality_patterns["too_long_function"]
                    
                    self.add_issue(
                        issue_id="QUAL-003",
                        category="code_quality",
                        severity=pattern["severity"],
                        line_number=node.lineno,
                        column=node.col_offset,
                        message=f"函数 '{node.name}' 过长 ({func_lines} 行)",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, node.lineno),
                        file_path=file_path
                    )
                
                # 检测参数过多
                arg_count = len(node.args.args)
                if arg_count > 5:
                    pattern = self.quality_patterns["too_many_arguments"]
                    
                    self.add_issue(
                        issue_id="QUAL-004",
                        category="code_quality",
                        severity=pattern["severity"],
                        line_number=node.lineno,
                        column=node.col_offset,
                        message=f"函数 '{node.name}' 参数过多 ({arg_count} 个)",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, node.lineno),
                        file_path=file_path
                    )
    
    def _detect_nesting_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测嵌套过深问题"""
        def calculate_nesting(node, current_depth=0, max_depth=0):
            """计算嵌套深度"""
            new_max = max(max_depth, current_depth)
            
            # 增加嵌套深度的节点类型
            nesting_nodes = (
                ast.If, ast.For, ast.While, ast.Try,
                ast.With, ast.AsyncWith, ast.AsyncFor
            )
            
            if isinstance(node, nesting_nodes):
                current_depth += 1
                new_max = max(new_max, current_depth)
                
                # 检查是否过深
                if current_depth > self.max_nesting_depth:
                    pattern = self.quality_patterns["too_deep_nesting"]
                    
                    self.add_issue(
                        issue_id="QUAL-005",
                        category="code_quality",
                        severity=pattern["severity"],
                        line_number=node.lineno,
                        column=node.col_offset,
                        message=f"嵌套过深 (深度 {current_depth})",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, node.lineno),
                        file_path=file_path
                    )
            
            for child in ast.iter_child_nodes(node):
                child_max = calculate_nesting(child, current_depth, new_max)
                new_max = max(new_max, child_max)
            
            return new_max
        
        calculate_nesting(tree)
    
    def _detect_naming_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测命名规范问题"""
        for node in ast.walk(tree):
            # 类命名
            if isinstance(node, ast.ClassDef):
                if not self.camel_case_pattern.match(node.name):
                    pattern = self.quality_patterns["naming_issue"]
                    
                    self.add_issue(
                        issue_id="QUAL-006",
                        category="code_quality",
                        severity=pattern["severity"],
                        line_number=node.lineno,
                        column=node.col_offset,
                        message=f"类名 '{node.name}' 不符合PascalCase命名规范",
                        explanation="PEP 8建议类名使用PascalCase（大驼峰）命名。",
                        suggestion="将类名改为PascalCase格式。",
                        code_snippet=self._get_code_snippet(code, node.lineno),
                        file_path=file_path
                    )
            
            # 函数命名
            elif isinstance(node, ast.FunctionDef):
                # 跳过特殊方法
                if not (node.name.startswith('__') and node.name.endswith('__')):
                    if not self.snake_case_pattern.match(node.name):
                        pattern = self.quality_patterns["naming_issue"]
                        
                        self.add_issue(
                            issue_id="QUAL-007",
                            category="code_quality",
                            severity=pattern["severity"],
                            line_number=node.lineno,
                            column=node.col_offset,
                            message=f"函数名 '{node.name}' 不符合snake_case命名规范",
                            explanation="PEP 8建议函数名使用snake_case（小写下划线）命名。",
                            suggestion="将函数名改为snake_case格式。",
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            file_path=file_path
                        )
            
            # 变量命名（常量检测）
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        var_name = target.id
                        
                        # 检查是否是模块级常量（全大写）
                        if self.const_pattern.match(var_name):
                            # 这是可以的
                            pass
                        elif var_name.isupper() and not self.const_pattern.match(var_name):
                            pattern = self.quality_patterns["naming_issue"]
                            
                            self.add_issue(
                                issue_id="QUAL-008",
                                category="code_quality",
                                severity=pattern["severity"],
                                line_number=node.lineno,
                                column=node.col_offset,
                                message=f"变量名 '{var_name}' 命名不规范",
                                explanation="全大写命名通常用于常量。普通变量应使用snake_case。",
                                suggestion="考虑使用snake_case命名普通变量。",
                                code_snippet=self._get_code_snippet(code, node.lineno),
                                file_path=file_path
                            )
    
    def _detect_dead_code(self, tree: ast.AST, code: str, file_path: str):
        """检测死代码"""
        # 检测return/break/continue之后的代码
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.If, ast.For, ast.While, ast.Try)):
                for i, stmt in enumerate(node.body):
                    if isinstance(stmt, (ast.Return, ast.Break, ast.Continue, ast.Raise)):
                        if i + 1 < len(node.body):
                            next_stmt = node.body[i + 1]
                            
                            # 排除docstring
                            if not (isinstance(next_stmt, ast.Expr) and
                                   isinstance(next_stmt.value, ast.Constant) and
                                   isinstance(next_stmt.value.value, str)):
                                pattern = self.quality_patterns["dead_code"]
                                
                                self.add_issue(
                                    issue_id="QUAL-009",
                                    category="code_quality",
                                    severity=pattern["severity"],
                                    line_number=next_stmt.lineno,
                                    column=next_stmt.col_offset,
                                    message="检测到死代码",
                                    explanation=pattern["explanation"],
                                    suggestion=pattern["suggestion"],
                                    code_snippet=self._get_code_snippet(code, next_stmt.lineno),
                                    file_path=file_path
                                )
    
    def _detect_unused_items(self, tree: ast.AST, code: str, file_path: str):
        """检测未使用的导入和变量"""
        # 收集所有使用的名称
        used_names = set()
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                used_names.add(node.id)
            
            # 属性访问的特殊处理
            elif isinstance(node, ast.Attribute):
                if isinstance(node.value, ast.Name):
                    used_names.add(node.value.id)
        
        # 检测未使用的导入
        for import_name, lineno in self.imports.items():
            if import_name not in used_names:
                # 跳过__all__中的名称
                # 简化处理
                pattern = self.quality_patterns["unused_import"]
                
                self.add_issue(
                    issue_id="QUAL-010",
                    category="code_quality",
                    severity=pattern["severity"],
                    line_number=lineno,
                    column=0,
                    message=f"未使用的导入 '{import_name}'",
                    explanation=pattern["explanation"],
                    suggestion=pattern["suggestion"],
                    code_snippet=self._get_code_snippet(code, lineno),
                    file_path=file_path
                )
        
        # 检测未使用的变量（简化版本）
        for var_name, occurrences in self.variables.items():
            # 跳过特殊变量
            if var_name.startswith('_') or var_name in ['self', 'cls']:
                continue
            
            # 跳过在__all__中的变量
            if var_name not in used_names:
                # 至少有一次定义
                for lineno, scope in occurrences:
                    pattern = self.quality_patterns["unused_variable"]
                    
                    self.add_issue(
                        issue_id="QUAL-011",
                        category="code_quality",
                        severity=pattern["severity"],
                        line_number=lineno,
                        column=0,
                        message=f"变量 '{var_name}' 可能未使用 ({scope})",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, lineno),
                        file_path=file_path
                    )
                    break  # 每个变量只报告一次
    
    def _detect_duplicate_code(self, tree: ast.AST, code: str, file_path: str):
        """检测重复代码"""
        # 简化实现：检测函数体内的重复代码块
        # 实际生产中可能需要更复杂的算法（如Rabin-Karp）
        
        # 收集函数体的代码片段
        function_bodies = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 获取函数体的行范围
                start_line = node.lineno
                end_line = node.end_lineno if hasattr(node, 'end_lineno') else start_line
                
                # 提取函数体代码（跳过def行）
                body_lines = self.lines[start_line:end_line]
                body_code = '\n'.join(body_lines)
                
                function_bodies.append({
                    "name": node.name,
                    "code": body_code,
                    "start_line": start_line,
                    "lines": body_lines
                })
        
        # 简单检查：检测非常相似的代码块
        # 这是一个启发式检测
        for i, func1 in enumerate(function_bodies):
            for j, func2 in enumerate(function_bodies[i+1:], i+1):
                # 检查是否有较长的重复行序列
                lines1 = func1["lines"]
                lines2 = func2["lines"]
                
                # 找最长公共子序列（简化：找相同的行块）
                min_block_length = 4  # 至少4行相同才报告
                
                for k in range(len(lines1) - min_block_length + 1):
                    block = lines1[k:k+min_block_length]
                    block_str = '\n'.join(block).strip()
                    
                    # 跳过空块和短块
                    if not block_str or len(block_str) < 20:
                        continue
                    
                    # 在另一个函数中查找
                    for l in range(len(lines2) - min_block_length + 1):
                        if lines2[l:l+min_block_length] == block:
                            pattern = self.quality_patterns["duplicate_code"]
                            
                            self.add_issue(
                                issue_id="QUAL-012",
                                category="code_quality",
                                severity=pattern["severity"],
                                line_number=func1["start_line"] + k + 1,
                                column=0,
                                message=f"检测到重复代码块（与函数 '{func2['name']}' 重复）",
                                explanation=pattern["explanation"],
                                suggestion=pattern["suggestion"],
                                code_snippet='\n'.join(block),
                                file_path=file_path
                            )
                            # 每个组合只报告一次
                            break
                    else:
                        continue
                    break
    
    def _detect_comment_issues(self, code: str, file_path: str):
        """检测注释问题"""
        todo_pattern = re.compile(r'(?i)#\s*(todo|fixme|xxx|hack)')
        
        for i, line in enumerate(self.lines, 1):
            match = todo_pattern.search(line)
            if match:
                todo_type = match.group(1).upper()
                pattern = self.quality_patterns["todo_comment"]
                
                self.add_issue(
                    issue_id="QUAL-013",
                    category="code_quality",
                    severity=pattern["severity"],
                    line_number=i,
                    column=match.start(),
                    message=f"检测到 {todo_type} 注释",
                    explanation=pattern["explanation"],
                    suggestion=pattern["suggestion"],
                    code_snippet=self._get_code_snippet(code, i),
                    file_path=file_path
                )
    
    def _detect_print_statements(self, tree: ast.AST, code: str, file_path: str):
        """检测调试print语句"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id == 'print':
                        # 检查是否是调试print
                        # 简化：所有print都报告，除非有特殊注释
                        pattern = self.quality_patterns["print_statement"]
                        
                        self.add_issue(
                            issue_id="QUAL-014",
                            category="code_quality",
                            severity=pattern["severity"],
                            line_number=node.lineno,
                            column=node.col_offset,
                            message="检测到print语句",
                            explanation=pattern["explanation"],
                            suggestion=pattern["suggestion"],
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            file_path=file_path
                        )
