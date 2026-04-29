"""
资源泄漏检测器
==============

检测Python代码中的资源泄漏问题，包括：
- 文件句柄未正确关闭
- 数据库连接未正确关闭
- 网络连接未正确关闭
- 线程未正确管理
- 上下文管理器使用不当
"""

import ast
import re
from typing import List, Dict, Any, Optional, Tuple, Set

from code_optimizer.analyzer.static_analyzer import BaseDetector
from code_optimizer.config import Config, get_config
from code_optimizer.utils import CodeIssue


class ResourceLeakDetector(BaseDetector):
    """资源泄漏检测器"""
    
    def __init__(self, config: Config = None):
        super().__init__(config)
        
        # 检测规则配置
        self.enable_file_handle_detection = self.config.detection_rules.enable_file_handle_detection
        self.enable_connection_detection = self.config.detection_rules.enable_connection_detection
        self.enable_thread_detection = self.config.detection_rules.enable_thread_detection
        
        # 资源类型模式
        self.resource_patterns = {
            "file_open": {
                "description": "文件操作",
                "severity": "high",
                "explanation": "文件句柄是有限的系统资源。如果打开文件后不关闭，"
                            "会导致资源泄漏，最终可能耗尽系统的文件描述符。",
                "suggestion": "使用with语句（上下文管理器）来自动管理文件关闭。"
            },
            "db_connection": {
                "description": "数据库连接",
                "severity": "critical",
                "explanation": "数据库连接是昂贵的资源。每个连接都占用服务器和客户端的内存。"
                            "未正确关闭的连接会导致连接池耗尽，使应用无法访问数据库。",
                "suggestion": "使用上下文管理器或确保在finally块中关闭连接。"
            },
            "network_connection": {
                "description": "网络连接",
                "severity": "high",
                "explanation": "网络套接字是系统资源。未关闭的套接字会导致内存泄漏，"
                            "并可能阻止其他程序使用相同的端口。",
                "suggestion": "使用with语句或确保正确关闭套接字。"
            },
            "thread_management": {
                "description": "线程管理",
                "severity": "medium",
                "explanation": "未正确管理的线程可能导致资源泄漏或程序行为异常。"
                            "守护线程可能在主线程结束时被突然终止，导致资源未释放。",
                "suggestion": "使用join()等待线程完成，或使用concurrent.futures模块。"
            }
        }
        
        # 需要关闭的方法
        self.close_methods = {
            'close', 'disconnect', 'quit', 'exit', 'terminate'
        }
        
        # 文件相关的函数
        self.file_functions = {
            'open', 'codecs.open', 'io.open', 'pathlib.Path.open'
        }
        
        # 数据库连接相关
        self.db_modules = {
            'sqlite3', 'psycopg2', 'MySQLdb', 'pymysql', 'cx_Oracle',
            'pyodbc', 'pymssql', 'mongodb', 'redis'
        }
        
        # 网络相关
        self.network_modules = {
            'socket', 'urllib', 'urllib2', 'requests', 'http.client',
            'ftplib', 'smtplib', 'poplib', 'imaplib'
        }
    
    def _detect_impl(self, tree: ast.AST, code: str, file_path: str):
        """执行资源泄漏检测"""
        # 收集所有资源分配
        resource_allocations = self._collect_resource_allocations(tree)
        
        # 检测文件句柄泄漏
        if self.enable_file_handle_detection:
            self._detect_file_leaks(tree, code, file_path, resource_allocations)
        
        # 检测数据库连接泄漏
        if self.enable_connection_detection:
            self._detect_db_connection_leaks(tree, code, file_path, resource_allocations)
        
        # 检测网络连接泄漏
        if self.enable_connection_detection:
            self._detect_network_leaks(tree, code, file_path, resource_allocations)
        
        # 检测线程管理问题
        if self.enable_thread_detection:
            self._detect_thread_issues(tree, code, file_path)
        
        # 检测上下文管理器使用问题
        self._detect_context_manager_issues(tree, code, file_path)
        
        # 检测finally块中的资源释放问题
        self._detect_finally_issues(tree, code, file_path)
    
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
    
    def _collect_resource_allocations(self, tree: ast.AST) -> Dict[str, List[Dict[str, Any]]]:
        """收集资源分配"""
        allocations = {
            "files": [],
            "db_connections": [],
            "network_connections": [],
            "other": []
        }
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        var_name = target.id
                        
                        # 检查是否是文件打开
                        if self._is_file_open(node.value):
                            allocations["files"].append({
                                "var_name": var_name,
                                "node": node,
                                "line_number": node.lineno
                            })
                        
                        # 检查是否是数据库连接
                        elif self._is_db_connection(node.value):
                            allocations["db_connections"].append({
                                "var_name": var_name,
                                "node": node,
                                "line_number": node.lineno
                            })
                        
                        # 检查是否是网络连接
                        elif self._is_network_connection(node.value):
                            allocations["network_connections"].append({
                                "var_name": var_name,
                                "node": node,
                                "line_number": node.lineno
                            })
            
            # 检查with语句中的资源
            elif isinstance(node, ast.With):
                for item in node.items:
                    if item.optional_vars:
                        if isinstance(item.optional_vars, ast.Name):
                            var_name = item.optional_vars.id
                            
                            # 检查with语句中的资源类型
                            if self._is_file_open(item.context_expr):
                                allocations["files"].append({
                                    "var_name": var_name,
                                    "node": node,
                                    "line_number": node.lineno,
                                    "in_with": True
                                })
        
        return allocations
    
    def _is_file_open(self, node: ast.AST) -> bool:
        """检查是否是文件打开操作"""
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                return node.func.id == 'open'
            elif isinstance(node.func, ast.Attribute):
                return node.func.attr in ('open', 'open_file')
        return False
    
    def _is_db_connection(self, node: ast.AST) -> bool:
        """检查是否是数据库连接"""
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute):
                # 检测类似 sqlite3.connect() 或 psycopg2.connect()
                if node.func.attr in ('connect', 'Connection'):
                    if isinstance(node.func.value, ast.Name):
                        return node.func.value.id.lower() in self.db_modules
        return False
    
    def _is_network_connection(self, node: ast.AST) -> bool:
        """检查是否是网络连接"""
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute):
                if node.func.attr in ('socket', 'connect', 'create_connection',
                                      'HTTPConnection', 'HTTPSConnection'):
                    if isinstance(node.func.value, ast.Name):
                        return node.func.value.id.lower() in self.network_modules
        return False
    
    def _var_is_closed(self, var_name: str, node: ast.AST) -> bool:
        """检查变量是否在节点范围内被关闭"""
        # 简化实现：检查是否有.close()调用
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                if isinstance(child.func, ast.Attribute):
                    if child.func.attr in self.close_methods:
                        if isinstance(child.func.value, ast.Name):
                            if child.func.value.id == var_name:
                                return True
        return False
    
    def _var_is_in_with(self, var_name: str, allocations: List[Dict]) -> bool:
        """检查变量是否在with语句中"""
        for alloc in allocations:
            if alloc.get("var_name") == var_name and alloc.get("in_with", False):
                return True
        return False
    
    def _detect_file_leaks(self, tree: ast.AST, code: str, file_path: str,
                           allocations: Dict[str, List]):
        """检测文件句柄泄漏"""
        for file_alloc in allocations["files"]:
            var_name = file_alloc["var_name"]
            node = file_alloc["node"]
            line_number = file_alloc["line_number"]
            
            # 检查是否在with语句中
            if file_alloc.get("in_with", False):
                continue
            
            # 检查是否有关闭
            # 简化：检查函数/模块范围内是否有.close()
            # 更完善的实现需要做控制流分析
            
            # 检查是否在同一个函数/类中有关闭
            parent_func = self._find_parent_function(node, tree)
            if parent_func:
                if not self._var_is_closed(var_name, parent_func):
                    pattern = self.resource_patterns["file_open"]
                    
                    self.add_issue(
                        issue_id="RES-001",
                        category="resource_leak",
                        severity="high",
                        line_number=line_number,
                        column=node.col_offset,
                        message=f"文件 '{var_name}' 可能未正确关闭",
                        explanation=pattern["explanation"],
                        suggestion="使用with语句自动管理文件关闭，或在finally块中显式关闭。",
                        code_snippet=self._get_code_snippet(code, line_number),
                        optimized_code="with open('file.txt') as f:\n    # 使用f\n# 自动关闭",
                        file_path=file_path
                    )
            
            # 检测直接调用open()但不赋值的情况
            if isinstance(node, ast.Expr) and self._is_file_open(node.value):
                self.add_issue(
                    issue_id="RES-002",
                    category="resource_leak",
                    severity="critical",
                    line_number=node.lineno,
                    column=node.col_offset,
                    message="调用open()但未保存返回值，文件句柄泄漏",
                    explanation=pattern["explanation"],
                    suggestion="将open()的返回值保存到变量，或使用with语句。",
                    code_snippet=self._get_code_snippet(code, node.lineno),
                    file_path=file_path
                )
    
    def _detect_db_connection_leaks(self, tree: ast.AST, code: str, file_path: str,
                                    allocations: Dict[str, List]):
        """检测数据库连接泄漏"""
        for conn_alloc in allocations["db_connections"]:
            var_name = conn_alloc["var_name"]
            node = conn_alloc["node"]
            line_number = conn_alloc["line_number"]
            
            # 检查是否在with语句中
            if conn_alloc.get("in_with", False):
                continue
            
            # 检查是否有关闭
            parent_func = self._find_parent_function(node, tree)
            if parent_func:
                if not self._var_is_closed(var_name, parent_func):
                    pattern = self.resource_patterns["db_connection"]
                    
                    self.add_issue(
                        issue_id="RES-003",
                        category="resource_leak",
                        severity="critical",
                        line_number=line_number,
                        column=node.col_offset,
                        message=f"数据库连接 '{var_name}' 可能未正确关闭",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, line_number),
                        file_path=file_path
                    )
    
    def _detect_network_leaks(self, tree: ast.AST, code: str, file_path: str,
                              allocations: Dict[str, List]):
        """检测网络连接泄漏"""
        for conn_alloc in allocations["network_connections"]:
            var_name = conn_alloc["var_name"]
            node = conn_alloc["node"]
            line_number = conn_alloc["line_number"]
            
            # 检查是否在with语句中
            if conn_alloc.get("in_with", False):
                continue
            
            # 检查是否有关闭
            parent_func = self._find_parent_function(node, tree)
            if parent_func:
                if not self._var_is_closed(var_name, parent_func):
                    pattern = self.resource_patterns["network_connection"]
                    
                    self.add_issue(
                        issue_id="RES-004",
                        category="resource_leak",
                        severity="high",
                        line_number=line_number,
                        column=node.col_offset,
                        message=f"网络连接 '{var_name}' 可能未正确关闭",
                        explanation=pattern["explanation"],
                        suggestion=pattern["suggestion"],
                        code_snippet=self._get_code_snippet(code, line_number),
                        file_path=file_path
                    )
    
    def _detect_thread_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测线程管理问题"""
        for node in ast.walk(tree):
            # 检测Thread创建但没有join
            if isinstance(node, ast.Assign):
                if isinstance(node.value, ast.Call):
                    if isinstance(node.value.func, ast.Attribute):
                        if node.value.func.attr == 'Thread':
                            # 可能是threading.Thread()
                            for target in node.targets:
                                if isinstance(target, ast.Name):
                                    var_name = target.id
                                    
                                    # 检查是否有join调用
                                    parent_func = self._find_parent_function(node, tree)
                                    if parent_func:
                                        has_join = False
                                        for child in ast.walk(parent_func):
                                            if isinstance(child, ast.Call):
                                                if isinstance(child.func, ast.Attribute):
                                                    if child.func.attr == 'join':
                                                        if isinstance(child.func.value, ast.Name):
                                                            if child.func.value.id == var_name:
                                                                has_join = True
                                                                break
                                        
                                        if not has_join:
                                            pattern = self.resource_patterns["thread_management"]
                                            
                                            self.add_issue(
                                                issue_id="RES-005",
                                                category="resource_leak",
                                                severity="medium",
                                                line_number=node.lineno,
                                                column=node.col_offset,
                                                message=f"线程 '{var_name}' 未调用join()",
                                                explanation=pattern["explanation"],
                                                suggestion=pattern["suggestion"],
                                                code_snippet=self._get_code_snippet(code, node.lineno),
                                                file_path=file_path
                                            )
            
            # 检测守护线程
            if isinstance(node, ast.keyword):
                if node.arg == 'daemon' and isinstance(node.value, ast.Constant):
                    if node.value.value is True:
                        self.add_issue(
                            issue_id="RES-006",
                            category="resource_leak",
                            severity="low",
                            line_number=node.lineno,
                            column=node.col_offset,
                            message="使用守护线程(daemon=True)",
                            explanation="守护线程在主线程结束时会被突然终止，"
                                      "可能导致资源未正确释放或数据不一致。",
                            suggestion="考虑使用非守护线程并正确使用join()，"
                                      "或使用concurrent.futures模块。",
                            code_snippet=self._get_code_snippet(code, node.lineno),
                            file_path=file_path
                        )
    
    def _detect_context_manager_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测上下文管理器使用问题"""
        for node in ast.walk(tree):
            # 检测with语句但没有使用as（可能是笔误）
            if isinstance(node, ast.With):
                for item in node.items:
                    if item.optional_vars is None:
                        # 检查上下文表达式是否需要as
                        if isinstance(item.context_expr, ast.Call):
                            # 检测open()没有as
                            if self._is_file_open(item.context_expr):
                                self.add_issue(
                                    issue_id="RES-007",
                                    category="resource_leak",
                                    severity="medium",
                                    line_number=node.lineno,
                                    column=node.col_offset,
                                    message="with语句中未使用as捕获资源引用",
                                    explanation="虽然with语句会自动管理资源生命周期，"
                                              "但如果没有使用as捕获引用，可能无法正确使用资源。",
                                    suggestion="使用as关键字捕获资源引用：with open(...) as f:",
                                    code_snippet=self._get_code_snippet(code, node.lineno),
                                    file_path=file_path
                                )
        
        # 检测在with块外部关闭资源
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Attribute):
                    if node.func.attr == 'close':
                        if isinstance(node.func.value, ast.Name):
                            var_name = node.func.value.id
                            
                            # 检查这个变量是否在with语句中定义
                            # 简化检查：查找with语句
                            for with_node in ast.walk(tree):
                                if isinstance(with_node, ast.With):
                                    for item in with_node.items:
                                        if item.optional_vars:
                                            if isinstance(item.optional_vars, ast.Name):
                                                if item.optional_vars.id == var_name:
                                                    # 在with块外关闭
                                                    self.add_issue(
                                                        issue_id="RES-008",
                                                        category="resource_leak",
                                                        severity="low",
                                                        line_number=node.lineno,
                                                        column=node.col_offset,
                                                        message="在with语句外手动关闭资源",
                                                        explanation="with语句会自动关闭资源，"
                                                                  "手动关闭是多余的，而且可能导致问题。",
                                                        suggestion="移除手动的close()调用。",
                                                        code_snippet=self._get_code_snippet(code, node.lineno),
                                                        file_path=file_path
                                                    )
    
    def _detect_finally_issues(self, tree: ast.AST, code: str, file_path: str):
        """检测finally块中的资源释放问题"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Try):
                # 检查是否有finally块
                if node.finalbody:
                    # 检查try块中的资源分配
                    for try_node in ast.walk(node):
                        if isinstance(try_node, ast.Assign):
                            if self._is_file_open(try_node.value):
                                # 检查finally块中是否有关闭
                                has_close = False
                                for finally_node in node.finalbody:
                                    if self._has_close_call(finally_node, try_node):
                                        has_close = True
                                        break
                                
                                if not has_close:
                                    self.add_issue(
                                        issue_id="RES-009",
                                        category="resource_leak",
                                        severity="medium",
                                        line_number=try_node.lineno,
                                        column=try_node.col_offset,
                                        message="try块中分配资源但finally块中未释放",
                                        explanation="如果在try块中分配资源，应该在finally块中释放，"
                                                  "以确保无论是否发生异常，资源都能正确释放。",
                                        suggestion="在finally块中添加资源释放代码，或使用with语句。",
                                        code_snippet=self._get_code_snippet(code, try_node.lineno),
                                        file_path=file_path
                                    )
    
    def _find_parent_function(self, target_node: ast.AST, tree: ast.AST) -> Optional[ast.FunctionDef]:
        """查找包含目标节点的函数"""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 检查目标节点是否在这个函数中
                # 简化检查：比较行号
                if node.lineno <= target_node.lineno:
                    # 检查是否有更高层的函数
                    # 简化实现：返回第一个包含的函数
                    return node
        return None
    
    def _has_close_call(self, node: ast.AST, assign_node: ast.Assign) -> bool:
        """检查节点中是否有关闭调用"""
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                if isinstance(child.func, ast.Attribute):
                    if child.func.attr in self.close_methods:
                        return True
        return False
