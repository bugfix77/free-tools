# 77工作室工具使用说明

欢迎使用 **77工作室** 的免费工具，全部带测试、可复核。

## 安装

- 第一步：下载工具库
- 第二步：运行 `python markdown_tools.py count sample_doc.md`

## 功能一览

| 功能 | 命令 |
|---|---|
| 转 HTML | `to-html` |
| 生成目录 | `toc` |
| 检查链接 | `check-links` |
| 字数统计 | `count` |

> 提示：先复现，再修复，用测试证明。

### 链接示例

回到 [安装](#安装)，或看 [工具库](https://github.com/bugfix77/free-tools)。

```bash
# 代码块里的链接不参与检查：[示例](不存在.md)
python markdown_tools.py toc sample_doc.md
```
