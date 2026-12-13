# regex_tools.py — 正则工具

> 77工作室免费小工具：测正则、验格式、批量提取——手机号/邮箱/身份证校验开箱即用。

## 它能做什么

- **测试正则**：输入正则和文本，列出全部匹配（位置+内容+分组），并把匹配处用【】高亮，肉眼就能核对
- **格式校验**：手机号、邮箱、身份证、网址、IPv4、QQ、邮编等一键校验；身份证做**校验位验算**（算错一位就报出来，并告诉你正确校验位）
- **批量提取**：从留言、日志、文档里一键提取全部邮箱/网址/手机号/IP/日期/数字，自动去重
- **常用正则库**：内置 10 条常用正则，`patterns` 子命令直接列出来抄，也能用 `--name` 直接套用测试
- **友好报错**：正则写错了告诉你错在哪、什么位置，不甩一脸英文堆栈

## 怎么用

Python 3.8+，纯标准库。

```bash
# 测试自己的正则（位置+分组+高亮）
python regex_tools.py test "(\d{4})-(\d{2})-(\d{2})" "日期 2026-12-13"

# 用内置正则测文件（--name email / mobile / url ...）
python regex_tools.py test --name email -f sample_text.txt

# 校验单个值（通过退出码 0，不通过退出码 1，可接脚本流水线）
python regex_tools.py check mobile 13800138000
python regex_tools.py check id_card 11010519491231002X
python regex_tools.py check email a@b.com

# 批量提取（emails/urls/mobiles/ips/dates/numbers），-o 写文件
python regex_tools.py extract emails -f sample_text.txt
python regex_tools.py extract mobiles -f 客户留言.txt -o 手机号清单.txt

# 看内置正则库
python regex_tools.py patterns
```

目录里 `sample_text.txt`（虚构客户留言汇总）可直接试提取效果。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `test [正则] [文本] [--name 内置名] [-f 文件] [--flags i/m/s/x]` | 列出全部匹配并高亮 |
| `check 类型 值` | 校验单个值；类型：mobile/email/id_card/url/ipv4/date/amount/qq/postcode/chinese |
| `extract 类型 [文本] [-f 文件] [-o 输出]` | 批量提取：emails/urls/mobiles/ips/dates/numbers |
| `patterns` | 列出内置正则库 |

## 注意事项

- 身份证校验只验**格式与校验位**（数学验算），不联网核验真伪与归属；15 位旧版身份证无校验位，只验格式。
- 手机号正则带数字边界：长数字串（如身份证号）里形似手机号的子串不会被误抓。
- 网址提取会自动去掉句末标点（。．，等）；数字提取认千分位与负数。
- 纯本地运行，不上传任何文本。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

客户留言、订单备注里批量抠手机号/邮箱/订单号这类活，可以找 77工作室 做脚本自动化（300 元起），交付带测试可复核。

## 测试

```bash
python -m unittest test_regex_tools -v
```
