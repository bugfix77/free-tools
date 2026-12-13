# text_tools.py — 文本工具

> 77工作室免费小工具：字数统计（中英文分开）、繁简转换、大小写转换、文本对比，一条命令搞定。

## 它能做什么

- **字数统计**：总字符、非空白字符、中文字符、英文单词、数字、行数、段落数一次给出（写文章、交作业数词数不用猜）
- **繁简转换**：繁体转简体、简体转繁体，内置常用字映射表（覆盖日常高频字）
- **大小写转换**：全大写 / 全小写 / 首字母大写（Title）/ 句首大写 / 大小写互换
- **文本对比 diff**：两份文本逐行对比，输出统一 diff 格式 + 新增/删除行数 + 相似度（改稿前后对版神器）

## 怎么用

Python 3.8+，纯标准库。

```bash
# 字数统计
python text_tools.py count sample_article.txt
python text_tools.py count -t "直接统计这段文字 hello"

# 繁转简 / 简转繁
python text_tools.py convert sample_traditional.txt --to simplified -o 简体.txt
python text_tools.py convert 简体.txt --to traditional -o 繁體.txt

# 大小写
python text_tools.py case notes.txt --mode upper -o NOTES.txt

# 对比两份文本
python text_tools.py diff 旧版.txt 新版.txt
```

目录里带 `sample_traditional.txt`（繁体示例）和 `sample_article.txt`（统计示例），可直接试。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `count [文件] [-t 文字]` | 字数统计，中英文分开数 |
| `convert 文件 --to simplified/traditional [-o 输出]` | 繁简转换，不给 -o 则打印到屏幕 |
| `case 文件 --mode upper/lower/title/capitalize/swap [-o 输出]` | 大小写转换 |
| `diff 文件A 文件B` | 逐行对比，输出 diff 与相似度 |

## 注意事项

- **繁简转换是降级实现**：内置映射表覆盖日常高频字，生僻字与一对多歧义字（如「乾」读 qián 时不应转「干」）可能不准。日常阅读、资料整理够用；出版、合同等正式文本请用 OpenCC 做专业转换，本工具不假装全覆盖。
- 统计口径：中文字符按汉字计数，英文单词按字母串计数（`don't` 算 1 个词），段落按空行分隔。
- diff 输出标准 unified diff 格式，可直接存文件或贴进代码评审。
- 读取自动识别 utf-8-sig 与 gb18030；纯本地运行，不联网。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools
