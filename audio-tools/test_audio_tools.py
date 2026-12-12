"""audio_tools 测试：python -m unittest test_audio_tools -v"""
import os
import struct
import tempfile
import unittest
import wave

import audio_tools as at


def make_wav(path, seconds=1.0, rate=8000, channels=1):
    frames = int(rate * seconds)
    with wave.open(path, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack("<" + "h" * frames * channels,
                                   *([0] * frames * channels)))


def make_mp3(path, frames=100):
    """造一个最小 MP3：ID3v2 头 + MPEG1 Layer III 帧（128kbps/44100Hz）。"""
    # 帧头 FF FB 90 00：MPEG1 L3, 128kbps(idx9), 44100Hz(idx0)
    header = bytes([0xFF, 0xFB, 0x90, 0x00])
    frame_len = 144 * 128000 // 44100  # 417 字节
    frame = header + b"\x00" * (frame_len - 4)
    id3 = b"ID3" + bytes([3, 0, 0, 0, 0, 0, 0])  # 标签大小 0
    with open(path, "wb") as f:
        f.write(id3 + frame * frames)


class TestAudioTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.wav = os.path.join(self.tmp.name, "tone.wav")
        self.mp3 = os.path.join(self.tmp.name, "song.mp3")
        make_wav(self.wav, seconds=2.0)
        make_mp3(self.mp3)

    def tearDown(self):
        self.tmp.cleanup()

    def test_wav_info_fallback(self):
        info = at.info_wav(self.wav)
        self.assertAlmostEqual(info["时长秒"], 2.0, places=2)
        self.assertEqual(info["采样率Hz"], 8000)
        self.assertEqual(info["声道"], 1)

    def test_mp3_info_fallback(self):
        info = at.info_mp3(self.mp3)
        self.assertEqual(info["码率kbps"], 128)
        self.assertEqual(info["采样率Hz"], 44100)
        # 100 帧 × 417 字节 @128kbps ≈ 2.6 秒
        self.assertAlmostEqual(info["时长秒"], 2.6, delta=0.2)

    def test_audio_info_includes_size(self):
        info = at.audio_info(self.wav)
        self.assertIn("大小", info)
        self.assertEqual(info["时长"], "0:02")

    def test_audio_info_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            at.audio_info(os.path.join(self.tmp.name, "nope.wav"))

    def test_unknown_ext_degrades_with_hint(self):
        p = os.path.join(self.tmp.name, "x.flac")
        with open(p, "wb") as f:
            f.write(b"fLaC" + b"\x00" * 100)
        orig = at.info_ffprobe
        at.info_ffprobe = lambda _p: None
        try:
            info = at.audio_info(p)
        finally:
            at.info_ffprobe = orig
        self.assertIsNone(info["时长秒"])
        self.assertIn("提示", info)

    def test_parse_time(self):
        self.assertEqual(at.parse_time("90"), 90.0)
        self.assertEqual(at.parse_time("1:30"), 90.0)
        self.assertEqual(at.parse_time("00:01:30.5"), 90.5)
        with self.assertRaises(ValueError):
            at.parse_time("abc")

    def test_build_mp3_command(self):
        cmd = at.build_mp3_command("/a/b/录音.wav", "out", "128k")
        self.assertEqual(cmd[0], "ffmpeg")
        self.assertIn("128k", cmd)
        self.assertTrue(cmd[-1].endswith("录音.mp3"))

    def test_build_trim_command(self):
        cmd = at.build_trim_command("a.mp3", "b.mp3", start=10, end=90)
        joined = " ".join(cmd)
        self.assertIn("-ss 00:00:10.00", joined)
        self.assertIn("-to 00:01:30.00", joined)
        cmd2 = at.build_trim_command("a.mp3", "b.mp3", duration=30)
        self.assertIn("-t 00:00:30.00", " ".join(cmd2))

    def test_collect_audio_dir(self):
        files = at.collect_audio([self.tmp.name])
        self.assertEqual(len(files), 2)

    def test_script_mode_writes_file(self):
        cwd = os.getcwd()
        os.chdir(self.tmp.name)
        try:
            rc = at.main(["to-mp3", self.wav, "-o", "mp3out"])
            self.assertEqual(rc, 0)
            with open("to_mp3.sh", encoding="utf-8") as f:
                content = f.read()
            self.assertIn("libmp3lame", content)
            self.assertFalse(os.path.exists("mp3out"))  # 默认不执行
        finally:
            os.chdir(cwd)

    def test_trim_rejects_bad_range(self):
        rc = at.main(["trim", self.mp3, "--start", "90", "--end", "10"])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
