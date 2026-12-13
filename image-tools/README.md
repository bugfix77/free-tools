# image_tools.py — 图片进阶工具

批量改尺寸、JPG/PNG/WebP 互转、看图片信息（尺寸/大小/EXIF）。原图永远不动，输出到新目录，同名自动加序号绝不覆盖。

## 用法

```bash
python image_tools.py resize photos --width 1200          # 整文件夹等比缩到宽1200
python image_tools.py resize a.jpg --scale 0.5            # 缩小一半
python image_tools.py resize a.jpg --width 800 --height 800   # 等比装进800x800框
python image_tools.py convert photos --to webp -q 85      # 批量转 WebP
python image_tools.py info a.jpg b.png                    # 看尺寸/大小/EXIF
```

## 参数

| 参数 | 说明 |
|---|---|
| `resize --width/--height` | 目标宽/高（像素），只给一边时另一边等比 |
| `resize --scale` | 缩放比例，如 0.5 缩小一半、2 放大一倍 |
| `resize --stretch` | 不保持比例，拉伸到指定宽高（默认等比） |
| `convert --to` | 目标格式 jpg/png/webp（默认 jpg） |
| `-q/--quality` | JPEG/WebP 质量 1-100（默认 90） |
| `-o/--out` | 输出目录（resize 默认 resized，convert 默认 converted） |
| `--recursive` | 递归处理子文件夹 |

## 注意事项

- 需要 Pillow：`pip install Pillow`。
- 支持 jpg/jpeg/png/webp/bmp/gif 输入；动图 GIF 只取第一帧。
- 转 JPEG 时透明背景自动铺白底；PNG 转 JPG 后透明部分变白。
- EXIF 只读基础字段（厂商/型号/拍摄时间/曝光/光圈/ISO/焦距），没有 EXIF 的图片不显示该段。
- 与 [image-compress](../image-compress/) 分工：那个专攻压缩体积并出压缩率报告，这个做改尺寸、换格式与信息查看。

## 示例

`samples/` 里有两张示例图（风景图与图表）：

```bash
python image_tools.py info samples
python image_tools.py resize samples --width 320 -o samples_small
python image_tools.py convert samples --to webp
```

## 77工作室服务

图片批量处理、商品图流水线、自动化脚本？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
