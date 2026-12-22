# Custodian

开源 Windows **C 盘清理工具**，功能对标常见清理大师类产品：分类扫描、预览勾选、一键清理，并附带重复文件、大文件迁移与隐私痕迹清理。

> 默认将可删文件移入回收站；高风险项需二次确认。建议以**管理员身份**运行以覆盖更多系统目录。

## 功能

| 模块 | 说明 |
|------|------|
| **C盘清理** | 常用软件缓存、微信/QQ 专清、Windows 临时/更新/转储/回收站等 |
| **重复文件清理** | 按大小 + MD5 查找重复，勾选后移入回收站 |
| **大文件迁移** | 扫描大文件并移动到其他磁盘 |
| **隐私清理** | 最近文档、跳转列表、预读取、缩略图等痕迹 |

## 要求

- Windows 10 / 11
- Python 3.10+（需带 tkinter；官方安装包默认包含）

## 安装与运行

```bash
cd Custodian
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m custodian
```

或双击根目录 **`启动Custodian.bat`**（优先启动已打包的 exe，否则用虚拟环境）。

## 打包为一键 exe

```bash
pip install -e ".[dev]"
pyinstaller packaging/custodian.spec
```

产物为单文件：`dist\Custodian.exe`（已带管理员清单）。双击即可运行。

## 架构

```
src/custodian/
  engine/          # 扫描、清理、安全策略、审计日志、插件注册
  cleaners/        # Windows / 应用清理规则（可扩展）
  modules/         # 重复文件、大文件、隐私
  gui/             # tkinter 桌面界面
```

新增清理项：实现 `BaseCleaner`，在 `engine/registry.py` 中注册即可。

## 安全说明

- 受保护路径（如 `System32`、`Program Files` 根目录）不会被整目录删除
- 危险项（`Windows.old`、休眠文件、下载目录、聊天文件等）默认不勾选
- 每次清理写入 `%LOCALAPPDATA%\Custodian\logs\clean_*.jsonl`

## 开源协议

MIT — 见 [LICENSE](LICENSE)。

## 贡献

见 [CONTRIBUTING.md](CONTRIBUTING.md)。
