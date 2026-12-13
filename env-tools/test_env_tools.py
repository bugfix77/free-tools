import tempfile
import unittest
from pathlib import Path

import env_tools


class TestEnvTools(unittest.TestCase):
    def test_python_info(self):
        info = env_tools.python_info()
        self.assertTrue(info["version"][0].isdigit())
        self.assertTrue(info["executable"])

    def test_system_info(self):
        info = env_tools.system_info()
        self.assertIn("系统", info)
        self.assertIn("架构", info)

    def test_installed_packages_sorted_unique(self):
        pkgs = env_tools.installed_packages()
        self.assertGreater(len(pkgs), 0)
        names = [p[0].lower() for p in pkgs]
        self.assertEqual(names, sorted(set(names)))

    def test_version_satisfies(self):
        self.assertTrue(env_tools.version_satisfies("1.2.3", ">=1.0")[0])
        self.assertTrue(env_tools.version_satisfies("1.2.3", "==1.2.3")[0])
        self.assertFalse(env_tools.version_satisfies("1.2.3", ">=2.0")[0])
        self.assertTrue(env_tools.version_satisfies("1.4.5", "~=1.4")[0])
        self.assertFalse(env_tools.version_satisfies("2.0.0", "~=1.4")[0])
        self.assertTrue(env_tools.version_satisfies("1.2.9", "==1.2.*")[0])
        self.assertTrue(env_tools.version_satisfies("1.5", ">=1.0,<2.0")[0])
        self.assertFalse(env_tools.version_satisfies("2.5", ">=1.0,<2.0")[0])

    def test_parse_requirements(self):
        text = "# 注释\nrequests>=2.0\n\nflask[async]==3.0.0  # 带注释\nnumpy ; python_version >= '3.9'\n-r other.txt\n"
        reqs = env_tools.parse_requirements(text)
        self.assertEqual([r[0] for r in reqs], ["requests", "flask", "numpy"])
        self.assertEqual(reqs[0][1], ">=2.0")
        self.assertEqual(reqs[1][1], "==3.0.0")

    def test_check_requirements(self):
        # 用真实已装包拼一个满足的清单，再加一个不存在的包
        pkgs = env_tools.installed_packages()
        real_name, real_ver = pkgs[0]
        with tempfile.TemporaryDirectory() as td:
            req = Path(td) / "requirements.txt"
            req.write_text(f"{real_name}=={real_ver}\ndefinitely-not-a-real-package-77>=1.0\n", encoding="utf-8")
            ok, problems = env_tools.check_requirements(req)
            self.assertEqual(len(ok), 1)
            self.assertEqual(len(problems), 1)
            self.assertIn("未安装", problems[0][1])
            self.assertIn("pip install", problems[0][2])

    def test_check_version_mismatch(self):
        pkgs = env_tools.installed_packages()
        real_name, _ = pkgs[0]
        with tempfile.TemporaryDirectory() as td:
            req = Path(td) / "requirements.txt"
            req.write_text(f"{real_name}>=99999.0\n", encoding="utf-8")
            ok, problems = env_tools.check_requirements(req)
            self.assertEqual(len(ok), 0)
            self.assertIn("版本不符", problems[0][1])


if __name__ == "__main__":
    unittest.main()
