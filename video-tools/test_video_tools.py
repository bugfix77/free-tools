#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""video_tools 测试。运行：python -m unittest test_video_tools -v"""
import os
import shutil
import subprocess
import tempfile
import unittest

import video_tools as vt


class TestHelpers(unittest.TestCase):
    def test_human_size(self):
        self.assertEqual(vt.human_size(500), "500B")
        self.assertTrue(vt.human_size(2048).endswith("KB"))
        self.assertTrue(vt.human_size(5 * 1024 * 1024).endswith("MB"))

    def test_human_duration(self):
        self.assertEqual(vt.human_duration(None), "未知")
        self.assertIn("分", vt.human_duration(90))
        self.assertIn("时", vt.human_duration(3700))

    def test_build_extract_command(self):
        cmd = vt.build_extract_command("a.mp4", "a.m4a")
        self.assertIn("-vn", cmd)
        self.assertIn("copy", cmd)

    def test_extract_missing_ffmpeg_gives_guide(self):
        ok, msg = vt.extract_audio("x.mp4", ffmpeg="/nonexistent/ffmpeg")
        self.assertFalse(ok)
        self.assertIn("ffmpeg", msg)
        self.assertIn("等价命令", msg)

    def test_build_transcode_commands(self):
        cmds = vt.build_transcode_commands(["a.mp4", "b.mov"], "mp4-small", "out")
        self.assertEqual(len(cmds), 2)
        self.assertIn("scale=-2:720", cmds[0])
        self.assertTrue(cmds[0].endswith('"out/a.mp4"') or "out/a.mp4" in cmds[0])

    def test_write_command_script(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.sh")
            vt.write_command_script(['ffmpeg -y -i "a.mp4" "out/a.mp4"'], p, "out")
            text = open(p, encoding="utf-8").read()
            self.assertIn("mkdir -p", text)
            self.assertIn("ffmpeg", text)


@unittest.skipUnless(shutil.which("ffmpeg"), "需要 ffmpeg 生成示例视频")
class TestRealVideo(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.video = os.path.join(self.dir, "sample.mp4")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=10",
             "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
             "-c:v", "libx264", "-c:a", "aac", "-shortest", self.video],
            capture_output=True, check=True)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_info_ffprobe(self):
        info = vt.video_info(self.video)
        self.assertEqual(info["width"], 320)
        self.assertEqual(info["height"], 240)
        self.assertAlmostEqual(info["duration"], 2.0, delta=0.6)

    def test_info_fallback_mp4(self):
        info = vt.probe_mp4_fallback(self.video)
        self.assertIsNotNone(info)
        self.assertEqual(info["width"], 320)
        self.assertAlmostEqual(info["duration"], 2.0, delta=0.6)

    def test_extract_audio(self):
        ok, dst = vt.extract_audio(self.video)
        self.assertTrue(ok, dst)
        self.assertTrue(os.path.exists(dst))
        self.assertGreater(os.path.getsize(dst), 0)

    def test_collect_videos(self):
        found = vt.collect_videos(self.dir)
        self.assertEqual(len(found), 1)


if __name__ == "__main__":
    unittest.main()
