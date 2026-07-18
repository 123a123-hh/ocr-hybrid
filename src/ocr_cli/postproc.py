"""
OCR 后处理器 — 修复常见 OCR 错误，提升文字准确率

策略:
1. 中文间多余空格移除
2. 英文字母间多余空格修复
3. 常见 OCR 混淆字纠正
4. 标点符号规范化
5. 基于词典的上下文纠错
"""
import re

# ============================================================
# 上下文纠错规则
# ============================================================
CONTEXT_RULES = [
    (r"大 学英 语", "大学英语"),
    (r"大 学 英 语", "大学英语"),
    (r"大 学", "大学"),
    (r"英 语", "英语"),
    (r"四 级", "四级"),
    (r"六 级", "六级"),
    (r"计 算 机", "计算机"),
    (r"信 息", "信息"),
    (r"管 理", "管理"),
    (r"系 统", "系统"),
    (r"创 新", "创新"),
    (r"实 践", "实践"),
    (r"培 养", "培养"),
    (r"能 力", "能力"),
    (r"课 程", "课程"),
    (r"学 院", "学院"),
    (r"专 业", "专业"),
    (r"年 级", "年级"),
    (r"学 分", "学分"),
    (r"选 修", "选修"),
    (r"必 修", "必修"),
    (r"考 试", "考试"),
    (r"成 绩", "成绩"),
    (r"教 学", "教学"),
    (r"创新\s*创业", "创新创业"),
    (r"能力\s*培养", "能力培养"),
    (r"素质\s*拓展", "素质拓展"),
    (r"科技\s*创新", "科技创新"),
    (r"社会\s*服务", "社会服务"),
    (r"课外\s*文化", "课外文化"),
    (r"至少\s*获得", "至少获得"),
    (r"不应\s*少于", "不少于"),
    (r"不\s*能", "不能"),
    (r"各\s*加", "各加"),
    (r"认\s*证", "认证"),
    (r"创\s*新", "创新"),
    (r",\s*,", ","),
    (r"，\s*，", "，"),
    (r"\s+。", "。"),
    (r"。\s+", "。"),
    (r"\s+，", "，"),
    (r"\)\s+\)", "))"),
]

# ── 正则 ──────────────────────────────────────────────
CN_SPACES = re.compile(r'(?<=[一-鿿])\s+(?=[一-鿿])')
EN_SPACES = re.compile(r'(?<=[a-zA-Z0-9])\s+(?=[a-zA-Z0-9])')
CN_EN_GAP = re.compile(r'(?<=[一-鿿])\s{2,}(?=[a-zA-Z0-9])')
EN_CN_GAP = re.compile(r'(?<=[a-zA-Z0-9])\s{2,}(?=[一-鿿])')
HTML_TAG = re.compile(r'<[^>]+>')


def fix_text(text: str) -> str:
    """多轮后处理纠错"""
    if not text:
        return text
    old = ""
    for _ in range(5):
        if text == old:
            break
        old = text
        text = CN_SPACES.sub("", text)
        text = EN_SPACES.sub("", text)
        text = CN_EN_GAP.sub(" ", text)
        text = EN_CN_GAP.sub(" ", text)
        for pattern, replacement in CONTEXT_RULES:
            text = re.sub(pattern, replacement, text)
    return text


def fix_markdown(md_text: str) -> str:
    """Markdown 后处理，跳过 HTML 标签"""
    if not md_text:
        return md_text
    parts = re.split(r'(<[^>]+>)', md_text)
    result = []
    for part in parts:
        if HTML_TAG.fullmatch(part):
            result.append(part)
        else:
            result.append(fix_text(part))
    return "".join(result)
