# word_tools.py — Word 文档工具

docx 转纯文本、批量替换文本、把文档里的表格提取成 CSV。优先用 python-docx，未安装时自动降级标准库引擎（直接解析 XML，替换跨格式节点时可能不完整，会如实提示）。

## 用法

```bash
python word_tools.py to-txt 报告.docx -o 报告.txt      # 转纯文本
python word_tools.py replace 合同.docx 旧公司名=新公司名 -o 新合同.docx  # 批量替换（可多个 旧=新）
python word_tools.py tables 报表.docx                  # 表格提取为 CSV
python word_tools.py info 报告.docx                    # 段落/表格/字数
```

## 参数

| 参数 | 说明 |
|---|---|
| `to-txt -o` | 输出 txt 路径（不填直接打印） |
| `replace 旧=新` | 替换对，可多个；段落与表格内都替换 |
| `tables --out-prefix` | CSV 文件名前缀（默认同文档名） |

## 注意事项

- 建议 `pip install python-docx` 获得完整替换效果；降级引擎适合转文本与提取表格。
- 替换前建议先备份原文档。

## 77工作室服务

需要批量处理几百份 Word 合同、报表模板自动生成？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
