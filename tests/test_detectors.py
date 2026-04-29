"""
检测器测试
==========

测试各个检测器的功能。
"""

import unittest
import sys
import os
from pathlib import Path

# 添加项目路径到 sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from code_optimizer.config import get_config
from code_optimizer.utils import CodeParser
from code_optimizer.detectors import (
    PerformanceDetector,
    ResourceLeakDetector,
    ErrorDetector,
    CodeQualityDetector
)


class TestPerformanceDetector(unittest.TestCase):
    """测试性能检测器"""
    
    def setUp(self):
        """设置测试"""
        self.config = get_config()
        self.detector = PerformanceDetector(self.config)
    
    def test_detect_loop_string_concat(self):
        """检测循环中的字符串拼接"""
        code = """
def concat_items(items):
    result = ""
    for item in items:
        result += str(item)
    return result
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        # 应该检测到字符串拼接问题
        string_issues = [i for i in issues if "字符串拼接" in i.message or "string" in i.message.lower()]
        # 或者检查问题ID
        perf_issues = [i for i in issues if i.issue_id.startswith("PERF")]
        
        self.assertGreater(len(perf_issues), 0)
    
    def test_detect_loop_append(self):
        """检测循环中的append"""
        code = """
def process_items(items):
    result = []
    for item in items:
        result.append(item * 2)
    return result
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        perf_issues = [i for i in issues if i.issue_id.startswith("PERF")]
        self.assertGreater(len(perf_issues), 0)
    
    def test_detect_nested_loops(self):
        """检测嵌套循环"""
        code = """
def find_matches(list_a, list_b):
    matches = []
    for a in list_a:
        for b in list_b:
            if a == b:
                matches.append(a)
    return matches
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        perf_issues = [i for i in issues if i.issue_id.startswith("PERF")]
        self.assertGreater(len(perf_issues), 0)
    
    def test_detect_regex_in_loop(self):
        """检测循环中编译正则表达式"""
        code = """
import re

def process_texts(texts, pattern):
    results = []
    for text in texts:
        compiled = re.compile(pattern)
        results.append(compiled.findall(text))
    return results
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        perf_issues = [i for i in issues if i.issue_id.startswith("PERF")]
        self.assertGreater(len(perf_issues), 0)
    
    def test_detect_import_in_function(self):
        """检测函数内部导入"""
        code = """
def process_data(data):
    import json
    return json.dumps(data)
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        perf_issues = [i for i in issues if i.issue_id.startswith("PERF")]
        self.assertGreater(len(perf_issues), 0)


class TestResourceLeakDetector(unittest.TestCase):
    """测试资源泄漏检测器"""
    
    def setUp(self):
        """设置测试"""
        self.config = get_config()
        self.detector = ResourceLeakDetector(self.config)
    
    def test_detect_file_not_closed(self):
        """检测文件未关闭"""
        code = """
def read_file(filepath):
    f = open(filepath, 'r')
    content = f.read()
    # 忘记关闭文件
    return content
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        resource_issues = [i for i in issues if i.issue_id.startswith("RES")]
        self.assertGreater(len(resource_issues), 0)
    
    def test_detect_bare_except(self):
        """检测裸except"""
        # 注意：裸except在错误检测器中检测
        pass


class TestErrorDetector(unittest.TestCase):
    """测试错误检测器"""
    
    def setUp(self):
        """设置测试"""
        self.config = get_config()
        self.detector = ErrorDetector(self.config)
    
    def test_detect_bare_except(self):
        """检测裸except"""
        code = """
def risky_operation():
    try:
        do_something()
    except:  # 裸except！
        pass
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        error_issues = [i for i in issues if i.issue_id.startswith("ERR")]
        self.assertGreater(len(error_issues), 0)
    
    def test_detect_mutable_default(self):
        """检测可变默认参数"""
        code = """
def add_item(item, items=[]):  # 可变默认参数！
    items.append(item)
    return items
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        error_issues = [i for i in issues if i.issue_id.startswith("ERR")]
        self.assertGreater(len(error_issues), 0)
    
    def test_detect_none_comparison(self):
        """检测使用==比较None"""
        code = """
def check_value(value):
    if value == None:  # 应该使用 is None
        return "empty"
    return value
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        error_issues = [i for i in issues if i.issue_id.startswith("ERR")]
        self.assertGreater(len(error_issues), 0)
    
    def test_detect_silent_exception(self):
        """检测静默异常处理"""
        code = """
