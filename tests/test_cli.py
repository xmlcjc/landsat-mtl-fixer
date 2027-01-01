# -*- coding: utf-8 -*-
"""fix_mtl.py 命令行端到端测试：目录批量、参数校验、退出码。"""

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import fix_mtl  # noqa: E402

TOOL_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = TOOL_DIR / "测试样例数据" / "LC09_L1TP_123032_20260101_20260101_02_T1"
SAMPLE_NAME = "LC09_L1TP_123032_20260101_20260101_02_T1_MTL.txt"


def run_cli(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fix_mtl.main([str(a) for a in argv])
    return code, buf.getvalue()


class CLITest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="mtl_cli_"))
        self.scene = self.tmp / "影像 目录"
        shutil.copytree(SAMPLE_DIR, self.scene)
        self.mtl = self.scene / SAMPLE_NAME
        self.orig = self.mtl.read_bytes()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_01_目录批量修复(self):
        code, out = run_cli(self.scene)
        self.assertEqual(code, 0, out)
        self.assertIn("全部处理完成", out)
        self.assertIn("LANDSAT_8", self.mtl.read_text(encoding="utf-8"))
        self.assertTrue((self.scene / fix_mtl.BACKUP_DIR_NAME).is_dir())

    def test_02_目录默认不递归且可开启递归(self):
        nested = self.tmp / "外层" / "子目录"
        nested.mkdir(parents=True)
        shutil.copy2(self.mtl, nested / SAMPLE_NAME)
        code, out = run_cli(self.tmp / "外层")
        self.assertEqual(code, 1)
        self.assertIn("未找到 *_MTL.txt", out)
        self.assertEqual((nested / SAMPLE_NAME).read_bytes(), self.orig)

        code, out = run_cli("--recursive", self.tmp / "外层")
        self.assertEqual(code, 0, out)
        self.assertIn("LANDSAT_8", (nested / SAMPLE_NAME).read_text(encoding="utf-8"))

    def test_03_诊断与还原支持目录(self):
        code, out = run_cli("--diagnose", self.scene)
        self.assertEqual(code, 0, out)
        self.assertIn("【诊断】", out)
        self.assertEqual(self.mtl.read_bytes(), self.orig, "诊断不得修改文件")

        run_cli(self.scene)
        self.assertIn("LANDSAT_8", self.mtl.read_text(encoding="utf-8"))
        code, out = run_cli("--restore", self.scene)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.mtl.read_bytes(), self.orig)

    def test_04_自检仍按目录处理(self):
        code, out = run_cli("--self-check", self.scene)
        self.assertEqual(code, 0, out)
        self.assertIn("【自检】", out)
        self.assertIn("命名状态正常", out)

    def test_05_非法参数组合给出中文错误并返回1(self):
        cases = [
            (["--compat", "--minimal", self.mtl], "--compat 与 --minimal 不能同时使用"),
            (["--backup", "x.txt", self.mtl], "--backup 只能与 --restore 一起使用"),
            (["--hdr-overwrite", self.scene], "--hdr-overwrite 只能与 --make-hdr 一起使用"),
            (["--restore", "--compat", self.mtl], "--compat 不能与 --restore 同时使用"),
            (["--diagnose", "--self-check", self.scene], "不能同时使用"),
            (["--self-check", "--recursive", self.scene],
             "--recursive 不能与 --self-check 同时使用"),
            (["--make-hdr", "--recursive", self.scene],
             "--recursive 不能与 --make-hdr 同时使用"),
        ]
        for argv, expected in cases:
            with self.subTest(argv=argv):
                code, out = run_cli(*argv)
                self.assertEqual(code, 1, out)
                self.assertIn("【失败】", out)
                self.assertIn(expected, out)
        self.assertEqual(self.mtl.read_bytes(), self.orig)

    def test_06_过时参数提示但仍可执行(self):
        code, out = run_cli("--overwrite", self.mtl)
        self.assertEqual(code, 0, out)
        self.assertIn("已过时", out)
        self.assertIn("LANDSAT_8", self.mtl.read_text(encoding="utf-8"))

    def test_07_非MTL命名文件被目录扫描忽略(self):
        (self.scene / "notes.txt").write_text("hello", encoding="utf-8")
        self.assertEqual(fix_mtl.expand_mtl_paths([self.scene]), [self.mtl])
        self.assertTrue(fix_mtl.is_mtl_filename("A_MTL_ENVI56.txt"))
        self.assertFalse(fix_mtl.is_mtl_filename("readme.md"))

    def test_08_dry_run不写文件且参数校验(self):
        code, out = run_cli("--dry-run", self.mtl)
        self.assertEqual(code, 0, out)
        self.assertIn("试运行", out)
        self.assertIn("SPACECRAFT_ID", out)
        self.assertIn("日志：未写（试运行）", out)
        self.assertNotIn("日志：None", out)
        self.assertEqual(self.mtl.read_bytes(), self.orig)
        self.assertFalse((self.scene / fix_mtl.BACKUP_DIR_NAME).exists())

        code, out = run_cli("--dry-run", "--keep-backups", "2", self.mtl)
        self.assertEqual(code, 1)
        self.assertIn("不能同时使用", out)
        code, out = run_cli("--keep-backups", "0", self.mtl)
        self.assertEqual(code, 1)
        self.assertIn("不小于 1", out)
        code, out = run_cli("--keep-backups", "2", "--restore", self.mtl)
        self.assertEqual(code, 1)
        self.assertIn("--keep-backups 不能与 --restore 同时使用", out)

    def test_09_keep_backups清理旧备份(self):
        for _ in range(3):
            code, out = run_cli("--keep-backups", "1", self.mtl)
            self.assertEqual(code, 0, out)
        self.assertEqual(len(fix_mtl.find_backups(self.mtl)), 2)
        chosen, _notes = fix_mtl.select_restore_backup(self.mtl)
        self.assertEqual(chosen.read_bytes(), self.orig)


if __name__ == "__main__":
    unittest.main(verbosity=2)
