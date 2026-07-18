"""
生成 OCR 测试集 — 覆盖各种内容格式
每个测试用例生成: images/test_NN_描述.png + expected/test_NN_描述.txt
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(OUT_DIR, "images")
EXP_DIR = os.path.join(OUT_DIR, "expected")
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(EXP_DIR, exist_ok=True)

FONT_PATH = None
for fp in ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simsun.ttc",
           "C:/Windows/Fonts/simhei.ttf"]:
    if os.path.exists(fp):
        FONT_PATH = fp
        break
if not FONT_PATH:
    raise SystemExit("找不到中文字体")


def make_test(case_id: str, title: str, lines: list, w=900, h=None, font_size=22):
    line_h = font_size + 8
    margin = 30
    if h is None:
        h = margin * 2 + len(lines) * line_h + 40

    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, font_size)

    y = margin
    for line in lines:
        draw.text((margin, y), line, fill="black", font=font)
        y += line_h

    img_path = os.path.join(IMG_DIR, f"{case_id}.png")
    img.save(img_path, quality=95)

    gt_lines = []
    for line in lines:
        clean = line.replace("[TAB]", "\t").replace("[BOLD]", "").replace("[/BOLD]", "")
        gt_lines.append(clean)
    gt_text = "\n".join(gt_lines).strip()

    exp_path = os.path.join(EXP_DIR, f"{case_id}.txt")
    with open(exp_path, "w", encoding="utf-8") as f:
        f.write(gt_text)

    print(f"  [{case_id}] {title} → ({img.size})")
    return img_path, exp_path


# ════════════════════════════════════════════════════════
# 测试用例 (16 种内容格式)
# ════════════════════════════════════════════════════════

make_test("test_01_纯中文", "纯中文段落", [
    "网络安全等级保护是国家信息安全保障工作的基本制度。",
    "根据《中华人民共和国网络安全法》规定，国家实行网络安全等级保护制度。",
    "等级保护对象包括基础信息网络、信息系统、云计算平台、物联网等。",
    "安全保护等级共分为五级，第一级最低，第五级最高。",
    "不同安全保护等级的对象应具备相应级别的安全保护能力。",
    "安全通用要求适用于所有等级保护对象，是所有对象都必须满足的基本要求。",
    "针对云计算、移动互联、物联网、工业控制等新技术新应用，",
    "还制定了相应的安全扩展要求，以覆盖各类应用场景的安全需求。",
    "等级保护工作的核心是确保不同安全等级的对象具有相适应的安全保护能力。",
], font_size=24)

make_test("test_02_中英混合", "中英文技术文档", [
    "OCR (Optical Character Recognition) 技术将图片中的文字转换为可编辑文本。",
    "PP-OCRv6 是百度飞桨推出的新一代 OCR 系统，支持中英文识别。",
    "该模型在 MLT-2019 数据集上达到了 82.1% 的精度；",
    "在 ICDAR-2015 数据集上精度为 83.5%。推理速度可达 10ms/张。",
    "RapidDoc (v0.9.7) 基于 ONNX Runtime，支持表格结构识别 (SLANet)。",
    "SLANet 在 SciTSR 数据集上达到 98.1% 的表格结构准确率。",
    "HyOCR-1.5 by Tencent 是一个端到端 OCR VLM，支持 331 种语言。",
    "传统 OCR 管线包括：文本检测 → 方向分类 → 文字识别。",
    "端到端 OCR 模型将检测和识别统一在一个网络中进行。",
    "CPU 推理时，ONNX Runtime 比 PyTorch 快 3-5 倍。",
    "eval-2025/test_ocr.py:67 行定义了字符级精度计算函数。",
], font_size=22)

make_test("test_03_简单表格", "数据表格", [
    "课程表",
    "---",
    "| 时间       | 周一       | 周二       | 周三       |",
    "| 08:00-09:40 | 高等数学   | 大学英语   | 数据结构   |",
    "| 10:00-11:40 | 线性代数   | 体育       | 计算机网络 |",
    "| 14:00-15:40 | 操作系统   |  Python  | 人工智能   |",
    "| 16:00-17:40 | 数字逻辑   | 实验课     | 自习       |",
    "---",
    "注：实验课需提前到实验楼 A301 教室。",
], font_size=22)

make_test("test_04_数值表格", "财务数据表格", [
    "2024年Q4项目支出明细",
    "---",
    "| 项目名称       | 预算(万元) | 已支出(万元) | 完成度 |",
    "| 网络安全整改   | 250.00     | 187.50       | 75%    |",
    "| 系统升级改造   | 180.00     | 162.00       | 90%    |",
    "| 数据备份建设   | 95.50      | 71.63        | 75%    |",
    "| 安全培训       | 30.00      | 28.50        | 95%    |",
    "| 合计           | 555.50     | 449.63       | 80.9%  |",
    "---",
], font_size=22)

make_test("test_05_列表", "多层列表", [
    "网络安全整改措施：",
    "一、物理安全",
    "  1. 部署机房门禁系统，采用指纹+刷卡双因子认证",
    "  2. 安装24小时视频监控，保存记录不少于90天",
    "  3. 配备UPS不间断电源，续航时间不低于2小时",
    "二、网络安全",
    "  • 部署下一代防火墙 (NGFW)，开启入侵防御模块",
    "  • 核心交换机配置 VLAN 隔离，各业务网段分离",
    "  • 部署 SSL VPN 实现远程安全接入",
    "三、系统安全",
    "  1) 操作系统最小化安装，关闭非必要端口和服务",
    "  2) 每月进行一次漏洞扫描，高危漏洞72小时内修复",
    "  3) 部署主机安全卫士，开启文件完整性监控",
    "注意事项：",
    "  - 所有变更需提交变更申请，审批后方可执行",
    "  - 系统维护窗口为每周日凌晨 02:00-06:00",
], font_size=22)

make_test("test_06_代码", "Python代码片段", [
    "def calculate_char_match(pred: str, gt: str) -> float:",
    '    """计算字符级匹配率"""',
    "    if not gt:",
    "        return 1.0",
    "    matches = sum(1 for p, g in zip(pred, gt) if p == g)",
    "    return matches / len(gt)",
    "",
    "def extract_text_from_image(path: str) -> str:",
    "    # 调用 OCR 引擎",
    '    result = ocr_engine.recognize(path)',
    "    return postprocess(result)",
    "",
    "if __name__ == '__main__':",
    '    text = extract_text_from_image("test.png")',
    "    print(f'识别结果: {text}')",
], font_size=20)

make_test("test_07_英文", "纯英文文档", [
    "Abstract",
    "This paper presents a comprehensive evaluation of deep learning models",
    "for optical character recognition (OCR) in natural scene images.",
    "We compare PP-OCRv6, PaddleOCR, and Tesseract on various benchmarks.",
    "",
    "1. Introduction",
    "Optical Character Recognition (OCR) is a fundamental task in computer",
    "vision with applications ranging from document digitization to",
    "autonomous driving. Recent advances in deep learning have significantly",
    "improved the accuracy of OCR systems.",
    "",
    "2. Methodology",
    "2.1 Dataset",
    "We evaluate on three public datasets: ICDAR-2015, MLT-2025, and a",
    "custom dataset of 500 Chinese document images.",
    "",
    "2.2 Evaluation Metrics",
    "- Character-level Accuracy (CA): exact match at character level",
    "- Word-level Precision (WP): percentage of correct words",
    "- Field-level F1 (F1): for structured information extraction",
], font_size=22)

make_test("test_08_公式", "数学公式和符号", [
    "机器学习中的常用公式：",
    "",
    "1. 线性回归: y = wx + b",
    "2. 交叉熵损失: L = -sum(y * log(y_pred))",
    "3. 梯度下降: theta = theta - alpha * grad(J)",
    "4. 准确率: Accuracy = (TP + TN) / (TP + TN + FP + FN)",
    "5. F1 分数: F1 = 2 * P * R / (P + R)",
    "",
    "神经网络层定义：",
    "  Input(784) -> Dense(256, ReLU) -> Dropout(0.5)",
    "  -> Dense(128, ReLU) -> Dense(10, Softmax)",
    "",
    "常量定义:",
    "  BATCH_SIZE = 32    LEARNING_RATE = 0.001",
    "  EPOCHS = 50        DROPOUT_RATE = 0.5",
], font_size=22)

make_test("test_09_综合", "综合文档", [
    "项目验收报告",
    "",
    "项目名称：企业网络安全等级保护整改项目",
    "项目编号：SEC-2024-0088    验收日期：2024-12-20",
    "",
    "一、项目概况",
    "本项目针对公司核心业务系统开展网络安全等级保护三级整改工作。",
    "整改范围包括：边界防护、入侵检测、数据加密、安全审计等模块。",
    "",
    "二、验收内容",
    "  2.1 安全物理环境",
    "    - 机房温湿度控制系统运行正常，温度保持在 22±2°C",
    "    - UPS 续航测试通过，满载续航时间 156 分钟",
    "  2.2 安全通信网络",
    "    - 网络架构满足三级要求，关键链路冗余部署",
    "    - 通信数据使用 TLS 1.3 加密传输",
    "",
    "三、验收结论",
    "编号  检查项          结果  备注",
    "---",
    "1     物理安全        通过  符合三级要求",
    "2     网络安全        通过  防火墙策略已优化",
    "3     主机安全        通过  漏洞已全部修复",
    "4     应用安全        通过  Web应用防火墙已部署",
    "5     数据安全        通过  加密备份机制已建立",
    "---",
    "",
    "验收组长：张工    验收日期：2024-12-20",
], font_size=20, w=950, h=780)

make_test("test_10_长文本", "长篇文本", [
    "第一章  总则",
    "",
    "第一条  为了保障网络安全，维护网络空间主权和国家安全、社会公共利益，",
    "保护公民、法人和其他组织的合法权益，促进经济社会信息化健康发展，制定本法。",
    "",
    "第二条  在中华人民共和国境内建设、运营、维护和使用网络，以及网络安全的",
    "监督管理，适用本法。",
    "",
    "第三条  国家坚持网络安全与信息化发展并重，遵循积极利用、科学发展、依法",
    "管理、确保安全的方针，推进网络基础设施建设和互联互通，鼓励网络技术创新",
    "和应用，支持培养网络安全人才，建立健全网络安全保障体系，提高网络安全保护能力。",
    "",
    "第四条  国家制定并不断完善网络安全战略，明确保障网络安全的基本要求和",
    "主要目标，提出重点领域的网络安全政策、工作任务和措施。",
    "",
    "第五条  国家采取措施，监测、防御、处置来源于中华人民共和国境内外的网络",
    "安全风险和威胁，保护关键信息基础设施免受攻击、侵入、干扰和破坏，依法",
    "惩治网络违法犯罪活动，维护网络空间安全和秩序。",
    "",
    "第六条  国家倡导诚实守信、健康文明的网络行为，推动传播社会主义核心价值",
    "观，采取措施提高全社会的网络安全意识和水平，形成全社会共同参与促进网络",
    "安全的良好环境。",
], font_size=22, w=920, h=780)

make_test("test_11_流程图", "流程图", [
    "系统架构图",
    "",
    "┌──────────┐     ┌──────────┐     ┌──────────┐",
    "│ 客户端   │────>│ API网关  │────>│ 业务服务  │",
    "│ (浏览器) │     │ (Kong)   │     │ (Python)  │",
    "└──────────┘     └──────────┘     └────┬─────┘",
    "                                        │",
    "                               ┌────────v────────┐",
    "                               │  数据库 (MySQL)  │",
    "                               └─────────────────┘",
    "",
    "请求流程: 客户端 → API网关 → 认证 → 业务服务 → 数据库",
], font_size=22)

make_test("test_12_竖排文字", "竖排与特殊排版", [
    "【公告】    系统维护通知",
    "",
    "尊敬的各位用户：",
    "  系统将于 2024年12月31日 23:00 进行升级维护，",
    "  预计维护时间 4 小时，期间服务将暂停使用。",
    "",
    "  请提前保存好您的工作，给您带来的不便敬请谅解。",
    "",
    "                      技术支持中心",
    "                      2024年12月28日",
    "",
    "══════════════════════════════════════════",
    "  Tel: 010-12345678    Email: support@example.com",
], font_size=22)

make_test("test_13_复杂表格", "复杂合并表格", [
    "产品规格表",
    "---",
    "| 产品型号 | 配置项         | 规格参数                     |",
    "| RTX 4090 | GPU核心        | 16384 CUDA Cores             |",
    "|          | 显存           | 24GB GDDR6X                  |",
    "|          | 功耗           | 450W TDP                     |",
    "| RTX 4080 | GPU核心        | 9728 CUDA Cores              |",
    "|          | 显存           | 16GB GDDR6X                  |",
    "|          | 功耗           | 320W TDP                     |",
    "| 对比总结 | 性能差距       | 4090 比 4080 快约 30-40%     |",
    "---",
], font_size=22)

make_test("test_14_无文字负样本", "无文字图片（负样本）", [
    "如图片中没有文字，OCR 应返回空或极短内容。",
    "此图片描述：一张风景照片，蓝天白云，远处有山脉，",
    "近处是一片绿色的草地，草地上有几棵松树。",
    "图片中不存在任何文字符号。",
], font_size=22)

make_test("test_15_带水印文本", "水印/噪声文本", [
    "机密文件 — 内部资料",
    "",
    "网络安全等级保护测评报告",
    "",
    "被测评单位：XXXX科技有限公司",
    "测评机构：XXX信息安全测评中心",
    "报告编号：CP-2024-01234",
    "",
    "测评结论：",
    "  物理安全：符合三级要求",
    "  网络安全：基本符合，需整改2项",
    "  主机安全：符合要求",
    "  应用安全：基本符合，需整改1项",
    "",
    "测评日期：2024年11月15日",
], font_size=22, w=950, h=550)

make_test("test_16_特殊符号", "特殊符号与标点", [
    "C++ 与 C# 对比分析 (2024-2025)",
    "",
    "1. 性能对比: C++ ~ 1.5x-2x C# (受场景影响)",
    "2. 内存管理: C++ 手动 (malloc/free) vs C# GC (自动)",
    "3. 平台支持: C++ (全平台) vs C# (.NET/.NET Framework)",
    "4. 学习曲线: C++ (难) vs C# (中等)",
    "5. 生态成熟度: C++ (85%) vs C# (90%)",
    "",
    "代码示例 (C++20):",
    '  auto result = std::accumulate(v.begin(), v.end(), 0,',
    "    [](int a, int b) { return a + b; });",
    "",
    "运算符: + - * / % = == != < > <= >= && || & | ! ~",
    "括号: () {} [] <> 【】 「」『』【】《》",
], font_size=20)

print(f"\n所有测试用例生成完毕！")
print(f"   图片: {IMG_DIR}/")
print(f"   基准: {EXP_DIR}/")
