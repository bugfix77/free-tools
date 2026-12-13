# backup_tools.py — 文件夹备份工具

> 77工作室免费小工具：文件夹打包备份、增量备份、清单查看、恢复校验，纯标准库。

## 它能做什么

- **全量打包备份**：整个文件夹打包成带时间戳的 zip，附一份 JSON 清单（每个文件的大小与 SHA-256 哈希）
- **增量备份**：和上次备份对比，只打包变化/新增的文件，没变的跳过；已删除的文件会单独报告，不会悄悄消失
- **备份清单**：列出某目录下所有备份的时间、类型（全量/增量）、文件数与大小
- **恢复**：把备份解到指定目录；已存在且内容不同的文件默认不覆盖并报告冲突，加 `--overwrite` 才覆盖；内容相同的自动跳过
- **完整性校验**：逐文件核对哈希，备份损坏或被改动能查出来

## 怎么用

Python 3.8+，纯标准库。

```bash
# 全量备份 samples 文件夹到 backups 目录
python backup_tools.py backup samples -o backups

# 改了几个文件后，增量备份（只打包变化的）
python backup_tools.py incremental samples -o backups

# 看备份清单
python backup_tools.py list backups

# 校验某个备份是否完整
python backup_tools.py verify backups/samples_20261213_100000.zip

# 恢复到新目录
python backup_tools.py restore backups/samples_20261213_100000.zip -d 恢复目录
```

目录里带 `samples/` 示例文件夹（含子文件夹），可直接试上面的命令。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `backup 文件夹 -o 备份目录` | 全量打包，生成 zip + 清单 |
| `incremental 文件夹 -o 备份目录` | 增量打包，只备变化文件 |
| `list 备份目录` | 列出全部备份 |
| `verify 备份.zip` | 哈希校验完整性 |
| `restore 备份.zip -d 目录 [--overwrite]` | 恢复，冲突默认不覆盖 |

## 注意事项

- 增量备份的 zip 只含变化文件；要完整恢复到某个时间点，需先恢复最近一次全量、再依次恢复之后的增量。清单里记录了每次备份的完整文件状态（`state`），可据此核对。
- 增量对比用 SHA-256 哈希判断变化（改了又改回来、只改时间戳都不会误判）。
- 恢复前会自动校验，校验未通过会先警告再恢复，你来决定是否继续。
- 备份 zip 里不包含工具自己的清单文件；清单同时存在于 zip 内与 zip 旁的 `.manifest.json`，丢了旁边的也能从 zip 里读。
- 纯本地运行，不联网；建议备份目录放在另一块盘或移动硬盘，防单盘损坏。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools
