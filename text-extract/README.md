# text_extract.py — 文本提取工具

一堆 PDF、Word、Excel 要汇总成文本，或者想在一批文档里找某个关键词在哪：批量提取汇总 + 关键词定位到行，单文件失败如实记录不拖垮整批。

## 用法

```bash
python text_extract.py extract 文档文件夹 -o 汇总.txt        # 批量提取汇总
python text_extract.py extract a.pdf b.docx c.xlsx           # 指定文件提取
python text_extract.py search 退款率 文档文件夹               # 搜关键词，定位文件与行
python text_extract.py search revenue docs -i                # 忽略大小写
```

## 参数

| 参数 | 说明 |
|---|---|
| `extract -o` | 汇总输出文件（默认 extracted.txt），每份文档带文件名/字数/引擎头 |
| `--recursive` | 递归处理子文件夹 |
| `search -i` | 忽略大小写 |

## 注意事项

- 支持 .pdf .docx .xlsx .csv .txt .md；Excel 按行输出、单元格以制表符分隔。
- PDF 优先 pypdf（`pip install pypdf`），未安装用标准库降级引擎；加密/对象流/扫描版 PDF 降级引擎提取不到时会明确报错并提示装 pypdf 或 OCR，不静默失败。
- docx/xlsx 优先 python-docx/openpyxl，未安装自动降级标准库 XML 解析；复杂版式以原文件为准。
- 搜索命中显示文件、行号与上下各一行上下文；无命中退出码 1，可做脚本判断。

## 示例

`samples/` 里有 PDF、Word、Excel 三份示例：

```bash
python text_extract.py extract samples -o 汇总.txt
python text_extract.py search 退款率 samples
```

## 77工作室服务

文档批量处理、数据提取汇总、自动化脚本？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
