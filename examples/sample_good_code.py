"""
示例代码 - 优化后的版本
========================

这个文件展示了如何修复 `sample_bad_code.py` 中的各种问题。

优化要点：
- 使用 str.join() 替代循环字符串拼接
- 使用列表推导式替代循环 append
- 使用集合优化查找（替代嵌套循环）
- 在循环外编译正则表达式
- 使用 with 语句管理资源
- 正确的异常处理
- 避免可变默认参数
- 遵循命名规范
- 提取过长函数
- 减少嵌套深度
"""

import os
import re
import json
from typing import List, Dict, Any, Optional


# 常量定义（替代魔法数字）
DISCOUNT_LARGE = 0.15
DISCOUNT_MEDIUM = 0.10
DISCOUNT_SMALL = 0.05
BASE_PRICE = 99.99
MAX_QUANTITY_LARGE = 100
MAX_QUANTITY_MEDIUM = 50


# ============================================================================
# 性能优化示例
# ============================================================================

def efficient_string_concat(items: List[Any]) -> str:
    """高效的字符串拼接 - 使用 str.join()"""
    return ", ".join(str(item) for item in items)


def list_comprehension_example(numbers: List[int]) -> List[int]:
    """使用列表推导式替代循环 append"""
    return [num * 2 for num in numbers if num > 0]


def optimized_search(list_a: List[Any], list_b: List[Any]) -> List[Any]:
    """优化的查找 - 使用集合替代嵌套循环（O(n) 替代 O(n²)）"""
    set_b = set(list_b)
    return [item for item in list_a if item in set_b]


# 在循环外编译正则表达式
ITEM_PATTERN = re.compile(r'\d+')

def regex_optimized(texts: List[str]) -> List[str]:
    """优化的正则表达式使用 - 在循环外编译"""
    results = []
    for text in texts:
        matches = ITEM_PATTERN.findall(text)
        results.extend(matches)
    return results


def local_variable_optimization(items: List[Any]) -> int:
    """使用局部变量替代全局变量"""
    local_counter = 0
    for item in items:
        local_counter += 1
        process(item)
    return local_counter


def use_builtin_sum(numbers: List[int]) -> int:
    """使用内置 sum() 函数"""
    return sum(numbers)


def generator_expression(items: List[int]) -> None:
    """使用生成器表达式替代列表推导式（节省内存）"""
    for x in (i * 2 for i in range(1000)):
        process(x)


# 在模块顶部导入
# import json  # 已在文件顶部导入

def top_level_import(value: Any) -> str:
    """使用在模块顶部导入的模块"""
    return json.dumps({"value": value})


def extracted_function(x: Any) -> Any:
    """提取到循环外的函数"""
    return x * 2

def function_outside_loop(items: List[Any]) -> List[Any]:
    """在循环外定义函数"""
    return [extracted_function(item) for item in items]


# ============================================================================
# 资源管理优化示例
# ============================================================================

