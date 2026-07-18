# ocr-cli — 高性能本地 OCR 命令行工具

> PP-OCRv6 + RapidDoc 双引擎，纯 CPU 运行，支持表格/版面/文字识别。

## 特性

- **双引擎可选**：PP-OCRv6（高保真文字）/ RapidDoc（表格+版面+公式，推荐）
- **纯 CPU 运行**：无需 GPU
- **表格识别**：RapidDoc SLANet 原生支持含合并单元格
- **智能路由**：PDF/多页走 RapidDoc，单图走 PP-OCRv6
- **融合模式**：V3 结构骨架 + v6 高保真文字融合输出
- **多格式输出**：Markdown / 纯文本 / JSON / 表格
- **批量处理**：`ocr --batch *.pdf --outdir ./out`
- **管道支持**：`cat doc.pdf | ocr -`

## 快速开始

### 安装依赖

```bash
# 核心依赖（必须）
pip install Pillow PyMuPDF

# PP-OCRv6 引擎（二选一）
pip install paddlepaddle==3.2.2 paddleocr

# RapidDoc 引擎（二选一，CPU 推荐）
pip install rapid-doc[cpu]
```

### 使用

```bash
# 直接运行（无需安装）
python scripts/ocr 文档.pdf

# 安装为全局命令
pip install -e .
ocr 文档.pdf -o 结果.md

# 指定引擎
ocr 图片.jpg --mode paddle        # PP-OCRv6 文字识别
ocr 文档.pdf --mode rapid-doc     # RapidDoc 表格识别（推荐）

# 输出控制
ocr 文档.pdf -f text              # 纯文本
ocr 文档.pdf -f json              # JSON
ocr 文档.pdf -f table             # 表格优先

# 批量处理
ocr --batch "扫描件/*.pdf" --outdir ./结果
```

## 引擎对比

| 能力 | PP-OCRv6 | RapidDoc |
|:-----|:--------:|:--------:|
| 文字识别 | 高保真 (v6) | 快速 (v5 mobile) |
| 表格识别 | 纯文本 | SLANet 原生 |
| 版面分析 | - | PP-DocLayoutV2 |
| 公式识别 | - | PP-FormulaNet |
| 模型加载 | ~11s | ~1s |
| 内存占用 | ~734MB | ~39MB |

## 项目结构

```
ocr-hybrid/
├── scripts/ocr              CLI 入口
├── src/ocr_cli/
│   ├── cli.py               主入口
│   ├── postproc.py          文本后处理
│   ├── tableifier.py        坐标重建表格
│   ├── engines/             三个引擎实现
│   ├── fusion/              结果融合
│   └── preprocessor/        PDF转图片
├── tests/                   测试套件
├── setup.py
└── requirements.txt
```

## 测试

内置 18 个测试用例覆盖多种内容格式：

```bash
cd tests
python generate_tests.py   # 生成测试图片
python run_tests.py        # 运行测试
python auto_fix.py         # 自动分析
```

测试指标：
- **ContentRecall**：字符集匹配率（无序），目标 >= 95%
- **CharMatch**：严格位置匹配率

当前基线：**ContentRecall 99.12%**（17/17 全部通过）

## License

Apache 2.0
