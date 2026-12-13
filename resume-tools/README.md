# resume_tools.py — 简历小工具

简历文本检查（关键词覆盖/量化成果提示）、简历转 Markdown、投递记录管理。纯标准库，简历文本本地处理。

**边界说明：本工具只做检查与格式整理，不代写、不编造经历。** 缺失的关键词与量化数据只提示，请按自己的真实经历补写。

## 用法

```bash
# 检查简历：对照岗位 JD 自动提取关键词
python resume_tools.py check 简历.txt --jd 岗位描述.txt
# 或手动给关键词
python resume_tools.py check 简历.txt --keywords Python,Excel,SQL --strict

# 简历转 Markdown（首行作标题、板块词作二级标题）
python resume_tools.py to-md 简历.txt -o 简历.md

# 投递记录
python resume_tools.py track add --company 甲公司 --role 数据分析 --status 已投递
python resume_tools.py track list
python resume_tools.py track stats
```

## 说明

- **关键词覆盖**：`--jd` 从岗位描述提取关键词（内置技能词典命中优先 + 英文术语词频），`--keywords` 可手动指定；报告给出覆盖率与缺失词。`--strict` 时覆盖率 <60% 退出码 1，可做投递前门禁。
- **量化成果提示**：统计带数字的成果行，并列出较长且无数字的描述示例供参考补量化（如「处理 2000+ 行数据」）。工具只提示，不替你写数字。
- **板块与联系方式**：检测教育背景/工作经历/项目经历/技能/自我评价板块与邮箱、手机号是否齐全。
- **投递记录**：状态为 已投递/笔试/面试/offer/拒绝/无回复；`stats` 输出回复率（笔试+面试+offer+拒绝 ÷ 总数）。记录存本地 JSON（`--file` 可指定）。

## 参数

| 参数 | 说明 |
|---|---|
| `check --jd` | 岗位描述文件，自动提取关键词 |
| `check --keywords` | 关键词，逗号分隔 |
| `check --strict` | 覆盖率 <60% 时退出码 1 |
| `track add --date/--channel` | 投递日期（默认今天）/ 投递渠道 |
| `-o` | 报告写入文件（同时打印） |

## 注意事项

- 关键词匹配是字面匹配：简历里写「数据处理」而 JD 写「数据分析」会被判缺失，请人工判断是否同义，不要为凑词硬改经历。
- 板块检测靠关键词提示，板块标题写法特殊时可能误报，以报告为参考、人工复核为准。

## 示例

`sample_resume.txt`（示例简历，含量化成果）与 `sample_jd.txt`（示例岗位描述），可直接跑 `check` 验证：示例覆盖率 80%，缺失「数据分析、团队协作」。

## 77工作室服务

需要简历数据化整理、投递数据报表、求职流程自动化？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
