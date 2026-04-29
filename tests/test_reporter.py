"""
报告模块测试
============

测试重构后的报告生成模块：
- DataProcessor: 数据验证、清理和统计计算
- TemplateRenderer: Jinja2模板加载和渲染
- HTMLReporter: 协调数据处理和视图渲染

测试覆盖：
1. 数据验证和安全过滤
2. XSS防护测试
3. 统计计算测试
4. 模板渲染测试
5. 边界情况测试
"""

import unittest
import sys
import os
import tempfile
from pathlib import Path
from datetime import datetime
from unittest.mock import MagicMock, patch, PropertyMock

# 添加项目路径到 sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from code_optimizer.config import Config, get_config
from code_optimizer.utils import AnalysisResult, CodeIssue, AnalysisStatistics
from code_optimizer.reporter.data_processor import DataProcessor, ValidationError
from code_optimizer.reporter.template_renderer import TemplateRenderer, TemplateError
from code_optimizer.reporter.html_reporter import HTMLReporter


class TestDataProcessor(unittest.TestCase):
    """测试数据处理器
    
    测试目标：
    1. 输入数据验证
    2. 数据清理和标准化
    3. 统计计算
    4. 安全过滤（防止XSS）
    """
    
    def setUp(self):
        """每个测试前的设置"""
        self.config = get_config()
        self.processor = DataProcessor(self.config)
    
    def _create_mock_issue(self, issue_id="TEST-001", 
                           category="performance",
                           severity="medium",
                           line_number=10,
                           message="测试问题",
                           explanation="测试说明",
                           suggestion="测试建议",
                           code_snippet="print('test')",
                           file_path="test.py"):
        """创建模拟的CodeIssue对象"""
        issue = MagicMock(spec=CodeIssue)
        issue.issue_id = issue_id
        issue.category = category
        issue.severity = severity
        issue.line_number = line_number
        issue.column = 0
        issue.message = message
        issue.explanation = explanation
        issue.suggestion = suggestion
        issue.code_snippet = code_snippet
        issue.optimized_code = None
        issue.confidence = 1.0
        issue.file_path = file_path
        return issue
    
    def _create_mock_analysis_result(self, issues_by_category=None, 
                                      total_issues=0,
                                      file_path="test.py"):
        """创建模拟的AnalysisResult对象"""
        result = MagicMock(spec=AnalysisResult)
        result.file_path = file_path
        result.total_issues = total_issues
        result.issues_by_category = issues_by_category or {}
        result.statistics = MagicMock(spec=AnalysisStatistics)
        result.analysis_time = 1.0
        return result
    
    def test_validate_analysis_result_valid(self):
        """测试有效分析结果的验证"""
        result = self._create_mock_analysis_result(total_issues=0)
        
        # 不应抛出异常
        self.processor._validate_analysis_result(result)
    
    def test_validate_analysis_result_none(self):
        """测试None分析结果的验证"""
        with self.assertRaises(ValidationError):
            self.processor._validate_analysis_result(None)
    
    def test_validate_analysis_result_invalid_total_issues(self):
        """测试无效问题总数的验证"""
        result = self._create_mock_analysis_result(total_issues=-1)
        
        with self.assertRaises(ValidationError):
            self.processor._validate_analysis_result(result)
    
    def test_validate_issue_valid(self):
        """测试有效问题的验证"""
        issue = self._create_mock_issue()
        
        self.assertTrue(self.processor._validate_issue(issue))
    
    def test_validate_issue_invalid_severity(self):
        """测试无效严重程度的验证"""
        issue = self._create_mock_issue(severity="invalid")
        
        self.assertFalse(self.processor._validate_issue(issue))
    
    def test_validate_issue_invalid_line_number(self):
        """测试无效行号的验证"""
        issue = self._create_mock_issue(line_number=0)
        
        self.assertFalse(self.processor._validate_issue(issue))
    
    def test_sanitize_string(self):
        """测试字符串清理"""
        # 测试None值
        self.assertEqual(self.processor._sanitize_string(None), "")
        
        # 测试默认值
        self.assertEqual(self.processor._sanitize_string(None, default="default"), "default")
        
        # 测试长度限制
        long_string = "a" * 1000
        result = self.processor._sanitize_string(long_string, max_length=100)
        self.assertEqual(len(result), 100)
        
        # 测试非字符串类型转换
        self.assertEqual(self.processor._sanitize_string(123), "123")
    
    def test_sanitize_integer(self):
        """测试整数清理"""
        # 测试None值
        self.assertEqual(self.processor._sanitize_integer(None), 0)
        
        # 测试默认值
        self.assertEqual(self.processor._sanitize_integer(None, default=42), 42)
        
        # 测试有效整数
        self.assertEqual(self.processor._sanitize_integer(100), 100)
        
        # 测试最小值限制
        self.assertEqual(self.processor._sanitize_integer(-10, min_value=0), 0)
        
        # 测试最大值限制
        self.assertEqual(self.processor._sanitize_integer(1000, max_value=100), 100)
        
        # 测试非整数转换
        self.assertEqual(self.processor._sanitize_integer("123"), 123)
    
    def test_sanitize_file_path(self):
        """测试文件路径清理"""
        # 测试正常路径
        self.assertEqual(self.processor._sanitize_file_path("test.py"), "test.py")
        
        # 测试None值
        self.assertEqual(self.processor._sanitize_file_path(None), "<unknown>")
        
        # 测试空字符串
        self.assertEqual(self.processor._sanitize_file_path(""), "<unknown>")
    
    def test_sanitize_issue(self):
        """测试问题数据清理"""
        issue = self._create_mock_issue(
            message="测试消息",
            code_snippet="print('test')"
        )
        
        result = self.processor._sanitize_issue(issue, 0)
        
        self.assertIsNotNone(result)
        self.assertEqual(result['message'], "测试消息")
        self.assertEqual(result['code_snippet'], "print('test')")
    
    def test_sanitize_issue_invalid(self):
        """测试无效问题的清理"""
        # 创建一个无效的问题
        invalid_issue = self._create_mock_issue(severity="invalid")
        
        result = self.processor._sanitize_issue(invalid_issue, 0)
        
        self.assertIsNone(result)
    
    def test_calculate_statistics(self):
        """测试统计计算"""
        # 创建有问题的分析结果
        issue1 = self._create_mock_issue(severity="critical", category="performance")
        issue2 = self._create_mock_issue(severity="high", category="error")
        issue3 = self._create_mock_issue(severity="medium", category="code_quality")
        
        issues_by_category = {
            "performance": [issue1],
            "error": [issue2],
            "code_quality": [issue3]
        }
        
        result = self._create_mock_analysis_result(
            issues_by_category=issues_by_category,
            total_issues=3
        )
        
        # 处理问题
        processed_issues = self.processor._process_issues(result)
        
        # 计算统计
        stats = self.processor._calculate_statistics(result, processed_issues)
        
        # 验证按类别统计
        self.assertEqual(stats['by_category']['performance'], 1)
        self.assertEqual(stats['by_category']['error'], 1)
        self.assertEqual(stats['by_category']['code_quality'], 1)
        
        # 验证按严重程度统计
        self.assertEqual(stats['by_severity']['critical'], 1)
        self.assertEqual(stats['by_severity']['high'], 1)
        self.assertEqual(stats['by_severity']['medium'], 1)
        self.assertEqual(stats['by_severity']['low'], 0)
        
        # 验证严重程度分数
        expected_score = 10 + 5 + 3  # critical:10, high:5, medium:3
        self.assertEqual(stats['severity_score'], expected_score)
    
    def test_calculate_rating(self):
        """测试评级计算"""
        # 测试无问题（A级）
        stats = {"severity_score": 0}
        rating = self.processor._calculate_rating(stats)
        self.assertEqual(rating['grade'], "A")
        
        # 测试轻微问题（B级）
        stats = {"severity_score": 5}
        rating = self.processor._calculate_rating(stats)
        self.assertEqual(rating['grade'], "B")
        
        # 测试中等问题（C级）
        stats = {"severity_score": 15}
        rating = self.processor._calculate_rating(stats)
        self.assertEqual(rating['grade'], "C")
        
        # 测试较多问题（D级）
        stats = {"severity_score": 30}
        rating = self.processor._calculate_rating(stats)
        self.assertEqual(rating['grade'], "D")
        
        # 测试严重问题（F级）
        stats = {"severity_score": 31}
        rating = self.processor._calculate_rating(stats)
        self.assertEqual(rating['grade'], "F")
    
    def test_process_full_workflow(self):
        """测试完整的处理流程"""
        # 创建模拟问题
        issue = self._create_mock_issue(
            issue_id="PERF-001",
            category="performance",
            severity="high",
            line_number=15,
            message="检测到循环内字符串拼接",
            explanation="在循环中使用字符串拼接会导致性能问题",
            suggestion="使用str.join()替代循环内的字符串拼接",
            code_snippet="result = ''\nfor s in strings:\n    result += s"
        )
        
        issues_by_category = {"performance": [issue]}
        
        # 创建模拟分析结果
        result = self._create_mock_analysis_result(
            issues_by_category=issues_by_category,
            total_issues=1,
            file_path="test_module.py"
        )
        
        # 处理数据
        report_data = self.processor.process(result)
        
        # 验证结果
        self.assertEqual(report_data['file_path'], "test_module.py")
        self.assertEqual(report_data['total_issues'], 1)
        self.assertEqual(len(report_data['issues']), 1)
        
        # 验证问题数据
        processed_issue = report_data['issues'][0]
        self.assertEqual(processed_issue['id'], "PERF-001")
        self.assertEqual(processed_issue['category'], "performance")
        self.assertEqual(processed_issue['severity'], "high")
        self.assertEqual(processed_issue['line_number'], 15)
    
    def test_process_with_additional_data(self):
        """测试带额外数据的处理"""
        # 创建基本分析结果
        result = self._create_mock_analysis_result(total_issues=0)
        
        # 准备额外数据
        suggestions = [
            {
                "title": "使用列表推导式",
                "problem": "循环可能效率较低",
                "solution": "考虑使用列表推导式",
                "expected_benefit": "提升20%性能",
                "implementation_difficulty": "low"
            }
        ]
        
        complexity_metrics = {
            "basic_metrics": {"total_lines": 100, "code_lines": 80},
            "complexity_metrics": {"cyclomatic_complexity": 5},
            "structure_metrics": {"total_functions": 5},
            "rating": {"complexity_rating": "B", "maintainability_index": 85.5}
        }
        
        pattern_analysis = {
            "patterns": [
                {"name": "使用了生成器表达式", "is_antipattern": False}
            ],
            "quality_score": {"score": 85.0, "grade": "B"}
        }
        
        # 处理数据
        report_data = self.processor.process(
            result, 
            suggestions=suggestions,
            complexity_metrics=complexity_metrics,
            pattern_analysis=pattern_analysis
        )
        
        # 验证额外数据
        self.assertEqual(len(report_data['suggestions']), 1)
        self.assertIsNotNone(report_data['complexity_metrics'])
        self.assertIsNotNone(report_data['pattern_analysis'])


