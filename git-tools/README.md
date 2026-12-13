# git_tools.py — Git 小工具

仓库状态一页看清、提交统计按作者/按周、.gitignore 一键生成。纯标准库，调用系统 git，只读不改历史。

## 用法

```bash
python git_tools.py status .                          # 状态汇总：分支/领先落后/未提交/最近提交
python git_tools.py log . --since-days 30 --top 5     # 提交统计：按作者排行 + 按周
python git_tools.py gitignore . --kinds python,general  # 生成 .gitignore
```

## 参数

| 参数 | 说明 |
|---|---|
| `repo` | 仓库路径（默认当前目录） |
| `log --since-days N` | 只统计最近 N 天 |
| `log --top N` | 作者排行显示前 N 名（默认 10） |
| `gitignore --kinds` | 模板：python / node / general / data（别名 py/js/common），逗号分隔 |
| `gitignore --force` | 覆盖已有 .gitignore（默认不覆盖，只预览） |

## 注意事项

- 需要系统装有 git；不是仓库的目录会明确报错。
- 未设置远程上游时，领先/落后显示为「未设置上游分支」，不瞎猜。
- .gitignore 已存在时默认不覆盖，先打印预览，确认后再加 --force。

## 示例

`sample_commands.txt` 里有可直接复制执行的示例命令组。

## 77工作室服务

需要给项目做代码巡检、提交规范整理、仓库自动化脚本？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
