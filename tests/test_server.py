"""
Local File Manager MCP Server - 基础测试套件
"""
import os
import sys
import tempfile
import pytest

# 确保能导入 server 模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server


class TestGetSafePath:
    """测试路径安全处理函数"""

    def test_absolute_path_returned_as_is(self):
        """绝对路径应原样返回（标准化后）"""
        if sys.platform == "win32":
            path = "C:\\Users\\test\\file.txt"
        else:
            path = "/tmp/test/file.txt"
        result = server.get_safe_path(path)
        assert os.path.isabs(result)

    def test_relative_path_resolved_to_base_dir(self):
        """相对路径应基于 BASE_DIR 解析"""
        result = server.get_safe_path("somefile.txt")
        assert os.path.isabs(result)
        assert result.startswith(server.BASE_DIR)

    def test_dot_path_resolves_to_base_dir(self):
        """'.' 路径应解析为 BASE_DIR"""
        result = server.get_safe_path(".")
        assert os.path.normcase(result) == os.path.normcase(server.BASE_DIR)


class TestListFiles:
    """测试 list_files 工具"""

    def test_list_existing_directory(self, tmp_path):
        """列出存在的目录应返回内容列表"""
        (tmp_path / "file1.txt").write_text("hello")
        (tmp_path / "subdir").mkdir()

        result = server.list_files(str(tmp_path))
        assert isinstance(result, list)
        assert len(result) >= 2

        file_entries = [r for r in result if "[FILE]" in r]
        dir_entries = [r for r in result if "[DIR]" in r]
        assert len(file_entries) >= 1
        assert len(dir_entries) >= 1

    def test_list_nonexistent_directory(self):
        """列出不存在的目录应返回错误信息"""
        result = server.list_files("/nonexistent/path/xyz")
        assert len(result) == 1
        assert "错误" in result[0]

    def test_list_file_as_directory(self, tmp_path):
        """将文件路径作为目录传入应返回错误"""
        f = tmp_path / "test.txt"
        f.write_text("content")
        result = server.list_files(str(f))
        assert len(result) == 1
        assert "错误" in result[0]

    def test_result_is_sorted(self, tmp_path):
        """结果应按字母排序"""
        (tmp_path / "z_file.txt").write_text("z")
        (tmp_path / "a_file.txt").write_text("a")
        result = server.list_files(str(tmp_path))
        assert result == sorted(result)


class TestReadFile:
    """测试 read_file 工具"""

    def test_read_existing_text_file(self, tmp_path):
        """读取存在的文本文件应返回内容"""
        f = tmp_path / "hello.txt"
        f.write_text("Hello, MCP!", encoding="utf-8")
        result = server.read_file(str(f))
        assert result == "Hello, MCP!"

    def test_read_nonexistent_file(self):
        """读取不存在的文件应返回错误"""
        result = server.read_file("/nonexistent/file.txt")
        assert "错误" in result

    def test_read_directory_as_file(self, tmp_path):
        """将目录路径作为文件传入应返回错误"""
        result = server.read_file(str(tmp_path))
        assert "错误" in result

    def test_read_utf8_content(self, tmp_path):
        """读取包含中文的 UTF-8 文件"""
        f = tmp_path / "chinese.txt"
        f.write_text("你好，世界！", encoding="utf-8")
        result = server.read_file(str(f))
        assert result == "你好，世界！"


class TestWriteFile:
    """测试 write_file 工具"""

    def test_write_new_file(self, tmp_path):
        """写入新文件应成功"""
        target = tmp_path / "new.txt"
        result = server.write_file(str(target), "test content")
        assert "成功" in result
        assert target.read_text(encoding="utf-8") == "test content"

    def test_write_existing_file_no_overwrite(self, tmp_path):
        """不允许覆盖时写入已存在文件应返回错误"""
        target = tmp_path / "existing.txt"
        target.write_text("original", encoding="utf-8")
        result = server.write_file(str(target), "new content", overwrite=False)
        assert "错误" in result
        # 原内容未被修改
        assert target.read_text(encoding="utf-8") == "original"

    def test_write_existing_file_with_overwrite(self, tmp_path):
        """允许覆盖时写入已存在文件应成功"""
        target = tmp_path / "existing.txt"
        target.write_text("original", encoding="utf-8")
        result = server.write_file(str(target), "new content", overwrite=True)
        assert "成功" in result
        assert target.read_text(encoding="utf-8") == "new content"

    def test_write_creates_parent_directories(self, tmp_path):
        """写入时应自动创建不存在的父目录"""
        target = tmp_path / "a" / "b" / "c" / "deep.txt"
        result = server.write_file(str(target), "deep content")
        assert "成功" in result
        assert target.exists()


class TestAppendToFile:
    """测试 append_to_file 工具"""

    def test_append_to_existing_file(self, tmp_path):
        """向已存在文件追加内容应成功"""
        f = tmp_path / "log.txt"
        f.write_text("line1\n", encoding="utf-8")
        result = server.append_to_file(str(f), "line2\n")
        assert "成功" in result
        assert f.read_text(encoding="utf-8") == "line1\nline2\n"

    def test_append_to_nonexistent_file(self, tmp_path):
        """向不存在文件追加应返回错误"""
        result = server.append_to_file(str(tmp_path / "ghost.txt"), "content")
        assert "错误" in result


class TestSearchFiles:
    """测试 search_files 工具"""

    def test_search_by_extension(self, tmp_path):
        """按扩展名搜索应返回匹配文件"""
        (tmp_path / "a.py").write_text("python")
        (tmp_path / "b.py").write_text("python")
        (tmp_path / "c.txt").write_text("text")

        result = server.search_files("*.py", str(tmp_path))
        assert isinstance(result, list)
        py_files = [r for r in result if r.endswith(".py")]
        assert len(py_files) == 2

    def test_search_recursive(self, tmp_path):
        """递归搜索应能找到子目录中的文件"""
        subdir = tmp_path / "sub"
        subdir.mkdir()
        (subdir / "deep.py").write_text("deep")
        (tmp_path / "top.py").write_text("top")

        result = server.search_files("**/*.py", str(tmp_path))
        assert len([r for r in result if r.endswith(".py")]) >= 2

    def test_search_no_matches(self, tmp_path):
        """无匹配时应返回提示信息"""
        (tmp_path / "file.txt").write_text("text")
        result = server.search_files("*.xyz", str(tmp_path))
        assert "未找到" in result[0]

    def test_search_nonexistent_directory(self):
        """搜索不存在的目录应返回错误"""
        result = server.search_files("*.py", "/nonexistent/dir")
        assert "错误" in result[0]
