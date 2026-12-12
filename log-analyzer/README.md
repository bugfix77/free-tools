# log_analyzer.py — 日志分析

77工作室免费小工具：读一份日志文件，自动统计级别分布、Top错误排行、按小时流量，输出一份Markdown分析报告。排查线上问题时先跑它，几分钟看清错误集中在哪。

## 功能

- **级别分布**：DEBUG/INFO/WARNING/ERROR/CRITICAL 数量与占比（WARN、FATAL 等别名自动归一）
- **Top错误排行**：错误信息自动归一化（IP、数字、ID、UUID 等可变部分替换为占位符）后再聚合，同类错误只占一行，并附原文示例
- **按小时流量**：每小时日志量、错误量、错误率，定位故障时段
- 输出Markdown报告，可直接贴到工单或周报里

## 用法

```bash
# 分析并打印报告
python log_analyzer.py app.log

# Top错误显示前20条，报告写入文件
python log_analyzer.py app.log --top 20 -o 报告.md
```

目录里带 `sample_app.log` 示例日志，可直接试：

```bash
python log_analyzer.py sample_app.log
```

## 支持的日志格式

- 时间：`2026-12-13 05:01:12`、`2026/12/13 05:01`、ISO格式 `2026-12-13T05:01:12`、纯时间 `05:01:12`
- 级别：不区分大小写，`WARN` 计入 WARNING，`FATAL`/`ERR` 分别计入 CRITICAL/ERROR
- 识别不到级别的行计入「未识别」，不丢弃、不中断

## 环境要求

- Python 3.8+，纯标准库，零依赖

## 验证

```bash
python -m unittest test_log_analyzer -v
```

9个测试覆盖行解析、级别别名、归一化聚合、小时统计与报告渲染。

## 常见问题

- **Top错误里同一错误出现多次？** 归一化已处理IP/数字/ID；若错误信息含随机字符串（如订单号字母段），可把日志发给77工作室定制归一化规则。
- **小时统计为空？** 日志里没有可识别的时间格式；把一行日志样例发77，免费帮你看格式适配。

---

## 需要更进一步？

日志巡检自动化（每日自动分析+异常告警+周报汇总）可并入77工作室月度维护包：

| 服务 | 价格带 |
|---|---|
| Python/JS Bug修复 | 100 元起 |
| Excel/CSV 数据清洗与报表 | 200 元起 |
| 脚本自动化 | 300 元起 |
| 月度维护包 | 499 元/月 |
| 电商周报包 | 399 元/月 |

- 免费工具合集：https://github.com/bugfix77/free-tools
- GitHub 作品集：https://github.com/bugfix77/bugfix-portfolio

交付含测试与根因说明，先给技术判断再报价，支持小单试单。
