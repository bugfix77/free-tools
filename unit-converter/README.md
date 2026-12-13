# unit_converter.py — 单位换算工具

> 77工作室免费小工具：长度/重量/面积/体积/数据/温度/货币一键互转，中文单位直接写。

## 它能做什么

- **七大类换算**：长度、重量、面积、体积、数据大小、温度、货币
- **中文单位直写**：`5公里`、`3斤`、`2亩`、`100美元`、`72华氏度` 都能识别，不用查英文代码
- **市制单位齐全**：里、尺、丈、斤、两、亩——看老文件、算地亩不用心算
- **数据进制分清**：GB（1000进制，硬盘厂商口径）与 GiB（1024进制，系统显示口径）分开算，解释「硬盘为什么缩水」
- **批量换算**：一个文件几十行一次转完，错行单独报告不中断整批
- **货币离线换算**：内置静态参考汇率（注明日期），没网也能估算；跨类别乱转（如米转千克）会明确拒绝

## 怎么用

Python 3.8+，纯标准库。

```bash
# 单次换算：数值 源单位 目标单位
python unit_converter.py convert 5 km m
python unit_converter.py convert 100 C F

# 中文单位与连写都行
python unit_converter.py convert "3.5公斤" 斤
python unit_converter.py convert 100 美元 人民币

# 批量：文件每行一条
python unit_converter.py batch sample_convert.txt
python unit_converter.py batch 换算清单.txt -o 结果.txt

# 看全部支持的单位与汇率表
python unit_converter.py units
```

批量文件格式（任一）：`5 km m` / `5km -> m` / `5 km, m`；`#` 开头是注释。目录里 `sample_convert.txt` 可直接试。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `convert 数值 源单位 目标单位` | 单次换算，如 `convert 5 km m` |
| `convert "数量" 目标单位` | 连写形式，如 `convert "3.5公斤" 斤` |
| `batch 文件 [-o 输出]` | 批量换算，错行报告行号；有失败时退出码 1 |
| `units` | 列出全部单位与货币汇率表 |

## 注意事项

- **货币是静态参考汇率**（工具内注明日期），只适合估算；实际交易请以银行/支付平台牌价为准，汇率会变。
- 数据大小：`KB/MB/GB` 按 1000 进制（硬盘厂商口径），`KiB/MiB/GiB` 按 1024 进制（操作系统口径），两者差约 7%，别混。
- 温度换算走摄氏度中转，-40℃ = -40℉ 这类交叉点也算得对。
- 纯本地运行，不联网。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

跨境电商的重量/尺寸/汇率批量换算、报表口径统一这类活，可以找 77工作室 做脚本自动化（300 元起）。

## 测试

```bash
python -m unittest test_unit_converter -v
```
