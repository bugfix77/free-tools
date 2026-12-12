# image_compress.py — 图片批量压缩

77工作室免费小工具：一整个文件夹的图片批量压缩，设好质量和最大宽度，自动输出压缩率报告。原图永远保留，不怕压坏。

## 功能

- 批量压缩 JPG / PNG / WebP / BMP
- 可设压缩质量（1-100）与最大宽度（超宽自动等比缩小）
- 输出压缩率报告：每张原大小、新大小、节省比例、尺寸变化
- 原图保留：默认输出到新目录原图不动；`--in-place` 原地压缩时先备份到 `_originals`
- 压缩后反而变大的图片自动保留原图，不做负优化

## 用法

```bash
# 基础：压缩 photos 目录，输出到 photos/compressed
python image_compress.py photos

# 指定质量与最大宽度
python image_compress.py photos -q 75 --max-width 1600

# 输出到指定目录并生成报告文件
python image_compress.py photos -o 压缩后 --report 报告.md

# 包含子目录
python image_compress.py photos --recursive

# 原地压缩（原图备份到 photos/_originals）
python image_compress.py photos --in-place -q 70
```

目录里 `samples/` 有两张示例图，可直接试：

```bash
python image_compress.py samples -q 75 --max-width 800
```

## 参数说明

| 参数 | 默认 | 说明 |
|---|---|---|
| `-q / --quality` | 80 | 压缩质量1-100，越小体积越小；JPG/WebP按质量压缩，PNG按量化压缩 |
| `--max-width` | 不限 | 最大宽度px，超宽等比缩小 |
| `-o / --output-dir` | `<目录>/compressed` | 输出目录 |
| `--recursive` | 关 | 包含子目录（保持目录结构） |
| `--in-place` | 关 | 原地覆盖，原图备份到 `_originals` |
| `--report` | 无 | 把Markdown报告写入文件 |

## 环境要求

- Python 3.8+
- Pillow：`pip install Pillow`

## 验证

```bash
python -m unittest test_image_compress -v
```

7个测试覆盖批量压缩、缩放、报告汇总、原地备份与异常处理。

## 常见问题

- **压缩后图片变糊？** 把质量调到85以上，或去掉 `--max-width` 只压质量。
- **PNG压不动？** PNG是无损格式，本工具用256色量化压缩；照片类图片建议转JPG（把后缀改成 .jpg 输出即自动转换）。

---

## 需要更进一步？

电商产品图批量处理（压缩+统一尺寸+加水印+按SKU命名）是77工作室的常规服务：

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
