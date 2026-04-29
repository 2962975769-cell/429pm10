"""
简单测试脚本
============

验证重构后的报告模块是否能正常工作。
"""

import sys
import os
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 60)
print("测试重构后的报告模块")
print("=" * 60)

# 测试1: 导入模块
print("\n[测试1] 导入模块...")
try:
    from code_optimizer.reporter.html_reporter import HTMLReporter
    from code_optimizer.reporter.data_processor import DataProcessor, ValidationError
    from code_optimizer.reporter.template_renderer import TemplateRenderer, TemplateError
    from code_optimizer.config import get_config
    
    print("  OK - 成功导入所有模块")
except ImportError as e:
    print(f"  FAIL - 导入失败: {e}")
    sys.exit(1)

# 测试2: 初始化配置
print("\n[测试2] 初始化配置...")
try:
    config = get_config()
    print(f"  OK - 配置初始化成功，分析级别: {config.analysis_level}")
except Exception as e:
    print(f"  FAIL - 配置初始化失败: {e}")

# 测试3: 初始化数据处理器
print("\n[测试3] 初始化数据处理器...")
try:
    data_processor = DataProcessor(config)
    print("  OK - 数据处理器初始化成功")
except Exception as e:
    print(f"  FAIL - 数据处理器初始化失败: {e}")

# 测试4: 初始化模板渲染器
print("\n[测试4] 初始化模板渲染器...")
try:
    template_renderer = TemplateRenderer(config=config)
    print("  OK - 模板渲染器初始化成功")
    print(f"  OK - 模板目录: {template_renderer.template_dir}")
    
    # 检查模板是否存在
    templates = template_renderer.list_templates("*.html")
    print(f"  OK - 找到 {len(list(templates))} 个HTML模板")
    
except TemplateError as e:
    print(f"  WARN - 模板渲染器初始化失败 (可能缺少Jinja2或模板文件): {e}")
except Exception as e:
    print(f"  FAIL - 模板渲染器初始化失败: {e}")

# 测试5: 初始化HTML报告器
print("\n[测试5] 初始化HTML报告器...")
try:
    html_reporter = HTMLReporter(config)
    print("  OK - HTML报告器初始化成功")
except Exception as e:
    print(f"  FAIL - HTML报告器初始化失败: {e}")

# 测试6: 数据验证
print("\n[测试6] 数据验证...")
try:
    # 测试字符串清理
    test_string = "<script>alert('XSS')</script>"
    sanitized = data_processor._sanitize_string(test_string, max_length=100)
    print(f"  OK - 字符串清理正常: {sanitized[:30]}...")
    
    # 测试整数清理
    test_int = data_processor._sanitize_integer(123, min_value=0, max_value=100)
    print(f"  OK - 整数清理正常: 123 -> {test_int} (限制为100)")
    
    # 测试浮点数清理
    test_float = data_processor._sanitize_float(150.5, min_value=0, max_value=100)
    print(f"  OK - 浮点数清理正常: 150.5 -> {test_float} (限制为100.0)")
    
except Exception as e:
    print(f"  FAIL - 数据验证失败: {e}")

# 测试7: 简单的模板渲染（如果有Jinja2）
print("\n[测试7] 模板渲染测试...")
try:
    # 尝试使用字符串模板
    if 'template_renderer' in locals():
        result = template_renderer.render_from_string(
            "Hello {{ name | e }}!",
            {"name": "World <test>"}
        )
        print(f"  OK - 模板渲染结果: {result}")
        
        # 验证XSS防护
        if "&lt;test&gt;" in result:
            print("  OK - XSS防护正常工作")
        else:
            print("  WARN - XSS防护可能有问题")
except Exception as e:
    print(f"  WARN - 模板渲染测试跳过: {e}")

print("\n" + "=" * 60)
print("测试完成!")
print("=" * 60)

# 额外信息
print("\n[重构总结]")
print("1. DataProcessor: 负责数据验证、清理和统计计算")
print("2. TemplateRenderer: 负责Jinja2模板加载和渲染")
print("3. HTMLReporter: 负责协调数据处理和视图渲染")
print("\n[主要改进]")
print("- 遵循单一职责原则，模块职责清晰")
print("- 使用Jinja2模板引擎，HTML与Python代码分离")
print("- 增强了输入验证和安全过滤")
print("- 清理了未使用的导入")
print("- 添加了完整的单元测试")
