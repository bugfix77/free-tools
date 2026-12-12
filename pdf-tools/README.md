# pdf_tools.py — PDF合并、拆分与文本提取

77工作室免费小工具：把多个PDF合成一个、把大PDF按页拆开、把PDF里的文字提取出来，全程本地运行，文件不上传任何服务器。

## 功能

- **merge**：多个PDF按顺序合并成一个
- **split**：按页拆成单页PDF，可只拆指定页（如 `1-3,5`）
- **extract-text**：提取PDF文字到txt（或打印到屏幕）
- **info**：查看PDF页数与所用引擎

## 用法

```bash
# 合并
python pdf_tools.py merge 合同1.pdf 合同2.pdf -o 合并后.pdf

# 拆分（全部页）
python pdf_tools.py split 大文件.pdf -d 拆分结果

# 只拆第1-3页和第5页
python pdf_tools.py split 大文件.pdf -d 拆分结果 --pages 1-3,5

# 提取文本
python pdf_tools.py extract-text 报告.pdf -o 报告.txt

# 查看信息
python pdf_tools.py info 报告.pdf
```

目录里带 `sample_a.pdf`、`sample_b.pdf` 两个示例文件，可直接试：

```bash
python pdf_tools.py merge sample_a.pdf sample_b.pdf -o merged.pdf
python pdf_tools.py extract-text merged.pdf
```

## 环境要求

- Python 3.8+
- 推荐安装 pypdf：`pip install pypdf`（支持加密PDF、对象流压缩等全部格式）
- 未安装 pypdf 时自动降级到内置标准库引擎：支持经典xref结构的PDF（绝大多数日常文件），合并/拆分/提取均可工作；加密或对象流压缩的PDF会明确报错提示安装pypdf，不会静默失败

## 验证

```bash
python -m unittest test_pdf_tools -v
```

10个测试覆盖合并、拆分、页码解析、文本提取与降级引擎往返。

## 常见问题

- **提取的文字是乱码？** 部分PDF的字体编码特殊，pypdf也无法完美还原；可尝试先用 pypdf 引擎（安装后自动启用）。
- **扫描版PDF提取不到文字？** 扫描件是图片，需要OCR，不在本工具范围；77工作室可定制OCR流水线。

---

## 需要更进一步？

PDF批量处理（几百份合同自动合并归档、按规则拆分命名、发票信息批量提取成表）是77工作室的常规服务：

| 服务 | 价格带 |
|---|---|
| Python/JS Bug修复 | 100 元起 |
| Excel/CSV 数据清洗与报表 | 200 元起 |
| 脚本自动化 | 300 元起 |
| 月度维护包 | 499 元/月 |
| 电商周报包 | 399 元/月 |

- 免费工具合集：https://github.com/bugfix77/free-tools
- GitHub 作品集：https://github.com/bugfix77/bugfix-portfolio

交付含测试与根因说明，先给技术判断再报价，支持小单试单。
