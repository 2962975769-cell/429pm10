"""
基础测试
========

测试核心功能的基本用例。
"""

import unittest
import sys
import os
from pathlib import Path

# 添加项目路径到 sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from code_optimizer.config import Config, get_config, AnalysisLevel, SeverityLevel
from code_optimizer.utils import CodeParser, FileHandler, StatisticsCalculator
from code_optimizer.analyzer.static_analyzer import StaticAnalyzer, BaseDetector, CodeStructureAnalyzer


class TestConfig(unittest.TestCase):
    """测试配置模块"""
    
    def test_default_config(self):
        """测试默认配置"""
        config = get_config()
        self.assertIsNotNone(config)
        self.assertEqual(config.analysis_level, AnalysisLevel.STANDARD)
    
    def test_analysis_levels(self):
        """测试不同分析级别"""
        for level_name in ['basic', 'standard', 'advanced', 'aggressive']:
            config = get_config(level_name)
            self.assertIsNotNone(config)
    
    def test_severity_levels(self):
        """测试严重程度级别"""
        levels = [SeverityLevel.LOW, SeverityLevel.MEDIUM, 
                  SeverityLevel.HIGH, SeverityLevel.CRITICAL]
        for level in levels:
            self.assertIsNotNone(level.value)


class TestCodeParser(unittest.TestCase):
    """测试代码解析器"""
    
    def test_parse_valid_code(self):
        """测试解析有效代码"""
        code = """
def hello():
    print("Hello, World!")
        """
        tree = CodeParser.parse_code(code)
        self.assertIsNotNone(tree)
    
    def test_parse_invalid_code(self):
        """测试解析无效代码"""
        code = """
def hello(
    print("Hello, World!")
        """
        tree = CodeParser.parse_code(code)
        self.assertIsNone(tree)
    
    def test_get_functions(self):
        """测试获取函数定义"""
        code = """
def func1():
    pass

def func2():
    pass
        """
        tree = CodeParser.parse_code(code)
        functions = CodeParser.get_function_definitions(tree)
        self.assertEqual(len(functions), 2)
        self.assertEqual(functions[0].name, 'func1')
        self.assertEqual(functions[1].name, 'func2')
    
    def test_get_classes(self):
        """测试获取类定义"""
        code = """
class MyClass:
    pass

class AnotherClass:
    pass
        """
        tree = CodeParser.parse_code(code)
        classes = CodeParser.get_class_definitions(tree)
        self.assertEqual(len(classes), 2)


class TestFileHandler(unittest.TestCase):
    """测试文件处理器"""
    
    def test_is_python_file(self):
        """测试判断Python文件"""
        self.assertTrue(FileHandler.is_python_file('test.py'))
        self.assertTrue(FileHandler.is_python_file('/path/to/file.py'))
        self.assertFalse(FileHandler.is_python_file('test.txt'))
        self.assertFalse(FileHandler.is_python_file('test.pyc'))
    
    def test_get_file_info(self):
        """测试获取文件信息"""
        # 使用当前测试文件
        test_file = Path(__file__)
        info = FileHandler.get_file_info(str(test_file))
        
        self.assertIsNotNone(info)
        self.assertTrue(info['is_python'])
        self.assertEqual(info['extension'], '.py')


class TestStatisticsCalculator(unittest.TestCase):
    """测试统计计算器"""
    
    def test_calculate_loc(self):
        """测试计算行数统计"""
        code = """
# 这是一个注释
def hello():
    \"\"\"这是文档字符串\"\"\"
    print("Hello")
    return

# 空行

"""
        stats = StatisticsCalculator.calculate_loc(code)
        
        self.assertGreater(stats['total_lines'], 0)
        self.assertGreater(stats['code_lines'], 0)
    
    def test_calculate_complexity(self):
        """测试计算复杂度"""
        code = """
def test_func():
    if True:
        for i in range(10):
            if i > 5:
                print(i)
"""
        tree = CodeParser.parse_code(code)
        complexity = StatisticsCalculator.calculate_complexity(tree)
        
        self.assertGreater(complexity['total_functions'], 0)
        self.assertGreater(complexity['total_loops'], 0)
        self.assertGreater(complexity['total_conditionals'], 0)


class TestBaseDetector(unittest.TestCase):
    """测试检测器基类"""
    
    def test_add_issue(self):
        """测试添加问题"""
        config = get_config()
        detector = BaseDetector(config)
        
        detector.add_issue(
            issue_id="TEST-001",
            category="performance",
            severity="medium",
            line_number=10,
            column=0,
            message="测试问题",
            explanation="这是一个测试问题",
            suggestion="这是建议",
            code_snippet="test code"
        )
        
        self.assertEqual(len(detector.issues), 1)
        self.assertEqual(detector.issues[0].issue_id, "TEST-001")


class TestCodeStructureAnalyzer(unittest.TestCase):
    """测试代码结构分析器"""
    
    def test_analyze_simple_code(self):
        """测试分析简单代码"""
        code = """
class MyClass:
    def method1(self):
        pass
    
    def method2(self):
        pass

def func1():
    pass

def func2():
    pass
"""
        config = get_config()
        analyzer = CodeStructureAnalyzer(config)
        tree = CodeParser.parse_code(code)
        
        result = analyzer.analyze(tree, code)
        
        self.assertEqual(len(result['classes']), 1)
        self.assertEqual(len(result['functions']), 2)


class TestStaticAnalyzer(unittest.TestCase):
    """测试静态分析器"""
    
    def test_analyze_code(self):
        """测试分析代码"""
        code = """
def hello():
    print("Hello, World!")
"""
        config = get_config()
        analyzer = StaticAnalyzer(config)
        
        result = analyzer.analyze_code(code)
        
        self.assertIsNotNone(result)
        self.assertEqual(result.file_path, "<string>")


if __name__ == '__main__':
    unittest.main()