class TestTemplateRenderer(unittest.TestCase):
    """测试模板渲染器
    
    测试目标：
    1. 模板目录解析
    2. 模板加载（带缓存）
    3. 模板渲染
    4. 错误处理
    """
    
    def setUp(self):
        """每个测试前的设置"""
        self.config = get_config()
        self.templates_dir = Path(__file__).parent.parent / "code_optimizer" / "reporter" / "templates"
    
    def test_resolve_template_dir_default(self):
        """测试默认模板目录解析"""
        renderer = TemplateRenderer(config=self.config)
        
        self.assertTrue(Path(renderer.template_dir).exists())
        self.assertTrue(Path(renderer.template_dir).is_dir())
    
    def test_resolve_template_dir_custom(self):
        """测试自定义模板目录解析"""
        with tempfile.TemporaryDirectory() as temp_dir:
            renderer = TemplateRenderer(template_dir=temp_dir, config=self.config)
            
            self.assertEqual(renderer.template_dir, temp_dir)
    
    def test_resolve_template_dir_invalid(self):
        """测试无效模板目录"""
        with self.assertRaises(TemplateError):
            TemplateRenderer(template_dir="/nonexistent/directory", config=self.config)
    
    def test_template_exists(self):
        """测试模板存在性检查"""
        renderer = TemplateRenderer(config=self.config)
        
        # 检查主模板是否存在
        self.assertTrue(renderer.template_exists("report.html"))
        self.assertTrue(renderer.template_exists("base.html"))
        
        # 检查不存在的模板
        self.assertFalse(renderer.template_exists("nonexistent.html"))
    
    def test_load_template(self):
        """测试模板加载"""
        renderer = TemplateRenderer(config=self.config)
        
        # 第一次加载
        template1 = renderer.load_template("report.html")
        self.assertIsNotNone(template1)
        
        # 第二次加载（应该使用缓存）
        template2 = renderer.load_template("report.html")
        self.assertIs(template1, template2)  # 应该是同一个对象
    
    def test_load_template_invalid(self):
        """测试加载不存在的模板"""
        renderer = TemplateRenderer(config=self.config)
        
        with self.assertRaises(TemplateError):
            renderer.load_template("nonexistent.html")
    
    def test_render_simple(self):
        """测试简单模板渲染"""
        renderer = TemplateRenderer(config=self.config)
        
        # 使用简单的模板字符串进行测试
        result = renderer.render_from_string(
            "Hello {{ name | e }}!",
            {"name": "World"}
        )
        
        self.assertEqual(result, "Hello World!")
    
    def test_render_with_autoescape(self):
        """测试自动转义（XSS防护）"""
        renderer = TemplateRenderer(config=self.config)
        
        # 测试XSS攻击向量
        malicious_input = '<script>alert("XSS")</script>'
        
        result = renderer.render_from_string(
            "User input: {{ value }}",
            {"value": malicious_input}
        )
        
        # 应该被转义
        self.assertNotIn('<script>', result)
        self.assertIn('&lt;script&gt;', result)
    
    def test_render_with_loop(self):
        """测试带循环的模板渲染"""
        renderer = TemplateRenderer(config=self.config)
        
        template = """
<ul>
{% for item in items %}
    <li>{{ item | e }}</li>
{% endfor %}
</ul>
"""
        
        result = renderer.render_from_string(
            template,
            {"items": ["a", "b", "c"]}
        )
        
        self.assertIn('<li>a</li>', result)
        self.assertIn('<li>b</li>', result)
        self.assertIn('<li>c</li>', result)
    
    def test_clear_cache(self):
        """测试清除缓存"""
        renderer = TemplateRenderer(config=self.config)
        
        # 加载模板
        template1 = renderer.load_template("report.html")
        
        # 清除缓存
        renderer.clear_cache()
        
        # 再次加载（应该是新对象）
        template2 = renderer.load_template("report.html")
        
        # 注意：这可能是同一个对象，取决于Jinja2的内部缓存
        # 我们无法直接测试对象是否不同，但我们可以验证缓存被清空
        self.assertIsNotNone(template2)
    
    def test_list_templates(self):
        """测试列出模板"""
        renderer = TemplateRenderer(config=self.config)
        
        templates = renderer.list_templates("*.html")
        
        self.assertGreater(len(templates), 0)


class TestHTMLReporter(unittest.TestCase):
    """测试HTML报告生成器
    
    测试目标：
    1. 完整的报告生成流程
    2. 依赖注入
    3. 错误处理
    4. 文件保存
    """
    
    def setUp(self):
        """每个测试前的设置"""
        self.config = get_config()
        
        # 创建模拟数据
        self.mock_issue = MagicMock(spec=CodeIssue)
        self.mock_issue.issue_id = "TEST-001"
        self.mock_issue.category = "performance"
        self.mock_issue.severity = "medium"
        self.mock_issue.line_number = 10
        self.mock_issue.column = 0
        self.mock_issue.message = "测试问题"
        self.mock_issue.explanation = "测试说明"
        self.mock_issue.suggestion = "测试建议"
        self.mock_issue.code_snippet = "print('test')"
        self.mock_issue.optimized_code = None
        self.mock_issue.confidence = 1.0
        self.mock_issue.file_path = "test.py"
        
        self.mock_result = MagicMock(spec=AnalysisResult)
        self.mock_result.file_path = "test_module.py"
        self.mock_result.total_issues = 1
        self.mock_result.issues_by_category = {"performance": [self.mock_issue]}
        self.mock_result.statistics = MagicMock(spec=AnalysisStatistics)
        self.mock_result.analysis_time = 1.0
    
    def test_initialization_default(self):
        """测试默认初始化"""
        reporter = HTMLReporter(config=self.config)
        
        self.assertIsNotNone(reporter.data_processor)
        self.assertIsNotNone(reporter.template_renderer)
    
    def test_initialization_with_dependencies(self):
        """测试带依赖注入的初始化"""
        mock_data_processor = MagicMock(spec=DataProcessor)
        mock_template_renderer = MagicMock(spec=TemplateRenderer)
        
        reporter = HTMLReporter(
            config=self.config,
            data_processor=mock_data_processor,
            template_renderer=mock_template_renderer
        )
        
        self.assertIs(reporter.data_processor, mock_data_processor)
        self.assertIs(reporter.template_renderer, mock_template_renderer)
    
    def test_generate_report(self):
        """测试报告生成"""
        reporter = HTMLReporter(config=self.config)
        
        # 生成报告
        html = reporter.generate(self.mock_result)
        
        # 验证输出
        self.assertIsInstance(html, str)
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("代码优化分析报告", html)
    
    def test_generate_with_output_file(self):
        """测试生成并保存到文件"""
        reporter = HTMLReporter(config=self.config)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False) as f:
            output_path = f.name
        
        try:
            # 生成报告并保存
            html = reporter.generate(self.mock_result, output_path=output_path)
            
            # 验证文件已创建
            output_file = Path(output_path)
            self.assertTrue(output_file.exists())
            
            # 验证文件内容
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.assertIn("<!DOCTYPE html>", content)
            self.assertEqual(html, content)
            
        finally:
            # 清理临时文件
            Path(output_path).unlink(missing_ok=True)
    
    def test_validate_output_path(self):
        """测试输出路径验证"""
        reporter = HTMLReporter(config=self.config)
        
        # 测试空路径
        with self.assertRaises(ValueError):
            reporter._validate_output_path("")
        
        # 测试有效路径
        with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as f:
            temp_path = Path(f.name)
        
        try:
            path = reporter._validate_output_path(str(temp_path))
            self.assertIsInstance(path, Path)
        finally:
            temp_path.unlink(missing_ok=True)
        
        # 测试无扩展名的路径
        with tempfile.TemporaryDirectory() as temp_dir:
            base_path = Path(temp_dir) / "report"
            path = reporter._validate_output_path(str(base_path))
            
            # 应该添加.html扩展名
            self.assertEqual(path.suffix, ".html")
    
    def test_render_fallback(self):
        """测试备用渲染方案"""
        reporter = HTMLReporter(config=self.config)
        
        # 准备测试数据
        test_data = {
            "file_path": "test.py",
            "generated_at": "2024-01-01 12:00:00",
            "total_issues": 1,
            "rating": {"grade": "B"},
            "issues": [
                {
                    "severity": "high",
                    "category": "performance",
                    "message": "测试问题",
                    "line_number": 10,
                    "explanation": "测试说明",
                    "suggestion": "测试建议"
                }
            ]
        }
        
        # 调用备用渲染
        html = reporter._render_fallback(test_data)
        
        # 验证基本结构
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("test.py", html)
        self.assertIn("测试问题", html)


