"""
示例代码 - 包含各种待检测问题
================================

这个文件包含了多种代码问题，用于演示智能代码优化助手的检测能力。

问题类型包括：
- 性能问题（字符串拼接、循环append、嵌套循环等）
- 资源泄漏（文件句柄未关闭等）
- 潜在错误（异常处理不当、可变默认参数等）
- 代码质量问题（函数过长、命名不规范等）
"""

import os
import re


# ============================================================================
# 性能问题示例
# ============================================================================

def inefficient_string_concat(items):
    """低效的字符串拼接 - 循环中使用+="""
    result = ""
    for item in items:
        result += str(item) + ", "
    return result


def loop_with_append(numbers):
    """循环中使用append构建列表"""
    result = []
    for num in numbers:
        if num > 0:
            result.append(num * 2)
    return result


def nested_loops_example(list_a, list_b):
    """嵌套循环 - 可能的O(n²)复杂度"""
    matches = []
    for item_a in list_a:
        for item_b in list_b:
            if item_a == item_b:
                matches.append(item_a)
    return matches


def regex_in_loop(texts, pattern_str):
    """循环中编译正则表达式"""
    results = []
    for text in texts:
        pattern = re.compile(pattern_str)
        matches = pattern.findall(text)
        results.extend(matches)
    return results


# 全局变量
GLOBAL_COUNTER = 0

def access_global_in_loop(items):
    """循环中访问全局变量"""
    global GLOBAL_COUNTER
    for item in items:
        GLOBAL_COUNTER += 1
        process(item)


def manual_sum(numbers):
    """手动累加而不是使用sum()"""
    total = 0
    for num in numbers:
        total += num
    return total


def unnecessary_list_comp(items):
    """不必要的列表创建"""
    for x in [i * 2 for i in range(1000)]:
        process(x)


def import_inside_function(value):
    """函数内部导入模块"""
    import json
    return json.dumps({"value": value})


def function_in_loop(items):
    """循环中定义函数"""
    results = []
    for item in items:
        def transform(x):
            return x * 2
        results.append(transform(item))
    return results


# ============================================================================
# 资源泄漏示例
# ============================================================================

def file_not_closed(filepath):
    """文件句柄未正确关闭"""
    f = open(filepath, 'r')
    content = f.read()
    # 忘记关闭文件！
    return content


def file_in_try_without_finally(filepath):
    """try块中打开文件但finally中未关闭"""
    try:
        f = open(filepath, 'r')
        content = f.read()
        # 处理内容
        process(content)
        # 如果process抛出异常，文件不会关闭
    except Exception as e:
        print(f"错误: {e}")
    # 没有finally块关闭文件


# ============================================================================
# 潜在错误示例
# ============================================================================

def bare_except_example(data):
    """裸except语句"""
    try:
        process(data)
    except:  # 裸except！
        pass  # 静默忽略所有错误


def too_broad_exception(data):
    """捕获过于宽泛的异常"""
    try:
        risky_operation(data)
    except Exception as e:  # 捕获所有异常
        print(f"出错了")


def return_in_finally():
    """finally块中的return语句"""
    try:
        result = risky_operation()
        return result
    except ValueError as e:
        raise e
    finally:
        return "这会覆盖上面的返回值！"  # 问题！


def mutable_default_arg(items=[]):
    """可变默认参数"""
    items.append("new_item")
    return items


def compare_with_none(value):
    """使用==比较None"""
    if value == None:
        return "是None"
    else:
        return value


def dictionary_key_risk(data, key):
    """字典键访问风险"""
    return data[key]  # 如果key不存在会抛出KeyError


def division_risk(a, b):
    """除零风险"""
    return a / b  # 如果b为0会抛出ZeroDivisionError


def index_risk(items, idx):
    """索引越界风险"""
    return items[idx]  # 如果idx超出范围会抛出IndexError


# ============================================================================
# 代码质量问题示例
# ============================================================================

class VeryLongFunction:
    """包含过长函数的类"""
    
    def process_data(self, data, config, options, settings, params, extra_args):
        """函数过长且参数过多"""
        # 验证数据（20行）
        if not data:
            raise ValueError("数据不能为空")
        
        if not isinstance(data, list):
            raise TypeError("数据必须是列表")
        
        for item in data:
            if not isinstance(item, dict):
                raise TypeError("每个数据项必须是字典")
        
        # 转换数据（30行）
        transformed = []
        for item in data:
            # 复杂的转换逻辑
            processed = {}
            for key, value in item.items():
                if key in config.get('allowed_keys', []):
                    processed[key] = value
            
            if options.get('uppercase_keys', False):
                processed = {k.upper(): v for k, v in processed.items()}
            
            if settings.get('add_timestamp', False):
                processed['timestamp'] = get_current_time()
            
            if params.get('validate_schema', False):
                if not validate_schema(processed, params['schema']):
                    raise ValueError(f"数据项不符合模式: {item}")
            
            transformed.append(processed)
        
        # 保存数据（20行）
        if extra_args.get('save_to_file', False):
            filepath = extra_args.get('output_path', 'output.json')
            with open(filepath, 'w') as f:
                import json
                json.dump(transformed, f, indent=2)
        
        if extra_args.get('send_to_api', False):
            api_url = extra_args.get('api_url')
            for item in transformed:
                send_to_api(item, api_url)
        
        # 返回结果
        return transformed


def DeepNestingExample(condition1, condition2, condition3, condition4, condition5):
    """深层嵌套示例"""
    if condition1:
        print("条件1满足")
        if condition2:
            print("条件2满足")
            if condition3:
                print("条件3满足")
                if condition4:
                    print("条件4满足")
                    if condition5:
                        print("所有条件都满足！")
                        return "成功"
                    else:
                        print("条件5不满足")
                        return "失败5"
                else:
                    print("条件4不满足")
                    return "失败4"
            else:
                print("条件3不满足")
                return "失败3"
        else:
            print("条件2不满足")
            return "失败2"
    else:
        print("条件1不满足")
        return "失败1"


# 命名不规范
def ProcessUserData(UserDataObject):
    """函数名使用PascalCase（应该是snake_case）"""
    return UserDataObject


class userDataProcessor:
    """类名使用snake_case（应该是PascalCase）"""
    
    def __init__(self, data):
        self.data = data
    
    def PROCESS(self):
        """方法名全大写"""
        return self.data


# 魔法数字
def calculate_price(quantity):
    """使用魔法数字"""
    if quantity > 100:
        discount = 0.15  # 魔法数字！
    elif quantity > 50:
        discount = 0.10  # 魔法数字！
    else:
        discount = 0.05  # 魔法数字！
    
    base_price = quantity * 99.99  # 魔法数字！
    return base_price * (1 - discount)


# 调试print语句
def debug_function(data):
    """包含调试print语句"""
    print("进入debug_function")
    print(f"数据: {data}")
    
    result = process(data)
    
    print(f"结果: {result}")
    print("退出debug_function")
    
    return result


# ============================================================================
# 辅助函数（用于上面的示例）
# ============================================================================

def process(x):
    """模拟处理函数"""
    return x


def risky_operation():
    """模拟风险操作"""
    return "success"


def get_current_time():
    """模拟获取时间"""
    import time
    return time.time()


def validate_schema(data, schema):
    """模拟模式验证"""
    return True


def send_to_api(data, url):
    """模拟发送到API"""
    pass


# TODO: 重构这个函数以提高性能
# FIXME: 这里有一个已知的bug
def todo_example():
    """包含TODO注释的函数"""
    # TODO: 优化这个算法
    # FIXME: 修复边界条件问题
    pass


if __name__ == "__main__":
    # 测试代码
    print("这是一个包含各种问题的示例代码文件")
    print("用于演示智能代码优化助手的检测能力")