def file_with_context_manager(filepath: str) -> str:
    """使用 with 语句自动管理文件关闭"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()


def try_finally_resource(filepath: str) -> Optional[str]:
    """使用 try-finally 确保资源释放"""
    f = None
    try:
        f = open(filepath, 'r', encoding='utf-8')
        content = f.read()
        process(content)
        return content
    except Exception as e:
        print(f"错误: {e}")
        return None
    finally:
        if f is not None:
            f.close()


# ============================================================================
# 错误处理优化示例
# ============================================================================

def specific_exception_handling(data: Any) -> bool:
    """捕获具体的异常类型"""
    try:
        process(data)
        return True
    except ValueError as e:
        print(f"值错误: {e}")
        return False
    except TypeError as e:
        print(f"类型错误: {e}")
        return False


def logging_exception(data: Any) -> bool:
    """记录异常而不是静默忽略"""
    import logging
    try:
        risky_operation(data)
        return True
    except ValueError as e:
        logging.error(f"操作失败: {e}")
        return False


def no_return_in_finally() -> str:
    """避免在 finally 块中使用 return"""
    result = "默认值"
    try:
        result = risky_operation()
    except ValueError as e:
        raise  # 重新抛出异常
    finally:
        # 只进行清理操作，不使用 return
        cleanup()
    return result  # 在 finally 外部返回


def none_as_default(items: Optional[List[str]] = None) -> List[str]:
    """使用 None 作为默认值，避免可变默认参数问题"""
    if items is None:
        items = []
    items.append("new_item")
    return items


def is_none_comparison(value: Any) -> str:
    """使用 is None 比较"""
    if value is None:
        return "是None"
    else:
        return value


def safe_dictionary_access(data: Dict[str, Any], key: str, default: Any = None) -> Any:
    """安全的字典访问 - 使用 get()"""
    return data.get(key, default)


def safe_division(a: float, b: float) -> Optional[float]:
    """安全的除法 - 检查除数"""
    if b == 0:
        print("错误: 除数不能为零")
        return None
    return a / b


def safe_index_access(items: List[Any], idx: int, default: Any = None) -> Any:
    """安全的索引访问"""
    try:
        return items[idx]
    except IndexError:
        print(f"警告: 索引 {idx} 超出范围")
        return default


# ============================================================================
# 代码质量优化示例
# ============================================================================

class DataProcessor:
    """数据处理器类 - 遵循命名规范"""
    
    def __init__(self, data: List[Dict], config: Dict):
        self.data = data
        self.config = config
    
    def process(self, options: Dict = None) -> List[Dict]:
        """处理数据 - 已拆分为多个小函数"""
        options = options or {}
        
        self._validate_data()
        transformed = self._transform_data(options)
        self._save_results(transformed, options)
        
        return transformed
    
    def _validate_data(self) -> None:
        """验证数据"""
        if not self.data:
            raise ValueError("数据不能为空")
        
        if not isinstance(self.data, list):
            raise TypeError("数据必须是列表")
        
        for item in self.data:
            if not isinstance(item, dict):
                raise TypeError("每个数据项必须是字典")
    
    def _transform_data(self, options: Dict) -> List[Dict]:
        """转换数据"""
        allowed_keys = self.config.get('allowed_keys', [])
        uppercase_keys = options.get('uppercase_keys', False)
        
        transformed = []
        for item in self.data:
            processed = {}
            for key, value in item.items():
                if key in allowed_keys:
                    processed[key] = value
            
            if uppercase_keys:
                processed = {k.upper(): v for k, v in processed.items()}
            
            transformed.append(processed)
        
        return transformed
    
    def _save_results(self, results: List[Dict], options: Dict) -> None:
        """保存结果"""
        if options.get('save_to_file', False):
            filepath = options.get('output_path', 'output.json')
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)


def early_return_example(condition1: bool, condition2: bool, 
                         condition3: bool, condition4: bool) -> str:
    """使用卫语句（Guard Clauses）减少嵌套"""
    if not condition1:
        print("条件1不满足")
        return "失败1"
    
    print("条件1满足")
    
    if not condition2:
        print("条件2不满足")
        return "失败2"
    
    print("条件2满足")
    
    if not condition3:
        print("条件3不满足")
        return "失败3"
    
    print("条件3满足")
    
    if not condition4:
        print("条件4不满足")
        return "失败4"
    
    print("所有条件都满足！")
    return "成功"


# 遵循命名规范
def process_user_data(user_data: Dict[str, Any]) -> Dict[str, Any]:
    """处理用户数据 - 使用 snake_case"""
    return user_data


class UserDataProcessor:
    """用户数据处理器 - 使用 PascalCase"""
    
    def __init__(self, data: Dict[str, Any]):
        self.data = data
    
    def process(self) -> Dict[str, Any]:
        """处理数据"""
        return self.data


def calculate_price_optimized(quantity: int) -> float:
    """使用常量替代魔法数字"""
    if quantity > MAX_QUANTITY_LARGE:
        discount = DISCOUNT_LARGE
    elif quantity > MAX_QUANTITY_MEDIUM:
        discount = DISCOUNT_MEDIUM
    else:
        discount = DISCOUNT_SMALL
    
    base_price = quantity * BASE_PRICE
    return base_price * (1 - discount)


def logging_instead_of_print(data: Any) -> Any:
    """使用日志替代调试 print 语句"""
    import logging
    
    logging.debug("进入 debug_function")
    logging.debug(f"数据: {data}")
    
    result = process(data)
    
    logging.debug(f"结果: {result}")
    logging.debug("退出 debug_function")
    
    return result


# ============================================================================
# 辅助函数
# ============================================================================

def process(x: Any) -> Any:
    """模拟处理函数"""
    return x


def risky_operation() -> str:
    """模拟风险操作"""
    return "success"


def cleanup() -> None:
    """模拟清理操作"""
    pass


if __name__ == "__main__":
    print("这是一个优化后的示例代码文件")
    print("展示了如何修复常见的代码问题")
    
    # 示例用法
    items = [1, 2, 3, 4, 5]
    
    # 高效字符串拼接
    result = efficient_string_concat(items)
    print(f"\n高效字符串拼接: {result}")
    
    # 列表推导式
    result = list_comprehension_example(items)
    print(f"列表推导式: {result}")
    
    # 使用常量计算价格
    price = calculate_price_optimized(75)
    print(f"计算价格: {price:.2f}")
