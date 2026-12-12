# color_tools.py — 颜色工具

> 77工作室免费小工具：HEX/RGB/HSL 互转、配色方案生成、WCAG 对比度检测，做设计和前端不用再开网页查。

## 它能做什么

- **颜色互转**：`#2A7FFF`、`rgb(42,127,255)`、`hsl(214,100%,58%)` 任意一种输入，三种格式一次给出
- **配色方案**：给一个主色，生成互补色、类比色、三角色、分裂互补、单色深浅五种方案，每色带 HEX/RGB/HSL
- **对比度检测**：文字色与背景色的对比度比值 + WCAG AA/AAA 通过情况（普通文本/大文本分开判），不通过给改进建议

## 怎么用

需要 Python 3.8+，纯标准库。

```bash
# 互转
python color_tools.py convert "#2A7FFF"
python color_tools.py convert "hsl(150, 60%, 45%)"

# 配色：互补 / 类比 / 三角色
python color_tools.py palette "#2A7FFF" --scheme complementary
python color_tools.py palette "#FF6B6B" --scheme triadic
python color_tools.py palette "#F5A623" --scheme analogous

# 对比度：文字色 背景色
python color_tools.py contrast "#333333" "#FFFFFF"
python color_tools.py contrast "#999999" "#FFFFFF"
```

目录里 `sample_colors.txt` 有几个示例颜色，可逐行拿来试。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `convert 颜色` | 输出 HEX / RGB / HSL 三种格式 |
| `palette 颜色 [--scheme 方案]` | complementary 互补（默认）、analogous 类比、triadic 三角色、split 分裂互补、mono 单色 |
| `contrast 文字色 背景色` | 对比度比值与 WCAG 通过情况 |

颜色输入支持 `#RRGGBB`、`#RGB`、`rgb(r,g,b)`、`hsl(h,s%,l%)`。

## 注意事项

- WCAG 判定：AA 普通文本需 ≥4.5、大文本（≥18pt 或 14pt 粗体）需 ≥3；AAA 普通文本需 ≥7。正文请至少过 AA。
- 配色按色轮角度生成（互补 +180°、三角色 +120°/+240°、类比 ±30°），饱和度与明度沿用主色，落地时可按品牌再微调深浅。
- HSL 换算有取整，往返转换可能差 1-3 个 RGB 单位，属正常。
- 纯本地运行，不联网。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

页面配色、样式批量处理这类前端小活，可以找 77工作室 做 Bug修复（100 元起）或脚本自动化（300 元起）。

## 测试

```bash
python -m unittest test_color_tools -v
```
