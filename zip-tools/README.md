# zip_tools.py — 压缩包工具

批量压缩/解压、内容清单，纯标准库。解压自动拦截「../」路径穿越条目，不让压缩包写到目标目录外。

## 用法

```bash
python zip_tools.py compress 文档文件夹 报表.xlsx     # 批量压缩（每个源一个 zip）
python zip_tools.py compress 照片 -o 照片包.zip      # 指定输出名
python zip_tools.py list 资料包.zip                 # 内容清单：文件/大小/压缩率/是否加密
python zip_tools.py extract 资料包.zip -d 解压目录    # 解压
python zip_tools.py extract 加密包.zip --password 密码  # 传统 ZipCrypto 加密包
```

## 参数

| 参数 | 说明 |
|---|---|
| `compress -o` | 输出 zip 路径（单源时有效） |
| `compress --no-recursive` | 文件夹只压第一层 |
| `extract -d` | 解压目录（默认与 zip 同名文件夹） |
| `extract --overwrite` | 覆盖已有文件（默认改名 (1)(2) 保留） |
| `extract --password` | 加密包密码 |

## 注意事项

- 压缩与解压默认绝不覆盖已有文件，同名自动加序号。
- 密码保护：标准库不能创建加密包，只能解传统 ZipCrypto 加密包；AES 加密包请用 7-Zip。需要发加密包时，建议用 7-Zip 加密后，密码另行渠道发送。
- 解压会跳过绝对路径与「../」穿越条目并在结果里列出，防 zip slip 攻击。

## 示例

`samples/` 里有示例文档文件夹和用本工具压出的 `示例文档.zip`，可直接 `list` / `extract` 试玩。

## 77工作室服务

需要批量打包交付、文件归档自动化、报表打包发送？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
