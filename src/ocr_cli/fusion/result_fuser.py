"""
结果融合: V3 结构骨架 + v6 高保真文字
"""
import re
from ocr_cli.engines import OCRResult


class FusionResult:
    def __init__(self, md: str, text: str, pages: list, conflicts: list, confidence: float):
        self.full_markdown = md
        self.full_text = text
        self.pages = pages
        self.conflicts = conflicts
        self.confidence = confidence


class ResultFuser:
    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.prefer_paddle = self.config.get("prefer_paddle_on_conflict", True)

    def fuse(self, paddle: OCRResult, v3: OCRResult) -> FusionResult:
        conflicts = []
        pd_texts = [b.text for p in paddle.pages for b in p.text_blocks if b.text.strip()]
        v3_md = v3.full_markdown

        for bt in pd_texts:
            if bt and bt not in v3_md:
                conflicts.append({"text": bt, "source": "paddle_only"})

        if conflicts and self.prefer_paddle:
            _log = __import__("logging").getLogger(__name__)
            _log.info("融合: PaddleOCR 有 %d 段额外文本, 已合并", len(conflicts))
            extra = "\n\n".join(c["text"] for c in conflicts[:10])
            if extra:
                v3_md = v3_md + "\n\n" + extra if v3_md else extra

        conf = 0.85
        all_c = [b.confidence for p in paddle.pages for b in p.text_blocks if b.confidence]
        if all_c:
            conf = sum(all_c) / len(all_c)
        conf = max(0.0, min(1.0, conf - len(conflicts) * 0.02))

        text = re.sub(r"\n{3,}", "\n\n", re.sub(r"\|.*?\|", "", v3_md, flags=re.MULTILINE))
        text = re.sub(r"#{1,6}\s+", "", text)
        text = re.sub(r"\*\*?(.*?)\*\*?", r"\1", text).strip()

        return FusionResult(md=v3_md, text=text, pages=paddle.pages or v3.pages,
                            conflicts=conflicts, confidence=conf)
