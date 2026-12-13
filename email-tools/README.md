# email_tools.py — 邮件小工具

批量个性化邮件草稿生成（CSV驱动）、邮箱格式批量校验、邮件签名生成。纯标准库，本地运行。

**只生成草稿，不发送邮件。** 生成后请人工检查再用自己的邮箱发送；不要用它群发未经许可的营销邮件。

## 用法

```bash
# 1) 批量生成草稿：模板 + 收件人CSV → 每人一份草稿文件
python email_tools.py drafts --template sample_template.txt --csv sample_contacts.csv -o drafts
python email_tools.py drafts --template 模板.txt --csv 名单.csv --format eml -o drafts

# 2) 批量校验邮箱格式（名单导入前先筛一遍）
python email_tools.py check zhangsan@example.com bad@gamil.com
python email_tools.py check -f sample_contacts.csv

# 3) 生成邮件签名（纯文本 / HTML）
python email_tools.py signature --name 张三 --title 运营 --company 77工作室 --phone 13800000000 --email zhangsan@example.com
python email_tools.py signature --name 张三 --company 77工作室 --format html -o signature.html
```

模板写法：首行可写 `Subject: 主题`（或 `主题：`），正文用 `{字段}` 占位，字段名对应 CSV 列名。例如 `Subject: {name}你好，订单{order_id}已发货`。

## 参数

| 参数 | 说明 |
|---|---|
| `drafts --template` | 模板文件路径 |
| `drafts --csv` | 收件人 CSV（需含邮箱列与模板用到的字段列） |
| `drafts --email-col` | 邮箱列名，默认 `email` |
| `drafts --subject` | 覆盖模板主题（可用 `{字段}`） |
| `drafts --format` | txt（人读版）/ eml（标准邮件文件） |
| `drafts -o` | 草稿输出目录，默认 `drafts` |
| `check -f` | 邮箱列表文件：txt 按行读，csv 自动找 email/邮箱 列 |
| `check --column` | CSV 邮箱列名 |
| `signature --format` | text / html |
| `signature -o` | 签名写入文件（默认打印） |

## 注意事项

- 邮箱不合法（如域名拼错 `gamil.com`）或缺模板字段的行会跳过并在汇总里逐条报原因，不会静默生成坏草稿；有跳过时退出码为 1。
- `check` 只校验**格式**（含常见拼写错误提示），不联网、不验证邮箱是否真实存在。
- 草稿文件名带序号与邮箱名，方便逐份核对；发送前请确认收件人已同意接收此类邮件。

## 示例

`sample_template.txt` + `sample_contacts.csv` 可直接试跑：4 行里有 1 个拼错域名、1 行缺快递单号，工具会生成 2 份草稿并报出 2 行问题——这正是它该拦下的。

## 77工作室服务

需要订单通知、客户跟进、报表邮件的自动化流程（生成+人工确认+发送记录）？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
