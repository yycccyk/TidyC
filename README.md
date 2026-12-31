<div align="center">

# TidyC

**轻量、透明、纯开源的 Windows C 盘清理与磁盘整理工具**

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D4?style=flat-square&logo=windows)](https://github.com/yycccyk/TidyC)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-Pure%20Tkinter%20%C2%B7%20Zero%20Bloat-10B981?style=flat-square)](https://github.com/yycccyk/TidyC)
[![Release](https://img.shields.io/github/v/release/yycccyk/TidyC?style=flat-square&color=10B981&label=Release)](https://github.com/yycccyk/TidyC/releases/latest)
[![License](https://img.shields.io/badge/License-MIT-047857?style=flat-square)](LICENSE)

[核心特性](#-为什么选择-tidyc) ·
[功能模块](#-功能模块) ·
[清理范围](#-内置清理范围) ·
[安全机制](#-安全与透明机制) ·
[快速开始](#-快速开始) ·
[架构与扩展](#-架构与插件开发) ·
[常见问题](#-常见问题)

</div>

---

## ✨ 为什么选择 TidyC？

市面上的 C 盘清理软件常常伴随**广告弹窗、后台常驻、捆绑安装或收费会员**。**TidyC** 的目标是提供一个**完全开源、代码透明、零依赖膨胀**的本地桌面清理工具：

- **纯净无捆绑**：基于 Python 标准库 `tkinter` 构建现代浅色桌面界面，唯一运行时依赖仅 `send2trash`，无后台驻留、无遥测上报、无广告。
- **精细可控**：支持按**分类卡片**、**文件级详情弹窗**（可搜索过滤、逐个勾选、定位到资源管理器）与**忽略项列表**灵活管理清理内容。
- **安全边界清晰**：内置系统核心目录白名单与三级风险分级（`SAFE` / `CAUTION` / `DANGEROUS`），高风险项默认不勾选并强制二次确认。
- **操作全程可审计**：每次清理自动生成结构化 `.jsonl` 审计日志，删了什么、释放多少空间、哪些路径受保护或失败一目了然。

---

## 📦 功能模块

| 模块 | 说明 | 安全策略 |
| --- | --- | --- |
| **C盘清理** | 扫描并分类展示 28 项常用软件缓存、微信/QQ 专清与 Windows 系统垃圾，支持按风险等级快速筛选与详情逐文件勾选 | 安全缓存直接删除；谨慎/高风险项优先移入回收站并二次确认 |
| **重复文件清理** | 指定目录与最小阈值后，按「文件体积分组 → MD5 哈希比对」精准识别重复副本，默认保留每组第 1 份 | 多余副本移入 Windows 回收站，可随时还原 |
| **大文件迁移** | 扫描 `C:\Users` 等目录中的大体积文件（按大小降序 Top 200），支持一键定位与批量迁移至其他盘符 | 重名文件自动添加序号后缀，避免静默覆盖 |
| **隐私清理** | 扫描最近使用文档、跳转列表、剪贴板缓存、缩略图缓存、预读取与 Edge 历史相关缓存 | 敏感历史默认不勾选；支持逐项勾选与审计记录 |
| **忽略项与日志** | 管理在 C 盘清理中忽略的项目（支持单个或全部恢复），并支持侧边栏一键打开清理日志目录 | 本地持久化于 `%LOCALAPPDATA%\Custodian\ignored.json` |

---

## 🧹 内置清理范围

TidyC 内置 **28 项**扫描规则，界面中按 4 大分组展示：

<details>
<summary><b>展开查看全部 28 项内置清理规则</b></summary>

1. **常用软件 (`apps`)**
   - `apps.edge` — Edge 浏览器缓存
   - `apps.ie` — IE 浏览器临时文件
   - `apps.office` — Microsoft Office 缓存
   - `apps.onedrive` — OneDrive 缓存与日志
   - `apps.vscode` — VS Code 缓存与工作区历史缓存
   - `apps.wecom` — 企业微信缓存
   - `apps.doubao` — 豆包桌面端缓存
   - `apps.downloads` — 我的下载（⚠️ 默认不勾选）
2. **微信 / QQ 专清 (`wechat` / `qq`)**
   - `apps.wechat` — 微信电脑版专清（图片、视频、文件等过期缓存）
   - `apps.qq` — QQ / TIM 电脑版专清
3. **Windows 可清理内容 (`windows`)**
   - `windows.temp` — 系统与用户临时文件
   - `windows.recycle` — 回收站
   - `windows.cache` — 系统缓存文件
   - `windows.other` — 其他系统可清理文件
   - `windows.logs` — 系统日志文件
   - `windows.diagnostic` — 系统诊断数据
   - `windows.security_center` — 系统安全中心缓存
   - `windows.dotnet` — .NET Framework 临时/缓存
   - `windows.thumbnail` — 缩略图缓存
   - `windows.update_cache` — Windows 更新下载缓存
   - `windows.update_backup` — 升级补丁备份
   - `windows.installer_residue` — 安装包残留文件
   - `windows.memory_dump` — 内存转储文件 (`MEMORY.DMP`)
   - `windows.minidump` — 小型转储文件 (`Minidump`)
   - `windows.restore` — 系统还原点（需管理员）
   - `windows.old` — 旧版系统文件 `Windows.old`（⚠️ 高风险，默认不勾选）
   - `windows.hibernate` — 系统休眠文件 `hiberfil.sys`（⚠️ 关闭休眠以释放空间，默认不勾选）
   - `windows.pagefile` — 转移虚拟内存指引项

</details>

---

## 🛡️ 安全与透明机制

### 1. 三级风险分级

| 等级 | 界面标识 | 默认勾选 | 清理方式与确认策略 |
| --- | --- | --- | --- |
| `SAFE` | 绿色「安全」 | 默认勾选（部分大目录除外） | 直接删除临时缓存以立即释放空间 |
| `CAUTION` | 橙色「谨慎」 | 视规则而定 | 优先通过 `send2trash` 移入回收站 |
| `DANGEROUS` | 红色「高风险」 | **默认不勾选** | 需额外触发高风险二次确认对话框方可清理 |

### 2. 系统路径保护 (`safety.py`)

清理引擎在执行删除前会统一经过 `filter_safe_paths()` 校验，硬编码拦截以下关键路径（仅放行明确声明的 `C:\Windows\Temp`、`C:\Windows\Logs`、`C:\Windows\SoftwareDistribution\Download`、`C:\Windows\Prefetch`、`C:\Windows\minidump`、`C:\Windows\MEMORY.DMP`）：

- 系统核心目录：`C:\Windows\System32`、`SysWOW64`、`WinSxS`、`Boot`、`Fonts`
- 程序与默认配置：`C:\Program Files`、`C:\Program Files (x86)`、`C:\Users\Default`、`Start Menu`
- 盘符根目录与关键系统文件：`C:\`、`NTUSER.DAT`、`NTUSER.DAT.log`、`usrclass.dat`

### 3. 全程 JSONL 审计日志 (`audit.py`)

每次清理都会在 `%LOCALAPPDATA%\Custodian\logs\clean_YYYYMMDD_HHMMSS.jsonl` 写入逐条记录：

```json
{"ts": "2026-12-31T14:00:00", "action": "delete", "path": "C:\\Users\\...\\Temp\\foo.tmp", "size": 1048576, "ok": true, "error": null, "item_id": "windows.temp"}
```

---

## 🚀 快速开始

### 运行环境要求

- **操作系统**：Windows 10 / Windows 11
- **Python 版本**：Python 3.10+（需包含标准库 `tkinter`，Windows 官方安装包默认自带）

### 方式一：直接下载 EXE（推荐，开箱即用）

前往 [GitHub Releases](https://github.com/yycccyk/TidyC/releases/latest) 下载最新版的 **`TidyC.exe`**，无需安装 Python，直接双击即可运行（已内置管理员权限清单）。

### 方式二：从源码运行

```bash
git clone https://github.com/yycccyk/TidyC.git
cd TidyC

python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"

python -m custodian
```

或直接双击项目根目录的 **`启动TidyC.bat`**（会自动请求管理员权限并优先启动 `dist\TidyC.exe`，未打包时自动调用 `.venv` 或系统 Python 从源码启动）。

### 方式三：打包为单文件 EXE

```bash
pip install -e ".[dev]"
pyinstaller packaging/custodian.spec
```

打包完成后生成单文件 **`dist\TidyC.exe`**（已嵌入 `packaging/admin.manifest` 管理员权限清单），可脱离 Python 环境双击运行。

> 💡 **提示**：若从源码以普通用户权限启动，也可以随时点击界面左下角的 **「普通权限 · 点击提权」** 一键以管理员身份重启，以清理系统更新缓存、转储文件等受限目录。

---

## 🏗️ 架构与插件开发

### 目录结构

```text
src/custodian/
├── main.py                 # 入口：启用 Windows High-DPI 感知并启动主窗口
├── engine/
│   ├── base.py             # BaseCleaner 抽象基类
│   ├── registry.py         # 清理插件注册表
│   ├── scanner.py          # 并发/进度驱动的扫描引擎
│   ├── cleaner.py          # 安全过滤、回收站/删除、提权占用接管与审计
│   ├── safety.py           # 受保护系统路径与关键文件白名单策略
│   ├── audit.py            # JSONL 审计日志记录器
│   ├── present.py          # 扫描结果 UI 分组呈现
│   └── winpriv.py          # UAC 提权检测与文件属性/权限处理
├── cleaners/
│   ├── apps/               # 浏览器、Office、VS Code、微信、QQ、企业微信、豆包等规则
│   └── windows/            # 临时文件、更新备份、转储、日志、休眠、回收站等规则
├── modules/                # 重复文件查找、大文件扫描迁移、隐私清理
└── gui/                    # 纯 tkinter 现代桌面界面、矢量图标生成与工作线程
```

### 管道流程

```mermaid
flowchart LR
    A[ScanEngine] -->|调用已注册| B[BaseCleaner 插件]
    B -->|生成| C[CleanCategory / CleanItem]
    C -->|呈现到| D[GUI 分类卡片与详情弹窗]
    D -->|用户勾选确认| E[CleanEngine]
    E --> F{safety.py 校验}
    F -->|拦截| G[记录 blocked 到审计日志]
    F -->|放行| H[删除 / send2trash / 系统命令]
    H --> I[写入 clean_*.jsonl]
```

### 新增一个清理插件

1. 在 `src/custodian/cleaners/` 下继承 `BaseCleaner` 并实现 `scan()`：

```python
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, CleanItem, RiskLevel


class MyAppCleaner(BaseCleaner):
    id = "apps.myapp"
    name = "MyApp 缓存"
    group = "apps"
    order = 50

    def scan(self, progress=None) -> CleanCategory:
        item = CleanItem(
            id="apps.myapp.cache",
            name="MyApp 临时缓存",
            description="清理应用运行产生的缓存文件",
            paths=[r"C:\Users\...\AppData\Local\MyApp\Cache"],
            size_bytes=0,  # 使用 custodian.engine.size.dir_size 计算真实大小
            selected=True,
            risk=RiskLevel.SAFE,
        )
        return CleanCategory(id=self.id, name=self.name, items=[item], order=self.order)
```

2. 在 [`src/custodian/engine/registry.py`](src/custodian/engine/registry.py) 的 `_load_builtin_cleaners()` 中注册实例即可自动出现在扫描列表与 GUI 中。

### 运行单元测试

```bash
pytest -v
```

---

## ❓ 常见问题

<details>
<summary><b>为什么部分系统项目无法删除或提示失败？</b></summary>

1. **权限不足**：系统更新缓存、Windows 日志、内存转储等目录需要管理员权限。点击界面左下角 **「普通权限 · 点击提权」** 或使用 `TidyC.exe` 即可。
2. **文件被占用**：浏览器、微信、QQ 等软件正在运行时会锁定缓存文件，关闭对应程序后重试即可。

</details>

<details>
<summary><b>误把某个清理项点成了「忽略」怎么办？</b></summary>

在左侧导航切换到 **「忽略项」** 页面，点击对应项目右侧的 **「恢复」**（或右上角 **「全部恢复」**），回到「C盘清理」重新扫描即可恢复显示。

</details>

<details>
<summary><b>清理后想确认具体删除了哪些文件？</b></summary>

点击左侧导航 **「清理日志」** 即可直接打开 `%LOCALAPPDATA%\Custodian\logs` 目录，所有清理记录均按时间戳保存在 `.jsonl` 文件中。

</details>

---

## 🤝 参与贡献与开源协议

- 欢迎提交 Issue 与 Pull Request！开发规范与提交流程请见 [CONTRIBUTING.md](CONTRIBUTING.md)。
- 本项目基于 [MIT License](LICENSE) 开源。
