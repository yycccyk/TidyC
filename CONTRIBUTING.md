# 贡献指南

感谢参与 Custodian。

## 开发环境

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m custodian
```

## 添加清理规则

1. 在 `src/custodian/cleaners/` 下新增或扩展 cleaner，继承 `BaseCleaner`
2. 实现 `scan()`，返回 `CleanCategory`（只扫描，不删除）
3. 在 `engine/registry.py` 的 `_load_builtin_cleaners` 中注册
4. 为危险路径设置 `RiskLevel.CAUTION` / `DANGEROUS`，并默认 `selected=False`

## 代码约定

- Python 3.10+，类型标注尽量完整
- 清理逻辑与 GUI 分离，不要在界面里直接删文件
- 不要提交 `__pycache__`、`.venv`、个人日志

## 提交 PR

- 说明动机与测试方式（在哪些 Windows 版本上手动测过）
- 涉及删除行为的改动，请写明风险等级与默认勾选策略
