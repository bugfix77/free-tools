# study_tools.py — 学习小工具

闪卡生成（问答 CSV 转复习卡）、复习计划（艾宾浩斯间隔）、学习时长统计。纯标准库。

## 用法

```bash
# 问答 CSV 生成复习卡（答案折叠，先自测再展开）
python study_tools.py cards 问答.csv -o 复习卡.md
python study_tools.py cards 问答.csv --shuffle

# 艾宾浩斯复习计划（间隔 1/2/4/7/15/30 天）
python study_tools.py plan --topics 数学,英语 --start 2026-12-13

# 学习时长统计（CSV 列：date,minutes,subject）
python study_tools.py stats 学习记录.csv
```

## 说明

- **闪卡**：问答 CSV 列名支持 问题/答案、front/back、question/answer、正面/背面；问题或答案为空的行跳过并计数。输出 Markdown，答案用 `<details>` 折叠，可直接在支持 Markdown 的笔记软件里自测。`--shuffle` 按 `--seed` 打乱（同种子顺序稳定）。
- **复习计划**：每个主题按间隔生成复习日期，同日多主题合并成一行；`--intervals` 可自定义间隔（如 `1,3,7,14`）。间隔为简化版遗忘曲线节奏，答错的主题建议缩短间隔重排。
- **时长统计**：总时长/学习天数/日均、按科目、按 ISO 周、当前连续学习天数；日期或分钟解析失败的行跳过并计数。列名也支持中文 日期/分钟/科目。

## 参数

| 参数 | 说明 |
|---|---|
| `cards --shuffle/--seed` | 打乱卡序 / 随机种子（默认 42） |
| `plan --start` | 起始日期（默认今天） |
| `plan --intervals` | 间隔天数，逗号分隔 |
| `-o` | 输出写入文件（同时打印） |

## 注意事项

- 复习计划是节奏模板，不保证记忆效果：复习时先自测再看答案，效果才成立。
- 时长统计的连续天数从最近一次学习日往前数，断档即清零。

## 示例

`sample_qa.csv`（4 道问答）与 `sample_study_log.csv`（5 天学习记录），可直接跑 `cards` 与 `stats` 验证。

## 77工作室服务

需要学习数据报表、复习提醒自动化？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
