"""
PP-StructureV3 引擎 — 版面分析 + 表格 + 公式
当 V3 管线不可用时自动降级为 PaddleOCR + 坐标重建表格
"""
import time
from ocr_cli.engines import BaseOCREngine, OCRResult, PageResult, TextBlock, EngineType

_log = __import__("logging").getLogger(__name__)


class StructureV3Engine(BaseOCREngine):
    def __init__(self, config: dict):
        super().__init__(config)
        self.lang = config.get("lang", "ch")
        self.use_table = config.get("use_table_recognition", True)
        self.use_formula = config.get("use_formula_recognition", True)
        self._pipe = None

    def initialize(self):
        if self._pipe is not None:
            return
        try:
            from paddleocr import PPStructureV3
            _log.info("loading PP-StructureV3...")
            self._pipe = PPStructureV3(
                lang=self.lang,
                use_table_recognition=self.use_table,
                use_formula_recognition=self.use_formula,
                use_region_detection=True,
                layout_threshold=0.5,
                ocr_version="PP-OCRv5",
            )
            _log.info("PP-StructureV3 ready")
        except Exception as e:
            _log.warning("PP-StructureV3 unavailable (%s), will fallback", e)
            self._pipe = None

    def process_image(self, path: str) -> OCRResult:
        self.initialize()
        result = OCRResult(engine=EngineType.STRUCTURE_V3)
        if self._pipe is not None:
            return self._process_v3(path, result)
        else:
            return self._process_fallback(path, result)

    def process_images(self, paths: list[str]) -> OCRResult:
        self.initialize()
        t0 = time.time()
        result = OCRResult(engine=EngineType.STRUCTURE_V3)
        mds = []
        for i, p in enumerate(paths, 1):
            pr = self.process_image(p)
            if pr.pages:
                pr.pages[0].page_num = i
                result.pages.append(pr.pages[0])
                mds.append(pr.full_markdown)
        result.full_markdown = "\n\n---\n\n".join(md for md in mds if md)
        result.full_text = "\n".join(p.raw_text for p in result.pages)
        result.processing_time = round(time.time() - t0, 3)
        return result

    def _process_v3(self, path: str, result: OCRResult) -> OCRResult:
        t0 = time.time()
        try:
            raw = self._pipe.predict(path)
            page = PageResult(page_num=1, image_path=path)
            md_parts, txt_parts = [], []
            has_content = False
            for region in raw:
                rtype = region.get("type")
                res = region.get("res", "")
                text = self._extract_text(res)
                if not text and rtype is None:
                    continue
                has_content = True
                block = TextBlock(text=text, block_type=rtype or "text")
                page.text_blocks.append(block)
                md = self._to_md(rtype, res, text)
                if md:
                    md_parts.append(md)
                if text:
                    txt_parts.append(text)
            if not has_content:
                _log.info("V3 returned empty, falling back to coord-rebuild")
                return self._process_fallback(path, result)
            page.markdown = "\n\n".join(md_parts)
            page.raw_text = "\n".join(txt_parts)
            result.pages.append(page)
            result.full_markdown = page.markdown
            result.full_text = page.raw_text
            result.processing_time = round(time.time() - t0, 3)
        except Exception as e:
            _log.warning("V3 failed (%s), falling back", e)
            return self._process_fallback(path, result)
        return result

    def _process_fallback(self, path: str, result: OCRResult) -> OCRResult:
        t0 = time.time()
        try:
            from paddleocr import PaddleOCR
            ocr = PaddleOCR(ocr_version="PP-OCRv6", lang=self.lang,
                            text_det_thresh=0.3)
            raw = list(ocr.predict(path))
            page = PageResult(page_num=1, image_path=path)

            if not raw:
                result.pages.append(page)
                result.processing_time = round(time.time() - t0, 3)
                return result

            r = raw[0]
            texts = r.get("rec_texts") or []
            scores = r.get("rec_scores") or []
            polys = r.get("dt_polys") or []

            blocks = []
            for i, text in enumerate(texts):
                poly = polys[i].tolist() if i < len(polys) else None
                conf = scores[i] if i < len(scores) else None
                y_c = (poly[0][1] + poly[2][1]) / 2 if poly else 0
                x_l = poly[0][0] if poly else 0
                blocks.append({"text": text, "conf": conf, "poly": poly,
                               "y": y_c, "x": x_l})

            if not blocks:
                result.pages.append(page)
                result.processing_time = round(time.time() - t0, 3)
                return result

            try:
                table_md = self._rebuild_table(blocks)
            except Exception as e:
                _log.warning("rebuild_table error: %s", e)
                table_md = ""

            if table_md:
                page.markdown = table_md
            else:
                blocks.sort(key=lambda b: (b["y"], b["x"]))
                page.markdown = "\n".join(b["text"] for b in blocks)

            page.raw_text = "\n".join(b["text"] for b in blocks)
            for b in blocks:
                page.text_blocks.append(TextBlock(
                    text=b["text"], bbox=b["poly"], confidence=b["conf"]))
            result.pages.append(page)
            result.full_markdown = page.markdown
            result.full_text = page.raw_text
            result.processing_time = round(time.time() - t0, 3)
        except Exception as e:
            result.success, result.error = False, str(e)
            _log.error("fallback failed: %s", e)
        return result

    def _rebuild_table(self, blocks: list[dict]) -> str:
        if len(blocks) < 6:
            return ""
        blocks.sort(key=lambda b: b["y"])
        gaps = [blocks[i+1]["y"] - blocks[i]["y"] for i in range(len(blocks)-1)]
        if not gaps:
            return ""
        thresh = max(sorted(gaps)[max(0, len(gaps)//3)] * 1.8, 8)
        rows = []
        cur = [blocks[0]]
        for b in blocks[1:]:
            if b["y"] - cur[-1]["y"] < thresh:
                cur.append(b)
            else:
                rows.append(cur)
                cur = [b]
        rows.append(cur)
        if len(rows) < 3:
            return ""
        for r in rows:
            r.sort(key=lambda b: b["x"])
        max_c = max(len(r) for r in rows)
        if max_c < 3:
            return ""
        lines = []
        hdr = rows[0][:max_c]
        lines.append("| " + " | ".join(b["text"].replace("\n", " ") for b in hdr) + " |")
        lines.append("| " + " | ".join("---" for _ in hdr) + " |")
        for row in rows[1:]:
            cells = [b["text"].replace("\n", " ") for b in row[:max_c]]
            while len(cells) < max_c:
                cells.append("")
            lines.append("| " + " | ".join(cells) + " |")
        return "\n".join(lines)

    @staticmethod
    def _extract_text(res) -> str:
        if isinstance(res, str):
            return res
        if hasattr(res, "to_markdown"):
            try:
                return res.to_markdown()
            except Exception:
                pass
        return str(res) if res else ""

    @staticmethod
    def _to_md(rtype, res, text: str) -> str:
        if not text:
            return ""
        if rtype == "title":
            return f"## {text}"
        if rtype == "table":
            import pandas as pd
            if isinstance(res, pd.DataFrame):
                return res.to_markdown(index=False)
            return text
        if rtype == "formula":
            return f"$$ {text} $$"
        return text

    def cleanup(self):
        self._pipe = None
