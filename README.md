# image-text-replace

一个用于替换图片中文字的 Python 工具，自动保持原有字体样式、颜色和布局。

![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ 功能特点

- **智能 OCR 识别**：使用 RapidOCR 自动定位文字位置
- **字体匹配**：自动匹配系统字体，保持原有样式
- **颜色提取**：精确提取原文字颜色，确保替换后一致
- **背景修复**：智能恢复被覆盖区域的背景
- **多种输入方式**：支持自动识别 + 手动指定区域

## 📦 安装

```bash
# 克隆仓库
git clone https://github.com/your-username/image-text-replace.git
cd image-text-replace

# 安装依赖
uv sync

# 安装 OCR 支持（推荐）
uv sync --extra ocr
```

## 🚀 使用方法

### 命令行使用

```bash
# 基本用法 - 自动识别并替换文字
uv run python replace_text.py \
  --input "input.jpg" \
  --find "原文本" \
  --replace "新文本"

# 指定输出文件
uv run python replace_text.py \
  -i input.jpg \
  -f "原文本" \
  -r "新文本" \
  -o output.png

# 当原文本出现多次时，指定第几次出现
uv run python replace_text.py \
  -i input.png \
  -f "姓名" \
  -r "名称" \
  --occurrence 2

# 手动指定文字区域（当 OCR 无法识别时）
uv run python replace_text.py \
  -i input.png \
  -f "原文本" \
  -r "新文本" \
  --region 183,341,55,17

# 指定额外字体文件参与匹配
uv run python replace_text.py \
  -i input.png \
  -f "原文本" \
  -r "新文本" \
  --font /path/to/font.ttf
```

### Python 代码调用

```python
from image_text_replace import ReplaceOptions, replace_text

# 基本用法
result = replace_text(
    "input.png",
    "李东晓",
    "张继粮",
    options=ReplaceOptions(),
)
print(f"输出文件: {result.output_path}")

# 使用手动区域
from image_text_replace.types import Box

result = replace_text(
    "input.png",
    "原文本",
    "新文本",
    options=ReplaceOptions(region=Box(183, 341, 237, 357)),
)
```

## 📖 参数说明

| 参数 | 简写 | 说明 | 默认值 |
|------|------|------|--------|
| `--input` | `-i` | 输入图片路径 | 必填 |
| `--find` | `-f` | 要查找的原文本 | 必填 |
| `--replace` | `-r` | 要替换的新文本 | 必填 |
| `--output` | `-o` | 输出文件路径 | `{原文件名}_replaced.png` |
| `--occurrence` | | 替换第几次出现的文本 | 1 |
| `--region` | | 手动指定区域 `x,y,w,h` | 自动识别 |
| `--font` | | 额外字体文件路径 | 无 |
| `--padding` | | 背景修复填充像素 | 3 |

## 🎯 使用场景

- ✅ 证书、奖状中的姓名替换
- ✅ 截图、表格中的文字修改
- ✅ 海报、宣传图的文字更新
- ⚠️ 复杂纹理背景可能需要手动指定区域
- ⚠️ 旋转文字、艺术字体效果有限

## 🔧 技术原理

1. **OCR 定位**：使用 RapidOCR 检测文字位置和边界
2. **样式提取**：分析前景像素，提取颜色和笔画特征
3. **字体匹配**：遍历系统字体，通过 IoU + 边缘相似度 + 笔画密度匹配最佳字体
4. **背景修复**：使用行中值填充被覆盖区域
5. **文字渲染**：使用匹配的字体和颜色绘制新文字

## 📁 项目结构

```
image-text-replace/
├── src/
│   └── image_text_replace/
│       ├── __init__.py      # 包入口
│       ├── cli.py           # 命令行接口
│       ├── engine.py        # 核心引擎
│       ├── fonts.py         # 字体匹配算法
│       ├── background.py    # 背景修复
│       ├── ocr.py           # OCR 封装
│       └── types.py         # 类型定义
├── tests/
│   └── test_engine.py       # 单元测试
├── replace_text.py          # 启动脚本
├── pyproject.toml           # 项目配置
└── README.md
```

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License
