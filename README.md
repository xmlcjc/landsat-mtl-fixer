# Landsat 元数据修复工具

把 Landsat 8/9 的 `*_MTL.txt` 拖进来，工具先备份原件，再把修复后的内容原地写回同名 `*_MTL.txt` —— ENVI 5.6 只认这个命名。

> 只改元数据文本，不动任何 TIF、不重命名、不移动文件。

## 功能

- **原地覆盖 + 自动备份**：修复前把原件复制到 `_MTL_原始备份/`，失败时保留原件不动
- **两种补丁模式**：兼容模式（Collection 2 / Level-2）、最小补丁（Collection 1 / Level-1），支持自动判定
- **幂等**：重复运行先备份但不重复改写
- **附带能力**：还原备份（自动选未打补丁的原件备份）、元数据诊断、目录自检、生成 `.hdr` 文件
- **安全试运行**：`--dry-run` 只预览改动，不备份、不写入
- **批量与备份治理**：支持直接传目录（`--recursive` 递归子目录），`--keep-backups N` 只保留最新 N 份备份并始终保留原件备份

## 使用方式

| 方式 | 操作 |
|---|---|
| 窗口版 | 双击 `exe\Landsat元数据修复工具_窗口版.exe`，把 MTL 文件或数据目录拖进窗口 |
| 命令行版 | 双击 `exe\Landsat元数据修复工具.exe`，或 `修复Landsat元数据.bat <路径>` |
| 源码运行 | `python fix_mtl.py <路径>` / `python gui_mtl.py` |

支持的参数：`--compat`（强制兼容模式）、`--minimal`（强制最小补丁）、`--envi56`（另存留档）、`--restore`（还原备份）、`--diagnose`（诊断）、`--self-check`（目录自检）、`--make-hdr`（生成 hdr）、`--recursive`（递归目录）、`--dry-run`（试运行预览）、`--keep-backups N`（只保留最新 N 份备份）。修复、还原、诊断都支持直接传目录；非法的参数组合会给出中文错误并返回非 0 退出码。

完整说明见 [使用说明.md](使用说明.md)，构建与验证记录见 [测试记录.md](测试记录.md)。

## 构建

需要 Python 3.10+；依赖见 [requirements.txt](requirements.txt)（核心逻辑只用标准库，`tkinterdnd2` 仅用于窗口版拖拽，`pyinstaller` 用于打包）：

```powershell
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --workpath build/cli --distpath exe "build\Landsat元数据修复工具.spec"
python -m PyInstaller --noconfirm --clean --workpath build/gui --distpath exe "build\Landsat元数据修复工具_窗口版.spec"
```

产物位于 `exe/`（图标与版本资源来自 `build/app.ico`、`build/version_cli.txt`、`build/version_gui.txt`）。图标与版本资源可复现生成：

```powershell
python tools/make_icon.py      # 重新生成 build/app.ico
python tools/sync_version.py   # 按 fix_mtl.APP_VERSION 重写 build/version_*.txt
```

## 测试

```powershell
python -m unittest discover -s tests -v
```

- 测试分三部分：核心逻辑（`tests/test_fix_mtl.py`）、命令行端到端（`tests/test_cli.py`）、窗口版界面（`tests/test_gui.py`）。
- 界面测试需要可用的桌面 Tk：若 Python 安装路径含中文（如 `D:\工具包\miniconda3`）导致 `Can't find a usable init.tcl`，请先设置环境变量 `TCL_LIBRARY` / `TK_LIBRARY`，分别指向安装目录下的 `Library\lib\tcl8.6`、`Library\lib\tk8.6`。

## 已知限制

- 仅支持 Python 3 标准库运行，无需第三方库；窗口版的拖拽功能依赖 `tkinterdnd2`，缺失时自动降级为点击选择
- 已在 ENVI 5.6 上验证 Collection 2 Level-2 数据；其他 ENVI 小版本、真实生产 MTL 建议先用 `--diagnose` 核对
- 仅在 Windows 上验证；界面版本 v2.2（Release 标签 v2.2.0，提供免安装 zip `Landsat-MTL-Fixer-v2.2-win64.zip` 及两个英文名单文件 exe）
