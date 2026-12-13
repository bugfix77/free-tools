# seo_tools.py — SEO 小工具

网页标题/描述/关键词提取检查、sitemap 生成、robots.txt 检查。纯标准库，只做常规抓取与公开信息检查，请检查自己的站点或公开页面。

## 用法

```bash
# 检查一个网页（网址或本地 HTML 文件），有严重问题退出码为 1
python seo_tools.py check https://example.com/tools
python seo_tools.py check sample_page.html
python seo_tools.py check sample_page.html --json

# 由网址清单生成 sitemap.xml
python seo_tools.py sitemap sample_urls.txt -o sitemap.xml --changefreq weekly --priority 0.8

# 检查 robots.txt：看规则与 Sitemap 声明，或判断某路径能否抓取
python seo_tools.py robots https://example.com
python seo_tools.py robots sample_robots.txt --path /admin
python seo_tools.py robots sample_robots.txt --agent Googlebot --path /tmp/x
```

## 参数

| 参数 | 说明 |
|---|---|
| `check --timeout` | 抓取超时秒数（默认 10） |
| `check --json` | 以 JSON 输出全部信息与问题清单 |
| `sitemap -o` | 输出文件（默认 sitemap.xml） |
| `sitemap --lastmod` | 最后修改日期 YYYY-MM-DD（默认今天） |
| `sitemap --changefreq` | 更新频率（daily/weekly/monthly 等） |
| `sitemap --priority` | 优先级 0.0-1.0 |
| `robots --path` | 检查该路径对某爬虫是否允许抓取（禁止时退出码 1） |
| `robots --agent` | 爬虫名（默认 `*`，如 Googlebot） |

## 检查项与评分

满分 100，按问题扣分：缺标题/缺描述是严重问题（error）；标题与描述长度（标题 10-60 字、描述 50-160 字）、H1 数量、图片缺 alt、缺 viewport、正文太少为警告（warn）；缺 keywords、缺 canonical 为提示（info）。评分是经验参考，搜索引擎真实排序因素更多，别只盯分数。

robots 检查按标准规则：最长匹配优先、Allow 与 Disallow 同长时 Allow 优先，支持 `*` 通配与 `$` 结尾锚点。

## 注意事项

- 抓取带如实标识的 User-Agent，不绕登录/验证码；检查频率请克制，别对别人的站点高频请求。
- sitemap 生成后放到网站根目录，并在 robots.txt 加一行 `Sitemap: https://你的域名/sitemap.xml`。
- 本工具只查页面公开信息，不保证排名效果；内容质量与外链仍是 SEO 的大头。

## 示例

`sample_page.html` 是一张达标的示例页（跑 `check` 应得 90 分以上）；`sample_urls.txt` 与 `sample_robots.txt` 可直接试跑 sitemap 与 robots 子命令。

## 77工作室服务

需要站点 SEO 体检报告、批量页面元信息治理、站点地图与抓取规则梳理？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
