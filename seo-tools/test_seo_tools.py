import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seo_tools

HERE = os.path.dirname(os.path.abspath(__file__))


class TestAnalyze(unittest.TestCase):
    def test_good_page(self):
        with open(os.path.join(HERE, "sample_page.html"), encoding="utf-8") as f:
            info, issues, score = seo_tools.analyze(f.read())
        self.assertIn("77工作室", info["title"])
        self.assertGreaterEqual(score, 90)
        self.assertEqual([i for i in issues if i[0] == "error"], [])
        self.assertEqual(info["img_no_alt"], 0)
        self.assertEqual(len(info["h1"]), 1)

    def test_bad_page(self):
        html = "<html><body><p>hi</p><img src='a.jpg'><img src='b.jpg' alt='x'></body></html>"
        info, issues, score = seo_tools.analyze(html)
        levels = [lv for lv, _ in issues]
        self.assertEqual(levels.count("error"), 2)  # 缺标题 + 缺描述
        self.assertLess(score, 60)
        self.assertEqual(info["img_no_alt"], 1)

    def test_long_title_warns(self):
        html = f"<html><head><title>{'题' * 80}</title></head><body><h1>x</h1></body></html>"
        _, issues, _ = seo_tools.analyze(html)
        self.assertTrue(any("偏长" in m for _, m in issues))


class TestSitemap(unittest.TestCase):
    def test_build(self):
        xml = seo_tools.build_sitemap(["https://example.com/"], lastmod="2026-12-13",
                                      changefreq="weekly", priority=0.8)
        self.assertIn("<loc>https://example.com/</loc>", xml)
        self.assertIn("<lastmod>2026-12-13</lastmod>", xml)
        self.assertIn("<priority>0.8</priority>", xml)

    def test_read_urls_skips_bad(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "urls.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write("# 注释\nhttps://example.com/\n不是网址\n\nhttps://example.com/a\n")
            urls, bad = seo_tools.read_urls(p)
            self.assertEqual(len(urls), 2)
            self.assertEqual(len(bad), 1)


class TestRobots(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(HERE, "sample_robots.txt"), encoding="utf-8") as f:
            self.rules, self.sitemaps = seo_tools.parse_robots(f.read())

    def test_sitemap_declared(self):
        self.assertEqual(self.sitemaps, ["https://example.com/sitemap.xml"])

    def test_disallow_and_allow(self):
        self.assertFalse(seo_tools.is_allowed(self.rules, "*", "/admin"))
        self.assertFalse(seo_tools.is_allowed(self.rules, "*", "/private/secret"))
        self.assertTrue(seo_tools.is_allowed(self.rules, "*", "/private/public.html"))
        self.assertTrue(seo_tools.is_allowed(self.rules, "*", "/tools"))

    def test_agent_specific(self):
        self.assertFalse(seo_tools.is_allowed(self.rules, "Googlebot", "/tmp/x"))
        self.assertTrue(seo_tools.is_allowed(self.rules, "Bingbot", "/tmp/x"))


class TestCLI(unittest.TestCase):
    def test_check_file_exit_ok(self):
        rc = seo_tools.main(["check", os.path.join(HERE, "sample_page.html")])
        self.assertEqual(rc, 0)

    def test_robots_path_blocked_exit_1(self):
        rc = seo_tools.main(["robots", os.path.join(HERE, "sample_robots.txt"),
                             "--path", "/admin"])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