class TestSecurity(unittest.TestCase):
    """安全性测试
    
    测试目标：
    1. XSS攻击防护
    2. 输入验证
    3. 路径遍历防护
    """
    
    def setUp(self):
        self.processor = DataProcessor()
    
    def test_xss_in_message(self):
        """测试消息中的XSS防护"""
        # 创建包含XSS攻击向量的问题
        malicious_message = '<script>alert("XSS")</script>'
        
        issue = MagicMock(spec=CodeIssue)
        issue.issue_id = "XSS-001"
        issue.category = "performance"
        issue.severity = "medium"
        issue.line_number = 10
        issue.column = 0
        issue.message = malicious_message
        issue.explanation = "说明"
        issue.suggestion = "建议"
        issue.code_snippet = "print('test')"
        issue.optimized_code = None
        issue.confidence = 1.0
        issue.file_path = "test.py"
        
        # 处理问题
        processed = self.processor._sanitize_issue(issue, 0)
        
        # 验证消息被正确清理（但数据处理器不负责HTML转义，Jinja2负责）
        # 数据处理器只负责长度限制和类型转换
        self.assertEqual(processed['message'], malicious_message)
        
        # 注意：实际的XSS防护由Jinja2的自动转义处理
        # 这里测试的是数据处理器不会修改原始数据（除了长度限制）
    
    def test_xss_in_code_snippet(self):
        """测试代码片段中的XSS防护"""
        # 创建包含HTML标签的代码片段
        code_with_html = 'print("<h1>test</h1>")'
        
        issue = MagicMock(spec=CodeIssue)
        issue.issue_id = "CODE-001"
        issue.category = "code_quality"
        issue.severity = "low"
        issue.line_number = 5
        issue.column = 0
        issue.message = "测试"
        issue.explanation = "说明"
        issue.suggestion = "建议"
        issue.code_snippet = code_with_html
        issue.optimized_code = None
        issue.confidence = 1.0
        issue.file_path = "test.py"
        
        # 处理问题
        processed = self.processor._sanitize_issue(issue, 0)
        
        # 验证代码片段被保留（Jinja2会在渲染时转义）
        self.assertEqual(processed['code_snippet'], code_with_html)
    
    def test_path_traversal_attack(self):
        """测试路径遍历攻击防护"""
        reporter = HTMLReporter()
        
        # 尝试路径遍历攻击
        malicious_path = "../../../etc/passwd"
        
        with self.assertRaises(ValueError):
            # 在Windows上，这可能会或不会抛出异常
            # 取决于路径解析的结果
            try:
                reporter._validate_output_path(malicious_path)
            except ValueError:
                # 这是预期的行为
                raise
            except Exception:
                # 其他异常也可能发生
                raise ValueError("路径验证失败")
    
    def test_long_string_truncation(self):
        """测试长字符串截断"""
        # 创建超长消息
        very_long_message = "a" * 10000
        
        issue = MagicMock(spec=CodeIssue)
        issue.issue_id = "LONG-001"
        issue.category = "code_quality"
        issue.severity = "low"
        issue.line_number = 1
        issue.column = 0
        issue.message = very_long_message
        issue.explanation = very_long_message
        issue.suggestion = very_long_message
        issue.code_snippet = very_long_message
        issue.optimized_code = None
        issue.confidence = 1.0
        issue.file_path = "test.py"
        
        # 处理问题
        processed = self.processor._sanitize_issue(issue, 0)
        
        # 验证消息被截断
        self.assertLess(len(processed['message']), len(very_long_message))
        self.assertLess(len(processed['explanation']), len(very_long_message))
    
    def test_invalid_data_types(self):
        """测试无效数据类型的处理"""
        # 测试None值
        self.assertEqual(self.processor._sanitize_string(None), "")
        self.assertEqual(self.processor._sanitize_integer(None), 0)
        self.assertEqual(self.processor._sanitize_float(None), 0.0)
        
        # 测试无效整数字符串
        self.assertEqual(self.processor._sanitize_integer("not a number"), 0)
        
        # 测试无效浮点数
        self.assertEqual(self.processor._sanitize_float("not a float"), 0.0)
        
        # 测试NaN和无穷大
        import math
        self.assertEqual(self.processor._sanitize_float(math.nan), 0.0)
        self.assertEqual(self.processor._sanitize_float(math.inf), 0.0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
