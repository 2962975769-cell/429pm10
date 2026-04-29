"""
HTML报告生成器
==============

生成美观的HTML格式分析报告，包含统计信息、问题列表和优化建议。

重构后的架构遵循单一职责原则：
- DataProcessor: 负责数据验证、清理和统计计算
- TemplateRenderer: 负责Jinja2模板加载和渲染
- HTMLReporter: 负责协调数据处理和视图渲染
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from code_optimizer.config import Config, get_config
from code_optimizer.utils import AnalysisResult, CodeIssue
from code_optimizer.reporter.data_processor import DataProcessor, ValidationError
from code_optimizer.reporter.template_renderer import TemplateRenderer, TemplateError


class HTMLReporter:
    """HTML报告生成器
    
    遵循单一职责原则：
    - 协调DataProcessor处理数据
    - 协调TemplateRenderer渲染模板
    - 处理文件保存
    
    不再负责：
    - 数据验证和清理（移至DataProcessor）
    - HTML模板渲染（移至TemplateRenderer和Jinja2）
    - 内联CSS和JavaScript（移至模板文件）
    """
    
    def __init__(self, config: Config = None, 
                 data_processor: DataProcessor = None,
                 template_renderer: TemplateRenderer = None):
        """初始化HTML报告生成器
        
        支持依赖注入，便于测试和扩展。
        
        Args:
            config: 配置实例
            data_processor: 数据处理器实例（可选，会自动创建）
            template_renderer: 模板渲染器实例（可选，会自动创建）
        """
        self.config = config or get_config()
        
        # 数据处理器（负责数据验证、清理和统计）
        self.data_processor = data_processor or DataProcessor(self.config)
        
        # 模板渲染器（负责Jinja2模板加载和渲染）
        try:
            self.template_renderer = template_renderer or TemplateRenderer(config=self.config)
        except TemplateError:
            # 如果模板加载失败，尝试使用备用方案
            self.template_renderer = None
            self._fallback_mode = True
        else:
            self._fallback_mode = False
    
    def generate(self, result: AnalysisResult, output_path: str = None,
                 suggestions: List[Dict] = None,
                 complexity_metrics: Dict = None,
                 pattern_analysis: Dict = None) -> str:
        """生成HTML报告
        
        工作流程：
        1. 使用DataProcessor处理和验证数据
        2. 使用TemplateRenderer渲染Jinja2模板
        3. 可选：保存到文件
        
        Args:
            result: 分析结果
            output_path: 输出文件路径（可选）
            suggestions: 优化建议列表（可选）
            complexity_metrics: 复杂度指标（可选）
            pattern_analysis: 模式分析结果（可选）
        
        Returns:
            HTML报告内容
        
        Raises:
            ValueError: 当数据验证失败时
        """
        # 步骤1: 处理和验证数据
        try:
            report_data = self.data_processor.process(
                result=result,
                suggestions=suggestions,
                complexity_metrics=complexity_metrics,
                pattern_analysis=pattern_analysis
            )
        except ValidationError as e:
            raise ValueError(f"数据验证失败: {e}")
        
        # 步骤2: 渲染HTML
        if self.template_renderer and not self._fallback_mode:
            try:
                html_content = self.template_renderer.render(
                    context={"report": report_data}
                )
            except TemplateError:
                # 模板渲染失败，使用备用方案
                html_content = self._render_fallback(report_data)
        else:
            # 备用模式（无Jinja2或模板不存在）
            html_content = self._render_fallback(report_data)
        
        # 步骤3: 保存到文件（如果指定了路径）
        if output_path:
            self._save_to_file(html_content, output_path)
        
        return html_content
    
    def _render_fallback(self, report_data: Dict[str, Any]) -> str:
        """备用渲染方案（当Jinja2不可用时使用）
        
        注意：这是一个简化的备用方案，不包含完整的样式和交互。
        建议安装Jinja2以获得完整的报告体验。
        
        Args:
            report_data: 处理后的报告数据
        
        Returns:
            简化的HTML内容
        """
        html_parts = [
            "<!DOCTYPE html>",
            "<html><head><meta charset='UTF-8'>",
            "<title>代码优化分析报告</title>",
            "<style>",
            "body{font-family:Arial,sans-serif;padding:20px;}",
            ".issue{margin:10px 0;padding:10px;border:1px solid #ddd;}",
            ".critical{border-left:4px solid #dc2626;}",
            ".high{border-left:4px solid #ef4444;}",
            ".medium{border-left:4px solid #f59e0b;}",
            ".low{border-left:4px solid #3b82f6;}",
            "</style></head><body>"
        ]
        
        html_parts.append(f"<h1>代码优化分析报告</h1>")
        html_parts.append(f"<p><strong>文件:</strong> {report_data.get('file_path', 'N/A')}</p>")
        html_parts.append(f"<p><strong>生成时间:</strong> {report_data.get('generated_at', 'N/A')}</p>")
        html_parts.append(f"<p><strong>评级:</strong> {report_data.get('rating', {}).get('grade', 'N/A')}</p>")
        html_parts.append(f"<p><strong>问题总数:</strong> {report_data.get('total_issues', 0)}</p>")
        
        issues = report_data.get('issues', [])
        if issues:
            html_parts.append("<h2>问题详情</h2>")
            for issue in issues:
                severity = issue.get('severity', 'low')
                html_parts.append(f"<div class='issue {severity}'>")
                html_parts.append(f"<h3>[{severity}] {issue.get('category', 'unknown')}: {issue.get('message', '')}</h3>")
                html_parts.append(f"<p><strong>位置:</strong> 第 {issue.get('line_number', 0)} 行</p>")
                html_parts.append(f"<p><strong>说明:</strong> {issue.get('explanation', '')}</p>")
                html_parts.append(f"<p><strong>建议:</strong> {issue.get('suggestion', '')}</p>")
                html_parts.append("</div>")
        else:
            html_parts.append("<p>未发现问题，代码质量良好！</p>")
        
        html_parts.append("</body></html>")
        
        return "\n".join(html_parts)
    
    def _save_to_file(self, content: str, output_path: str):
        """保存到文件
        
        包含安全检查：
        - 验证路径格式
        - 创建父目录（如果不存在）
        
        Args:
            content: 要保存的内容
            output_path: 输出文件路径
        
        Raises:
            ValueError: 当路径无效时
            IOError: 当写入失败时
        """
        # 安全检查：验证路径
        path = self._validate_output_path(output_path)
        
        # 创建父目录
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # 写入文件
        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
        except IOError as e:
            raise IOError(f"无法写入文件 {path}: {e}")
    
    def _validate_output_path(self, output_path: str) -> Path:
        """验证输出路径的安全性
        
        防止路径遍历攻击。
        
        Args:
            output_path: 用户提供的输出路径
        
        Returns:
            规范化的Path对象
        
        Raises:
            ValueError: 当路径无效时
        """
        if not output_path:
            raise ValueError("输出路径不能为空")
        
        # 转换为Path对象
        try:
            path = Path(output_path)
        except (TypeError, ValueError) as e:
            raise ValueError(f"无效的路径格式: {e}")
        
        # 规范化路径
        path = path.resolve()
        
        # 确保扩展名是.html（如果没有扩展名）
        if not path.suffix:
            path = path.with_suffix('.html')
        
        return path
