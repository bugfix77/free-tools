# ppt_tools.py — PPT 工具

提取 PPT 文字大纲、批量替换文本、幻灯片清单。优先用 python-pptx，未安装时自动降级标准库 XML 解析（.pptx 本质是 zip 包，直接解析幻灯片 XML，大纲/清单效果一致；替换按文本节点进行，跨格式拆分的词可能替换不完整，会如实统计次数）。

## 用法

```bash
python ppt_tools.py outline 汇报.pptx              # 提取文字大纲（Markdown，含备注）
python ppt_tools.py outline 汇报.pptx -o 大纲.md   # 大纲写入文件
python ppt_tools.py list 汇报.pptx                 # 幻灯片清单（标题/段落/字符/备注）
python ppt_tools.py replace 汇报.pptx 旧公司名=新公司名 -o 新汇报.pptx  # 批量替换（可多个 旧=新）
```

## 参数

| 参数 | 说明 |
|---|---|
| `outline -o` | 输出 md 路径（不填直接打印） |
| `replace 旧=新` | 替换对，可多个；标题与正文都替换 |
| `replace -o` | 输出 pptx 路径（不填生成「原名_替换后.pptx」） |

## 注意事项

- 建议 `pip install python-pptx` 获得最完整的替换效果；降级引擎适合大纲提取与清单核对。
- 替换前建议先备份原文件；替换 0 处命中时工具会给出提示。

## 示例

`sample.pptx` 是 3 页示例演示文稿（第 1 页带备注），可直接试跑上面的命令。

## 77工作室服务

需要批量改几百页 PPT 的公司名/年份、把汇报自动生成大纲文档？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
