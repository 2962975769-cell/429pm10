"""
命令行接口
==========

提供便捷的终端使用方式，支持多种操作模式。
"""

import sys
import os
from pathlib import Path
from typing import Optional, List

# 确保可以找到包
sys.path.insert(0, str(Path(__file__).parent.parent))

import click
from colorama import init, Fore, Style

from code_optimizer.config import Config, get_config, AnalysisLevel
from code_optimizer.code_optimizer import CodeOptimizer
from code_optimizer.reporter import Reporter
from code_optimizer.ml import PatternRecognizer, ComplexityPredictor
from code_optimizer.optimizer import SuggestionGenerator


# 初始化colorama
init(autoreset=True)


class CLIContext:
    """CLI上下文"""
    
    def __init__(self):
        self.verbose = False
        self.config = None
        self.optimizer = None
        self.reporter = None


pass_context = click.make_pass_decorator(CLIContext, ensure=True)


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='显示详细输出')
@click.option('--level', '-l', 
              type=click.Choice(['basic', 'standard', 'advanced', 'aggressive'], case_sensitive=False),
              default='standard',
              help='分析级别 (basic, standard, advanced, aggressive)')
@click.option('--beginner/--no-beginner', default=False,
              help='启用初学者友好模式')
@pass_context
def cli(ctx: CLIContext, verbose: bool, level: str, beginner: bool):
    """智能代码优化助手 - 自动检测Python代码中的问题并提供优化建议
    
    示例:
        code-optimizer analyze my_script.py
        code-optimizer analyze my_project/ --format html --output report.html
        code-optimizer check my_script.py --quick
    """
    ctx.verbose = verbose
    
    # 创建配置
    ctx.config = get_config(level)
    
    # 设置初学者友好模式
    if beginner:
        ctx.config.reporting_config.beginner_friendly = True
    
    # 创建优化器和报告器
    ctx.optimizer = CodeOptimizer(ctx.config)
    ctx.reporter = Reporter(ctx.config)
    
    if verbose:
        click.echo(f"{Fore.CYAN}分析级别: {level}{Style.RESET_ALL}")
        if beginner:
            click.echo(f"{Fore.CYAN}初学者模式: 已启用{Style.RESET_ALL}")


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--format', '-f', 
              type=click.Choice(['console', 'html', 'json'], case_sensitive=False),
              default='console',
              help='输出格式 (console, html, json)')
@click.option('--output', '-o', type=click.Path(), help='输出文件路径')
@click.option('--detailed', '-d', is_flag=True, help='显示详细信息')
@click.option('--recursive', '-r', is_flag=True, help='递归分析目录')
@click.option('--complexity/--no-complexity', default=True,
              help='启用复杂度分析')
@click.option('--patterns/--no-patterns', default=True,
              help='启用模式分析')
