"""
模板渲染器
==========

使用Jinja2模板引擎渲染HTML报告，遵循单一职责原则。
负责模板加载、渲染和自动转义。
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional

try:
    import jinja2
    HAS_JINJA2 = True
except ImportError:
    HAS_JINJA2 = False

from code_optimizer.config import Config, get_config


class TemplateError(Exception):
    """模板错误"""
    pass


class TemplateRenderer:
    """Jinja2模板渲染器
    
    负责：
    1. 加载和缓存Jinja2模板
    2. 渲染模板（使用自动转义）
    3. 处理模板继承和包含
    
    遵循单一职责原则：只负责视图渲染，不涉及数据处理。
    """
    
    # 默认模板目录名称
    DEFAULT_TEMPLATE_DIR = "templates"
    
    # 默认主模板
    DEFAULT_MAIN_TEMPLATE = "report.html"
    
    def __init__(self, template_dir: str = None, config: Config = None):
        """初始化模板渲染器
        
        Args:
            template_dir: 模板目录路径（可选，默认使用包内templates目录）
            config: 配置实例（可选）
        
        Raises:
            TemplateError: 当Jinja2未安装或模板目录不存在时
        """
        self.config = config or get_config()
        
        if not HAS_JINJA2:
            raise TemplateError(
                "Jinja2未安装，请运行: pip install jinja2"
            )
        
        # 确定模板目录
        self.template_dir = self._resolve_template_dir(template_dir)
        
        # 初始化Jinja2环境
        self.env = self._create_jinja2_environment()
        
        # 缓存已加载的模板
        self._template_cache: Dict[str, jinja2.Template] = {}
    
    def _resolve_template_dir(self, template_dir: str = None) -> str:
        """解析模板目录路径
        
        优先使用用户提供的目录，否则使用包内默认模板目录。
        
        Args:
            template_dir: 用户提供的模板目录
        
        Returns:
            模板目录的绝对路径
        
        Raises:
            TemplateError: 当模板目录不存在时
        """
        if template_dir:
            # 使用用户提供的目录
            path = Path(template_dir)
        else:
            # 使用包内默认模板目录
            current_dir = Path(__file__).parent
            path = current_dir / self.DEFAULT_TEMPLATE_DIR
        
        # 验证目录存在
        if not path.exists():
            raise TemplateError(f"模板目录不存在: {path}")
        
        if not path.is_dir():
            raise TemplateError(f"模板路径不是目录: {path}")
        
        return str(path.resolve())
    
    def _create_jinja2_environment(self) -> jinja2.Environment:
        """创建Jinja2环境
        
        配置：
        - 启用自动转义（HTML）
        - 启用trim_blocks和lstrip_blocks
        - 启用undefined处理
        
        Returns:
            配置好的Jinja2环境
        """
        # 创建文件系统加载器
        loader = jinja2.FileSystemLoader(
            self.template_dir,
            encoding='utf-8'
        )
        
        # 创建环境
        env = jinja2.Environment(
            loader=loader,
            autoescape=jinja2.select_autoescape(['html', 'htm', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True,
            optimized=True
        )
        
        # 配置undefined处理（严格模式）
        env.undefined = jinja2.StrictUndefined
        
        # 添加自定义过滤器（如需要）
        env.filters['to_json'] = self._to_json
        env.filters['format_datetime'] = self._format_datetime
        
        return env
    
    def _to_json(self, value: Any) -> str:
        """将值转换为JSON字符串的过滤器
        
        Args:
            value: 要转换的值
        
        Returns:
            JSON字符串
        """
        import json
        try:
            return json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            return '{}'
    
    def _format_datetime(self, value: Any, format_str: str = None) -> str:
        """格式化日期时间的过滤器
        
        Args:
            value: 日期时间值
            format_str: 格式字符串
        
        Returns:
            格式化的日期时间字符串
        """
        from datetime import datetime
        
        default_format = "%Y-%m-%d %H:%M:%S"
        
        if isinstance(value, datetime):
            return value.strftime(format_str or default_format)
        elif isinstance(value, str):
            # 尝试解析字符串
            try:
                dt = datetime.fromisoformat(value)
                return dt.strftime(format_str or default_format)
            except (ValueError, TypeError):
                return value
        else:
            return str(value)
    
    def load_template(self, template_name: str) -> jinja2.Template:
        """加载模板（带缓存）
        
        Args:
            template_name: 模板文件名
        
        Returns:
            加载的Jinja2模板
        
        Raises:
            TemplateError: 当模板不存在或加载失败时
        """
        # 检查缓存
        if template_name in self._template_cache:
            return self._template_cache[template_name]
        
        try:
            # 加载模板
            template = self.env.get_template(template_name)
            # 缓存模板
            self._template_cache[template_name] = template
            return template
        except jinja2.TemplateNotFound:
            raise TemplateError(f"模板不存在: {template_name}")
        except jinja2.TemplateSyntaxError as e:
            raise TemplateError(f"模板语法错误: {e}")
        except Exception as e:
            raise TemplateError(f"模板加载失败: {e}")
    
    def render(self, template_name: str = None, context: Dict[str, Any] = None) -> str:
        """渲染模板
        
        使用Jinja2的自动转义功能确保安全性。
        
        Args:
            template_name: 模板文件名（可选，默认使用主模板）
            context: 传递给模板的上下文数据
        
        Returns:
            渲染后的HTML字符串
        
        Raises:
            TemplateError: 当渲染失败时
        """
        template_name = template_name or self.DEFAULT_MAIN_TEMPLATE
        context = context or {}
        
        try:
            # 加载模板
            template = self.load_template(template_name)
            
            # 渲染模板（Jinja2会自动处理转义）
            return template.render(**context)
            
        except jinja2.UndefinedError as e:
            raise TemplateError(f"模板中引用了未定义的变量: {e}")
        except TemplateError:
            raise
        except Exception as e:
            raise TemplateError(f"模板渲染失败: {e}")
    
    def render_from_string(self, template_string: str, context: Dict[str, Any] = None) -> str:
        """从字符串渲染模板
        
        适用于动态创建的模板字符串。
        
        Args:
            template_string: 模板字符串
            context: 上下文数据
        
        Returns:
            渲染后的字符串
        """
        context = context or {}
        
        try:
            template = self.env.from_string(template_string)
            return template.render(**context)
        except jinja2.TemplateSyntaxError as e:
            raise TemplateError(f"模板语法错误: {e}")
        except Exception as e:
            raise TemplateError(f"模板渲染失败: {e}")
    
    def clear_cache(self) -> None:
        """清除模板缓存
        
        当模板文件修改后，调用此方法可以重新加载模板。
        """
        self._template_cache.clear()
    
    def list_templates(self, pattern: str = None) -> list:
        """列出可用的模板文件
        
        Args:
            pattern: 可选的文件名模式（如 '*.html'）
        
        Returns:
            模板文件名列表
        """
        import glob
        import os
        
        path = Path(self.template_dir)
        
        if pattern:
            return list(path.glob(pattern))
        else:
            return list(path.iterdir())
    
    def template_exists(self, template_name: str) -> bool:
        """检查模板是否存在
        
        Args:
            template_name: 模板文件名
        
        Returns:
            是否存在
        """
        path = Path(self.template_dir) / template_name
        return path.exists() and path.is_file()