def process_data(data):
    try:
        risky_operation(data)
    except ValueError:
        pass  # 静默忽略！
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        error_issues = [i for i in issues if i.issue_id.startswith("ERR")]
        self.assertGreater(len(error_issues), 0)
    
    def test_detect_return_in_finally(self):
        """检测finally块中的return"""
        code = """
def risky_func():
    try:
        result = do_something()
        return result
    finally:
        return "override"  # 问题！
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        error_issues = [i for i in issues if i.issue_id.startswith("ERR")]
        self.assertGreater(len(error_issues), 0)


class TestCodeQualityDetector(unittest.TestCase):
    """测试代码质量检测器"""
    
    def setUp(self):
        """设置测试"""
        self.config = get_config()
        self.detector = CodeQualityDetector(self.config)
    
    def test_detect_long_line(self):
        """检测过长的行"""
        code = 'x = 1 + 2 + 3 + 4 + 5 + 6 + 7 + 8 + 9 + 10 + 11 + 12 + 13 + 14 + 15 + 16 + 17 + 18 + 19 + 20'
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        quality_issues = [i for i in issues if i.issue_id.startswith("QUAL")]
        self.assertGreater(len(quality_issues), 0)
    
    def test_detect_naming_issues(self):
        """检测命名规范问题"""
        code = """
class myClass:  # 应该是 MyClass
    def ProcessData(self):  # 应该是 process_data
        pass

def MyFunction():  # 应该是 my_function
    pass
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        quality_issues = [i for i in issues if i.issue_id.startswith("QUAL")]
        self.assertGreater(len(quality_issues), 0)
    
    def test_detect_print_statements(self):
        """检测调试print语句"""
        code = """
def debug_func(data):
    print(f"Data: {data}")
    result = process(data)
    print(f"Result: {result}")
    return result
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        quality_issues = [i for i in issues if i.issue_id.startswith("QUAL")]
        self.assertGreater(len(quality_issues), 0)
    
    def test_detect_todo_comments(self):
        """检测TODO注释"""
        code = """
# TODO: 重构这个函数
# FIXME: 修复边界条件
def process_data(data):
    # TODO: 优化算法
    pass
"""
        tree = CodeParser.parse_code(code)
        issues = self.detector.detect(tree, code, "test.py")
        
        quality_issues = [i for i in issues if i.issue_id.startswith("QUAL")]
        self.assertGreater(len(quality_issues), 0)


class TestIntegration(unittest.TestCase):
    """集成测试"""
    
    def test_sample_bad_code(self):
        """测试示例坏代码"""
        sample_path = Path(__file__).parent.parent / "examples" / "sample_bad_code.py"
        
        if sample_path.exists():
            with open(sample_path, 'r', encoding='utf-8') as f:
                code = f.read()
            
            tree = CodeParser.parse_code(code)
            self.assertIsNotNone(tree)
            
            # 测试性能检测器
            perf_detector = PerformanceDetector(get_config())
            perf_issues = perf_detector.detect(tree, code, str(sample_path))
            
            # 测试错误检测器
            error_detector = ErrorDetector(get_config())
            error_issues = error_detector.detect(tree, code, str(sample_path))
            
            # 应该检测到一些问题
            print(f"性能问题: {len(perf_issues)}")
            print(f"错误问题: {len(error_issues)}")
            
            # 至少应该有一些问题
            self.assertGreater(len(perf_issues) + len(error_issues), 0)
    
    def test_sample_good_code(self):
        """测试示例好代码"""
        sample_path = Path(__file__).parent.parent / "examples" / "sample_good_code.py"
        
        if sample_path.exists():
            with open(sample_path, 'r', encoding='utf-8') as f:
                code = f.read()
            
            tree = CodeParser.parse_code(code)
            self.assertIsNotNone(tree)
            
            # 好代码应该检测到较少的问题
            # 这不是严格的测试，只是验证检测器能正常工作
            perf_detector = PerformanceDetector(get_config())
            perf_issues = perf_detector.detect(tree, code, str(sample_path))
            
            print(f"好代码的性能问题: {len(perf_issues)}")


if __name__ == '__main__':
    unittest.main()