@pass_context
def analyze(ctx: CLIContext, path: str, format: str, output: str, 
            detailed: bool, recursive: bool, complexity: bool, patterns: bool):
    """分析代码文件或目录
    
    分析单个Python文件或整个目录，生成问题报告和优化建议。
    
    PATH: 要分析的文件或目录路径
    """
    path_obj = Path(path)
    
    if path_obj.is_file():
        # 分析单个文件
        result = ctx.optimizer.analyze_file(str(path_obj))
        
        if result is None:
            click.echo(f"{Fore.RED}错误: 无法分析文件 '{path}'{Style.RESET_ALL}")
            sys.exit(1)
        
        # 额外分析
        extra_data = {}
        
        if complexity or patterns:
            from code_optimizer.utils import CodeParser
            code = CodeParser._get_code_snippet.__self__ if hasattr(CodeParser, '_get_code_snippet') else None
            
            # 重新读取代码
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    code = f.read()
            except:
                code = None
            
            if code:
                tree = CodeParser.parse_code(code)
                if tree:
                    if complexity:
                        predictor = ComplexityPredictor(ctx.config)
                        metrics = predictor.analyze(tree, code)
                        extra_data['complexity_metrics'] = metrics.to_dict()
                    
                    if patterns:
                        recognizer = PatternRecognizer(ctx.config)
                        pattern_result = recognizer.recognize(tree, code)
                        extra_data['pattern_analysis'] = pattern_result
        
        # 生成报告
        if format == 'console':
            ctx.reporter.print_report(result, format='console', detailed=detailed)
        elif format == 'html':
            if not output:
                output = str(path_obj.parent / f"{path_obj.stem}_report.html")
            
            ctx.reporter.generate(
                result,
                output_format='html',
                output_path=output,
                complexity_metrics=extra_data.get('complexity_metrics'),
                pattern_analysis=extra_data.get('pattern_analysis')
            )
            click.echo(f"{Fore.GREEN}HTML报告已保存到: {output}{Style.RESET_ALL}")
        elif format == 'json':
            if output:
                ctx.reporter.generate(
                    result,
                    output_format='json',
                    output_path=output,
                    complexity_metrics=extra_data.get('complexity_metrics'),
                    pattern_analysis=extra_data.get('pattern_analysis')
                )
                click.echo(f"{Fore.GREEN}JSON报告已保存到: {output}{Style.RESET_ALL}")
            else:
                json_str = ctx.reporter.generate(
                    result,
                    output_format='json',
                    complexity_metrics=extra_data.get('complexity_metrics'),
                    pattern_analysis=extra_data.get('pattern_analysis')
                )
                click.echo(json_str)
    
    elif path_obj.is_dir():
        # 分析目录
        if ctx.verbose:
            click.echo(f"{Fore.CYAN}分析目录: {path}{Style.RESET_ALL}")
        
        results = ctx.optimizer.analyze_directory(str(path_obj), recursive=recursive)
        
        # 过滤有效结果
        valid_results = {k: v for k, v in results.items() if v is not None}
        
        if not valid_results:
            click.echo(f"{Fore.YELLOW}警告: 目录中没有可分析的Python文件{Style.RESET_ALL}")
            return
        
        click.echo(f"\n{Fore.CYAN}分析结果摘要{Style.RESET_ALL}")
        click.echo("=" * 50)
        
        total_issues = 0
        file_count = 0
        
        for file_path, result in valid_results.items():
            if result:
                file_count += 1
                total_issues += result.total_issues
                
                # 快速报告
                quick_report = ctx.reporter.generate_console(result, quick=True)
                click.echo(quick_report)
        
        click.echo(f"\n{Fore.CYAN}总计: {file_count} 个文件, {total_issues} 个问题{Style.RESET_ALL}")
        
        # 如果指定了输出，生成汇总报告
        if output and format in ['html', 'json']:
            # 生成汇总报告
            # 这里简化处理，只显示摘要
            click.echo(f"\n{Fore.YELLOW}提示: 目录分析的详细报告请查看每个文件的单独报告{Style.RESET_ALL}")


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--quick', '-q', is_flag=True, help='快速检查（仅显示摘要）')
@click.option('--fail-on-critical', is_flag=True, 
              help='发现严重问题时返回非零退出码')
@pass_context
def check(ctx: CLIContext, path: str, quick: bool, fail_on_critical: bool):
    """快速检查代码问题
    
    执行快速检查，适合在CI/CD流水线中使用。
    
    PATH: 要检查的文件或目录路径
    """
    path_obj = Path(path)
    
    if path_obj.is_file():
        result = ctx.optimizer.analyze_file(str(path_obj))
        
        if result is None:
            click.echo(f"{Fore.RED}错误: 无法分析文件 '{path}'{Style.RESET_ALL}")
            sys.exit(1)
        
        if quick:
            # 快速模式
            quick_report = ctx.reporter.generate_console(result, quick=True)
            click.echo(quick_report)
        else:
            # 详细模式
            ctx.reporter.print_report(result, format='console', detailed=False)
        
        # 检查是否需要失败
        if fail_on_critical:
            # 统计严重问题
            critical_count = 0
            for category_issues in result.issues_by_category.values():
                for issue in category_issues:
                    if issue.severity == "critical":
                        critical_count += 1
            
            if critical_count > 0:
                click.echo(f"\n{Fore.RED}失败: 发现 {critical_count} 个严重问题{Style.RESET_ALL}")
                sys.exit(1)
    
    elif path_obj.is_dir():
        results = ctx.optimizer.analyze_directory(str(path_obj))
        
        valid_results = {k: v for k, v in results.items() if v is not None}
        
        if not valid_results:
            click.echo(f"{Fore.YELLOW}警告: 目录中没有可分析的Python文件{Style.RESET_ALL}")
            return
        
        total_critical = 0
        total_high = 0
        total_issues = 0
        file_count = 0
        
        for file_path, result in valid_results.items():
            if result:
                file_count += 1
                total_issues += result.total_issues
                
                for category_issues in result.issues_by_category.values():
                    for issue in category_issues:
                        if issue.severity == "critical":
                            total_critical += 1
                        elif issue.severity == "high":
                            total_high += 1
                
                if quick:
                    quick_report = ctx.reporter.generate_console(result, quick=True)
                    click.echo(quick_report)
        
        click.echo(f"\n{Fore.CYAN}总计: {file_count} 个文件, {total_issues} 个问题{Style.RESET_ALL}")
        click.echo(f"{Fore.RED}严重问题: {total_critical}{Style.RESET_ALL}")
        click.echo(f"{Fore.YELLOW}高危问题: {total_high}{Style.RESET_ALL}")
        
        if fail_on_critical and total_critical > 0:
            click.echo(f"\n{Fore.RED}失败: 发现 {total_critical} 个严重问题{Style.RESET_ALL}")
            sys.exit(1)


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), help='输出HTML报告路径')
@pass_context
def optimize(ctx: CLIContext, path: str, output: str):
    """生成优化建议
    
    分析代码并生成详细的优化建议和重构方案。
    
    PATH: 要分析的文件路径
    """
    path_obj = Path(path)
    
    if not path_obj.is_file():
        click.echo(f"{Fore.RED}错误: 请指定一个文件{Style.RESET_ALL}")
        sys.exit(1)
    
    click.echo(f"{Fore.CYAN}正在分析并生成优化建议...{Style.RESET_ALL}")
    
    # 分析文件
    result = ctx.optimizer.analyze_file(str(path_obj))
    
    if result is None:
        click.echo(f"{Fore.RED}错误: 无法分析文件 '{path}'{Style.RESET_ALL}")
        sys.exit(1)
    
    # 生成优化建议
    from code_optimizer.optimizer import CodeOptimizer as Opt
    optimizer = Opt(ctx.config)
    optimization = optimizer.optimize(result)
    
    # 读取代码进行额外分析
    try:
        with open(path, 'r', encoding='utf-8') as f:
            code = f.read()
    except:
        code = None
    
    extra_data = {}
    
    if code:
        from code_optimizer.utils import CodeParser
        tree = CodeParser.parse_code(code)
        
        if tree:
            # 复杂度分析
            predictor = ComplexityPredictor(ctx.config)
            metrics = predictor.analyze(tree, code)
            extra_data['complexity_metrics'] = metrics.to_dict()
            
            # 模式分析
            recognizer = PatternRecognizer(ctx.config)
            pattern_result = recognizer.recognize(tree, code)
            extra_data['pattern_analysis'] = pattern_result
            
            # 重构建议
            refactoring_suggestions = predictor.get_refactoring_suggestions(metrics)
            extra_data['refactoring_suggestions'] = refactoring_suggestions
    
    # 输出结果
    if output:
        # 生成HTML报告
        html_path = output or str(path_obj.parent / f"{path_obj.stem}_optimization.html")
        
        ctx.reporter.generate(
            result,
            output_format='html',
            output_path=html_path,
            suggestions=optimization.get('suggestions'),
            complexity_metrics=extra_data.get('complexity_metrics'),
            pattern_analysis=extra_data.get('pattern_analysis')
        )
        
        click.echo(f"{Fore.GREEN}优化报告已保存到: {html_path}{Style.RESET_ALL}")
    else:
        # 控制台输出
        click.echo(f"\n{Fore.CYAN}优化建议摘要{Style.RESET_ALL}")
        click.echo("=" * 50)
        
        summary = optimization.get('summary', {})
        click.echo(f"总建议数: {summary.get('total_suggestions', 0)}")
        
        by_priority = summary.get('by_priority', {})
        for priority, count in by_priority.items():
            if count > 0:
                click.echo(f"  {priority}: {count}")
        
        # 显示关键建议
        suggestions = optimization.get('suggestions', [])
        
        if suggestions:
            click.echo(f"\n{Fore.CYAN}关键优化建议{Style.RESET_ALL}")
            click.echo("-" * 50)
            
            # 按优先级排序并显示前5个
            priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
            suggestions.sort(key=lambda x: priority_order.get(x.get('priority', 'low'), 4))
            
            for i, suggestion in enumerate(suggestions[:5], 1):
                click.echo(f"\n{Fore.YELLOW}[{i}] {suggestion.get('title', '建议')}{Style.RESET_ALL}")
                click.echo(f"    问题: {suggestion.get('problem', '')}")
                click.echo(f"    方案: {suggestion.get('solution', '')}")
                click.echo(f"    收益: {suggestion.get('expected_benefit', '')}")
                click.echo(f"    难度: {suggestion.get('implementation_difficulty', 'medium')}")


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@pass_context
def complexity(ctx: CLIContext, path: str):
    """分析代码复杂度
    
    计算代码的圈复杂度、认知复杂度、嵌套深度等指标。
    
    PATH: 要分析的文件路径
    """
    path_obj = Path(path)
    
    if not path_obj.is_file():
        click.echo(f"{Fore.RED}错误: 请指定一个文件{Style.RESET_ALL}")
        sys.exit(1)
    
    # 读取代码
    try:
        with open(path, 'r', encoding='utf-8') as f:
            code = f.read()
    except Exception as e:
        click.echo(f"{Fore.RED}错误: 无法读取文件 - {e}{Style.RESET_ALL}")
        sys.exit(1)
    
    # 解析代码
    from code_optimizer.utils import CodeParser
    tree = CodeParser.parse_code(code)
    
    if tree is None:
        click.echo(f"{Fore.RED}错误: 无法解析代码{Style.RESET_ALL}")
        sys.exit(1)
    
    # 分析复杂度
    predictor = ComplexityPredictor(ctx.config)
    metrics = predictor.analyze(tree, code)
    
    # 输出结果
    click.echo(f"\n{Fore.CYAN}复杂度分析报告{Style.RESET_ALL}")
    click.echo("=" * 50)
    
    # 评级
    rating = metrics.rating
    click.echo(f"\n{Fore.YELLOW}总体评级: {rating['complexity_rating']}{Style.RESET_ALL}")
    click.echo(f"可维护性指数: {rating['maintainability_index']:.1f}")
    
    # 基础指标
    click.echo(f"\n{Fore.CYAN}基础指标{Style.RESET_ALL}")
    basic = metrics.basic_metrics
    click.echo(f"  总行数: {basic['total_lines']}")
    click.echo(f"  代码行: {basic['code_lines']}")
    click.echo(f"  注释行: {basic['comment_lines']}")
    click.echo(f"  空行: {basic['blank_lines']}")
    
    # 复杂度指标
    click.echo(f"\n{Fore.CYAN}复杂度指标{Style.RESET_ALL}")
    comp = metrics.complexity_metrics
    click.echo(f"  圈复杂度: {comp['cyclomatic_complexity']}")
    click.echo(f"  认知复杂度: {comp['cognitive_complexity']:.1f}")
    click.echo(f"  最大嵌套深度: {comp['max_nesting_depth']}")
    click.echo(f"  平均嵌套深度: {comp['average_nesting_depth']:.1f}")
    
    # 结构指标
    click.echo(f"\n{Fore.CYAN}结构指标{Style.RESET_ALL}")
    struct = metrics.structure_metrics
    click.echo(f"  函数数: {struct['total_functions']}")
    click.echo(f"  类数: {struct['total_classes']}")
    click.echo(f"  循环数: {struct['total_loops']}")
    click.echo(f"  条件数: {struct['total_conditionals']}")
    click.echo(f"  异常处理数: {struct['total_exceptions']}")
    
    # 函数级别指标
    if metrics.function_metrics:
        click.echo(f"\n{Fore.CYAN}函数级别指标{Style.RESET_ALL}")
        
        for func in metrics.function_metrics:
            rating_color = {
                'A': Fore.GREEN,
                'B': Fore.CYAN,
                'C': Fore.YELLOW,
                'D': Fore.RED,
                'F': Fore.RED
            }.get(func.get('rating', 'C'), Fore.WHITE)
            
            click.echo(f"\n  {func.get('name', '函数')}")
            click.echo(f"    行数: {func.get('total_lines', 0)}")
            click.echo(f"    参数: {func.get('arguments', 0)}")
            click.echo(f"    圈复杂度: {func.get('cyclomatic_complexity', 0)}")
            click.echo(f"    嵌套深度: {func.get('max_nesting_depth', 0)}")
            click.echo(f"    评级: {rating_color}{func.get('rating', 'C')}{Style.RESET_ALL}")
    
    # 重构建议
    refactoring_suggestions = predictor.get_refactoring_suggestions(metrics)
    
    if refactoring_suggestions:
        click.echo(f"\n{Fore.CYAN}重构建议{Style.RESET_ALL}")
        
        for suggestion in refactoring_suggestions:
            priority_color = {
                'critical': Fore.RED,
                'high': Fore.YELLOW,
                'medium': Fore.CYAN,
                'low': Fore.WHITE
            }.get(suggestion.get('priority', 'medium'), Fore.WHITE)
            
            click.echo(f"\n  {priority_color}[{suggestion.get('priority', 'medium').upper()}]{Style.RESET_ALL} {suggestion.get('title', '')}")
            click.echo(f"    问题: {suggestion.get('problem', '')}")
            click.echo(f"    方案: {suggestion.get('solution', '')}")
            click.echo(f"    影响: {suggestion.get('impact', '')}")


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@pass_context
def patterns(ctx: CLIContext, path: str):
    """分析代码模式
    
    识别代码中的设计模式和反模式。
    
    PATH: 要分析的文件路径
    """
    path_obj = Path(path)
    
    if not path_obj.is_file():
        click.echo(f"{Fore.RED}错误: 请指定一个文件{Style.RESET_ALL}")
        sys.exit(1)
    
    # 读取代码
    try:
        with open(path, 'r', encoding='utf-8') as f:
            code = f.read()
    except Exception as e:
        click.echo(f"{Fore.RED}错误: 无法读取文件 - {e}{Style.RESET_ALL}")
        sys.exit(1)
    
    # 解析代码
    from code_optimizer.utils import CodeParser
    tree = CodeParser.parse_code(code)
    
    if tree is None:
        click.echo(f"{Fore.RED}错误: 无法解析代码{Style.RESET_ALL}")
        sys.exit(1)
    
    # 分析模式
    recognizer = PatternRecognizer(ctx.config)
    result = recognizer.get_pattern_analysis(tree, code)
    
    # 输出结果
    click.echo(f"\n{Fore.CYAN}代码模式分析报告{Style.RESET_ALL}")
    click.echo("=" * 50)
    
    # 质量评分
    quality = result.get('quality_score', {})
    if quality:
        score = quality.get('score', 0)
        grade = quality.get('grade', 'N/A')
        
        grade_color = {
            'A': Fore.GREEN,
            'B': Fore.CYAN,
            'C': Fore.YELLOW,
            'D': Fore.RED,
            'F': Fore.RED
        }.get(grade, Fore.WHITE)
        
        click.echo(f"\n{Fore.YELLOW}质量评分: {score:.1f}{Style.RESET_ALL}")
        click.echo(f"评级: {grade_color}{grade}{Style.RESET_ALL}")
        click.echo(f"描述: {quality.get('description', '')}")
    
    # 模式列表
    patterns_list = result.get('patterns', [])
    
    if patterns_list:
        click.echo(f"\n{Fore.CYAN}检测到的模式{Style.RESET_ALL}")
        
        for pattern in patterns_list:
            is_antipattern = pattern.get('is_antipattern', False)
            icon = "⚠️" if is_antipattern else "✅"
            color = Fore.RED if is_antipattern else Fore.GREEN
            
            click.echo(f"\n  {color}{icon} {pattern.get('name', '')}{Style.RESET_ALL}")
            click.echo(f"    类别: {pattern.get('category', '')}")
            click.echo(f"    严重程度: {pattern.get('severity', '')}")
            click.echo(f"    描述: {pattern.get('description', '')}")
            click.echo(f"    置信度: {pattern.get('confidence', 0):.0%}")
            
            if pattern.get('solutions'):
                click.echo(f"    解决方案:")
                for solution in pattern['solutions']:
                    click.echo(f"      - {solution}")
    else:
        click.echo(f"\n{Fore.GREEN}未检测到明显的反模式{Style.RESET_ALL}")
    
    # 统计信息
    stats = result.get('statistics', {})
    if stats:
        click.echo(f"\n{Fore.CYAN}统计信息{Style.RESET_ALL}")
        click.echo(f"  总模式数: {stats.get('total_patterns', 0)}")
        click.echo(f"  反模式数: {stats.get('antipattern_count', 0)}")
        click.echo(f"  好模式数: {stats.get('good_pattern_count', 0)}")
        
        by_category = stats.get('by_category', {})
        if by_category:
            click.echo(f"\n  按类别分布:")
            for cat, count in by_category.items():
                click.echo(f"    {cat}: {count}")


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), 
              help='输出HTML报告路径（默认在当前目录生成）')
