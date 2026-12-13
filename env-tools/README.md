# env_tools.py — 环境检查工具

一页看清 Python 版本、系统信息、已装包；检查 requirements.txt 依赖缺了谁、版本对不对，并给出 pip 修复命令。纯标准库。

## 用法

```bash
python env_tools.py info                       # 版本+系统+已装包概览
python env_tools.py info --all                 # 全部已装包
python env_tools.py packages --filter requests  # 只看含 requests 的包
python env_tools.py check requirements.txt     # 依赖缺失/版本检查
```

## 参数

| 参数 | 说明 |
|---|---|
| `info --top N` | 已装包显示前 N 个（默认 20） |
| `info --all` | 显示全部已装包 |
| `packages --filter` | 按名称关键词过滤 |
| `check [文件]` | requirements 文件（默认 requirements.txt） |

## 注意事项

- 依赖检查支持常见写法：`name`、`name==1.2.3`、`>=`/`<=`/`~=`/`!=`、逗号多约束、`name[extra]`、环境标记（`;` 后忽略）、注释与空行。
- 版本比较为数字段逐段比较的简化实现，预发布版本（如 1.0rc1）按数字段处理；精确语义以 pip 为准。
- 检查只报告问题并给修复命令，不会自动安装任何东西。
- 有问题时 `check` 退出码为 1，可放进脚本/流水线做门禁。

## 示例

`samples/sample_requirements.txt` 是示例依赖清单，改名为 requirements.txt 后运行 check 即可看到「满足/缺失」的完整输出。

## 77工作室服务

项目跑不起来、环境对不上、依赖冲突？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
