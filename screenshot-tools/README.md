# screenshot_tools.py — 截图整理工具

> 77工作室免费小工具：一堆截图，批量去边框、拼成长图、加水印，原图永远不动。

## 它能做什么

- **批量裁剪**：`--trim` 自动裁掉四周纯色边框（录屏黑边、截图留白）；`--box` 按指定区域批量裁剪（如统一去掉顶部状态栏）
- **拼长图**：多张截图纵向拼成一张长图，宽度自动对齐（等比缩放或居中填充二选一），可设间隔
- **加水印**：批量加文字水印，位置可选四角/居中/斜向平铺，透明度与字号可调
- **原图安全**：所有结果输出到新文件夹，原图只读不改

## 怎么用

需要 Python 3.8+ 与 Pillow：`pip install Pillow`。把截图放进一个文件夹即可。

```bash
# 自动去边框（输出到 截图文件夹/cropped/）
python screenshot_tools.py crop 截图文件夹 --trim

# 按区域裁剪：left,top,right,bottom（像素）
python screenshot_tools.py crop 截图文件夹 --box 0,80,1080,2000

# 拼长图：整个文件夹按文件名排序拼接
python screenshot_tools.py stitch 截图文件夹 -o 长图.png

# 拼长图：指定文件与顺序，间隔 10 像素，窄图居中填充
python screenshot_tools.py stitch a.png b.png c.png -o 长图.png --gap 10 --mode pad

# 加水印：右下角（默认）
python screenshot_tools.py watermark 截图文件夹 --text "77工作室"

# 加水印：斜向平铺，淡一点
python screenshot_tools.py watermark 截图文件夹 --text "仅供参考" --position tile --opacity 70
```

目录里 `samples/` 有 3 张示例截图（第 2 张带黑边框），可以直接试：

```bash
python screenshot_tools.py crop samples --trim
python screenshot_tools.py stitch samples -o 长图.png
```

## 参数一览

| 参数 | 说明 |
|---|---|
| `crop 文件夹 --trim` | 自动裁掉纯色边框（以左上角颜色为背景） |
| `crop --box L,T,R,B` | 按像素区域裁剪，超出范围自动夹紧 |
| `crop -o 目录` | 裁剪输出目录（默认 `cropped/`） |
| `stitch 输入... -o 长图.png` | 纵向拼接，输入可为文件或文件夹 |
| `stitch --gap N` | 图片间隔像素，默认 0 |
| `stitch --mode scale/pad` | 宽度对齐：等比缩放（默认）或居中填充 |
| `watermark --text 文字` | 水印文字（必填） |
| `watermark --position` | bottom-right（默认）/ bottom-left / top-right / top-left / center / tile |
| `watermark --opacity 0-255` | 不透明度，默认 128 |
| `watermark --size N` | 字号像素，默认按图宽自动 |
| `watermark -o 目录` | 水印输出目录（默认 `watermarked/`） |

支持 png、jpg、jpeg、webp、bmp。

## 注意事项

- `--trim` 以左上角像素为背景色判断边框：如果截图左上角本身就是内容（比如满屏照片），可能裁过头。先拿一张试，确认效果再批量跑。
- 拼长图 `scale` 模式会把窄图放大到最宽图的宽度，放大过多会变糊；图片宽度差很多时建议用 `pad` 模式。
- 水印文字含中文时，工具会自动找系统里的中文字体（微软雅黑/苹方/Noto 等）；找不到中文字体的环境会用默认字体，中文可能显示为方框——装个中文字体或用英文水印即可。
- 输出 JPG 时质量固定 92；需要无损请输出 PNG。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

每天批量处理商品图、截图存档、证据材料拼接这类重复活，可以找 77工作室 做脚本自动化，300 元起，交付含测试可复核。

## 测试

```bash
python -m unittest test_screenshot_tools -v
```
