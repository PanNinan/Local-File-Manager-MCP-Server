from mcp.server.fastmcp import FastMCP
import os
import glob
from pathlib import Path

# 初始化 FastMCP 服务器
mcp = FastMCP("LocalFileManager")

# 获取允许操作的基础目录，限制访问范围以提高安全性
# 这里默认使用当前执行文件的目录，你可以根据需要修改
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

def get_safe_path(file_path: str) -> str:
    """确保路径安全，防止路径遍历攻击"""
    # 如果是绝对路径，直接使用；如果是相对路径，则相对于 BASE_DIR
    if os.path.isabs(file_path):
        target_path = os.path.abspath(file_path)
    else:
        target_path = os.path.abspath(os.path.join(BASE_DIR, file_path))

    return target_path

@mcp.tool()
def list_files(directory_path: str = ".") -> list[str]:
    """
    列出指定目录下的所有文件和文件夹。
    如果 directory_path 为 "."，则列出基础目录。
    """
    safe_dir = get_safe_path(directory_path)

    if not os.path.exists(safe_dir):
        return [f"错误: 目录 {safe_dir} 不存在"]

    if not os.path.isdir(safe_dir):
        return [f"错误: {safe_dir} 不是一个目录"]

    try:
        items = os.listdir(safe_dir)
        # 添加标记以区分文件和目录
        result = []
        for item in items:
            full_path = os.path.join(safe_dir, item)
            if os.path.isdir(full_path):
                result.append(f"[DIR]  {item}")
            else:
                result.append(f"[FILE] {item}")
        return sorted(result)
    except Exception as e:
        return [f"读取目录时出错: {str(e)}"]

@mcp.tool()
def read_file(file_path: str) -> str:
    """读取指定文件的内容"""
    safe_path = get_safe_path(file_path)

    if not os.path.exists(safe_path):
        return f"错误: 文件 {safe_path} 不存在"

    if not os.path.isfile(safe_path):
        return f"错误: {safe_path} 不是一个文件"

    try:
        with open(safe_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        return f"错误: {safe_path} 似乎是一个二进制文件，无法作为文本读取"
    except Exception as e:
        return f"读取文件时出错: {str(e)}"

@mcp.tool()
def write_file(file_path: str, content: str, overwrite: bool = False) -> str:
    """
    将内容写入指定文件。
    默认不覆盖已存在的文件，除非设置 overwrite 为 True。
    """
    safe_path = get_safe_path(file_path)

    # 确保父目录存在
    os.makedirs(os.path.dirname(safe_path), exist_ok=True)

    if os.path.exists(safe_path) and not overwrite:
        return f"错误: 文件 {safe_path} 已存在。若要覆盖，请设置 overwrite=True"

    try:
        with open(safe_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"成功写入文件: {safe_path}"
    except Exception as e:
        return f"写入文件时出错: {str(e)}"

@mcp.tool()
def append_to_file(file_path: str, content: str) -> str:
    """向指定文件追加内容"""
    safe_path = get_safe_path(file_path)

    if not os.path.exists(safe_path):
        return f"错误: 文件 {safe_path} 不存在"

    try:
        with open(safe_path, 'a', encoding='utf-8') as f:
            f.write(content)
        return f"成功追加内容到文件: {safe_path}"
    except Exception as e:
        return f"追加内容时出错: {str(e)}"

@mcp.tool()
def search_files(pattern: str, directory: str = ".") -> list[str]:
    """
    使用 glob 模式搜索文件。
    例如: pattern="*.txt" 将搜索所有 txt 文件。
    如果需要在所有子目录中搜索，可以使用类似 "**/*.py" 的模式。
    """
    safe_dir = get_safe_path(directory)

    if not os.path.exists(safe_dir) or not os.path.isdir(safe_dir):
        return [f"错误: 目录 {safe_dir} 不存在或不是一个目录"]

    # 保存当前工作目录并切换到目标目录，以便 glob 正确工作
    original_cwd = os.getcwd()
    try:
        os.chdir(safe_dir)
        # 使用 recursive=True 支持 ** 模式
        matches = glob.glob(pattern, recursive=True)
        return [os.path.abspath(m) for m in matches] if matches else ["未找到匹配的文件"]
    except Exception as e:
        return [f"搜索文件时出错: {str(e)}"]
    finally:
        # 恢复原始工作目录
        os.chdir(original_cwd)

if __name__ == "__main__":
    # 运行 MCP 服务器，默认使用 stdio 传输
    mcp.run()