@pass_context
def report(ctx: CLIContext, path: str, output: str):
    """生成完整分析报告
    
    生成包含所有分析结果的完整HTML报告。
    
    PATH: 要分析的文件路径
    """
    path_obj = Path(path)
    
    if not path_obj.is_file():
        click.echo(f"{Fore.RED}错误: 请指定一个文件{Style.RESET_ALL}")
        sys.exit(1)
    
    click.echo(f"{Fore.CYAN}正在生成完整分析报告...{Style.RESET_ALL}")
    
    # 分析文件
    result = ctx.optimizer.analyze_file(str(path_obj))
    
    if result is None:
        click.echo(f"{Fore.RED}错误: 无法分析文件 '{path}'{Style.RESET_ALL}")
        sys.exit(1)
    
    # 生成优化建议
    from code_optimizer.optimizer import CodeOptimizer as Opt
    optimizer = Opt(ctx.config)
    optimization = optimizer.optimize(result)
    
    # 读取代码进行额外分析
    try:
        with open(path, 'r', encoding='utf-8') as f:
            code = f.read()
    except:
        code = None
    
    extra_data = {}
    
    if code:
        from code_optimizer.utils import CodeParser
        tree = CodeParser.parse_code(code)
        
        if tree:
            # 复杂度分析
            predictor = ComplexityPredictor(ctx.config)
            metrics = predictor.analyze(tree, code)
            extra_data['complexity_metrics'] = metrics.to_dict()
            
            # 模式分析
            recognizer = PatternRecognizer(ctx.config)
            pattern_result = recognizer.recognize(tree, code)
            extra_data['pattern_analysis'] = pattern_result
    
    # 确定输出路径
    if not output:
        output = str(path_obj.parent / f"{path_obj.stem}_analysis_report.html")
    
    # 生成HTML报告
    ctx.reporter.generate(
        result,
        output_format='html',
        output_path=output,
        suggestions=optimization.get('suggestions'),
        complexity_metrics=extra_data.get('complexity_metrics'),
        pattern_analysis=extra_data.get('pattern_analysis')
    )
    
    click.echo(f"\n{Fore.GREEN}✅ 完整分析报告已生成{Style.RESET_ALL}")
    click.echo(f"   路径: {output}")
    click.echo(f"\n{Fore.CYAN}提示: 可以用浏览器打开此HTML文件查看详细报告{Style.RESET_ALL}")


@cli.command()
def version():
    """显示版本信息"""
    click.echo(f"{Fore.CYAN}智能代码优化助手{Style.RESET_ALL}")
    click.echo(f"版本: 1.0.0")
    click.echo(f"\n功能特性:")
    click.echo(f"  - 静态代码分析")
    click.echo(f"  - 性能瓶颈检测")
    click.echo(f"  - 资源泄漏检测")
    click.echo(f"  - 潜在错误检测")
    click.echo(f"  - 代码质量分析")
    click.echo(f"  - 复杂度分析")
    click.echo(f"  - 模式识别")
    click.echo(f"  - 智能优化建议")
    click.echo(f"  - HTML/JSON/Console 报告输出")


def main():
    """主入口函数"""
    try:
        cli()
    except Exception as e:
        click.echo(f"{Fore.RED}错误: {e}{Style.RESET_ALL}")
        if os.environ.get('CODE_OPTIMIZER_DEBUG'):
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
