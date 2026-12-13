# markdown_tools.py — Markdown 工具

Markdown 转 HTML、目录生成（TOC）、本地链接检查、字数统计。纯标准库，零依赖。

## 用法

```bash
# 转 HTML（输出同名 .html，可用 -o 指定）
python markdown_tools.py to-html sample_doc.md

# 生成目录（默认到三级标题）
python markdown_tools.py toc sample_doc.md

# 检查本地链接与锚点（有坏链接退出码为 1）
python markdown_tools.py check-links sample_doc.md

# 字数统计
python markdown_tools.py count sample_doc.md
```

## 功能说明

- **to-html**：支持标题（自动生成 GitHub 风格锚点 id）、段落、粗体/斜体/行内代码、链接/图片、无序/有序列表、引用、代码块、管道表格、分隔线；输出完整 HTML 文档，标题取第一个一级标题。代码块内容自动转义，不会被当成格式解析。
- **toc**：按标题层级生成 Markdown 目录，锚点与 GitHub 规则一致（小写、空格转连字符、去标点、重名标题自动加 -1/-2）；代码块里的 `#` 不算标题。`--max-level` 控制最深层级，`-o` 可写入文件。
- **check-links**：只查本地链接（http/https/mailto 等外链跳过）：相对路径文件是否存在、`#锚点` 是否对得上本文件标题、`文件.md#锚点` 是否对得上目标文件标题；代码块里的链接不参与检查。有坏链接退出码 1，可放进发布前检查。
- **count**：总字符/去空白字符、中文字数与英文词数分开统计、行数/段落/标题/链接/图片/代码块计数，并按中文 400 字/分、英文 200 词/分估算阅读时长。

## 参数

| 参数 | 说明 |
|---|---|
| `to-html -o` | 输出 HTML 文件（默认同名 .html） |
| `to-html --title` | 指定 HTML 标题（默认取一级标题） |
| `toc --max-level` | 目录最深层级（默认 3） |
| `toc -o` | 目录写入文件（同时仍打印） |

## 注意事项

- 转 HTML 是常用子集实现：不支持脚注、任务列表勾选框、HTML 内嵌块的复杂嵌套；日常文档、README、博客稿件够用，复杂排版建议专业转换器。
- 锚点规则按 GitHub 近似：中文标题锚点保留中文（如 `#安装`）；若你的平台锚点规则不同，toc 输出可能需要微调。
- 链接检查按链接所在文件目录解析相对路径；目录链接（如 `../docs/`）只要目录存在即算有效。

## 示例

`sample_doc.md` 含标题、表格、引用与自锚点链接：跑 `toc` 看目录，跑 `check-links` 应全部有效，跑 `to-html` 生成网页。

## 77工作室服务

需要文档批量转换、README/知识库自动维护、链接巡检自动化？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
