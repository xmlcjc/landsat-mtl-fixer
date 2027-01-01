# -*- coding: utf-8 -*-
"""根据 fix_mtl.APP_VERSION 生成 PyInstaller 的 Windows 版本资源文件。

用法：
    python tools/sync_version.py
会重写 build/version_cli.txt 与 build/version_gui.txt。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import fix_mtl  # noqa: E402

TEMPLATE = """# UTF-8
# 由 tools/sync_version.py 根据 fix_mtl.APP_VERSION 生成，请勿手工修改
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({major}, {minor}, 0, 0),
    prodvers=({major}, {minor}, 0, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '080404b0',
        [StringStruct('CompanyName', 'landsat-mtl-fixer'),
         StringStruct('FileDescription', '{desc}'),
         StringStruct('FileVersion', '{major}.{minor}.0.0'),
         StringStruct('InternalName', '{internal}'),
         StringStruct('OriginalFilename', '{filename}'),
         StringStruct('ProductName', 'Landsat 元数据修复工具'),
         StringStruct('ProductVersion', '{version}')])
    ]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
"""

TARGETS = (
    ("version_cli.txt", "Landsat 元数据修复工具（命令行版）",
     "LandsatMTLRepairCLI", "Landsat元数据修复工具.exe"),
    ("version_gui.txt", "Landsat 元数据修复工具（窗口版）",
     "LandsatMTLRepairGUI", "Landsat元数据修复工具_窗口版.exe"),
)


def main() -> int:
    version = fix_mtl.APP_VERSION
    parts = version.split(".")
    major = int(parts[0])
    minor = int(parts[1]) if len(parts) > 1 else 0
    for name, desc, internal, filename in TARGETS:
        text = TEMPLATE.format(major=major, minor=minor, desc=desc,
                               internal=internal, filename=filename, version=version)
        target = ROOT / "build" / name
        target.write_text(text, encoding="utf-8", newline="\n")
        print(f"已生成 {target}（版本 {major}.{minor}.0.0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
