# tests 目录

存放 MCP Server 的单元测试。

## 运行测试

```bash
pip install pytest pytest-asyncio pytest-cov
pytest tests/ -v --cov=server --cov-report=term-missing
```
