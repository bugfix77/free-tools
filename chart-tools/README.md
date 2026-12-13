# chart_tools.py — 图表工具

CSV 生成折线图/柱状图/饼图，导出 PNG 或 SVG。优先用 matplotlib；没装 matplotlib 时自动降级为手绘 SVG 引擎（纯标准库，仅输出 SVG）。

## 用法

```bash
# 折线图（可多系列）
python chart_tools.py line sample_sales.csv --x 月份 --y 销售额 退款额 --title 月度销售 -o sales.png

# 柱状图
python chart_tools.py bar sample_sales.csv --x 月份 --y 销售额 -o sales_bar.png

# 饼图（同品类自动求和，带百分比）
python chart_tools.py pie sample_category.csv --label 品类 --value 销量 --title 销量占比 -o share.png

# 没装 matplotlib 时出 SVG
python chart_tools.py line sample_sales.csv --x 月份 --y 销售额 --engine svg -o sales.svg
```

## 参数

| 参数 | 说明 |
|---|---|
| `--x` | 横轴标签列名（折线/柱状） |
| `--y` | 数值列名，可多个（多系列） |
| `--label` / `--value` | 饼图的分类列 / 数值列 |
| `--title` | 图表标题 |
| `--xlabel` / `--ylabel` | 轴标题（默认用列名） |
| `-o` | 输出文件，`.png` 或 `.svg` |
| `--format` | png / svg（默认按扩展名） |
| `--engine` | auto（默认）/ matplotlib / svg |
| `--width` / `--height` | SVG 画布像素（默认 900×520） |

## 注意事项

- 数值容错解析：`¥12,000`、`12.5%`、`(300)`（负数）、`1.2万` 都认；空值在折线图中断开、柱状图按 0 处理。
- 饼图数值不能为负；同标签多行自动求和（如示例里两行「食品」合并）。
- PNG 需要 matplotlib：`pip install matplotlib`；没装时 `--engine svg` 可零依赖出 SVG（浏览器/文档都能打开）。中文字体自动尝试 Noto Sans CJK 等常见字体。
- 列名写错会直接报错并列出可用列，不会出空图糊弄。

## 示例

`sample_sales.csv`（6 个月销售额/退款额）跑折线与柱状；`sample_category.csv`（含重复品类）跑饼图验证自动求和。

## 77工作室服务

需要周报/月报自动出图、经营数据看板、报表模板定制？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
