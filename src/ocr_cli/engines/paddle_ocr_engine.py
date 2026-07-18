"""
PP-OCRv6 引擎 — 轻量高保真文字识别
适配 PaddleOCR v3.7.0+ (predict API)
"""
import time
from ocr_cli.engines import BaseOCREngine, OCRResult, PageResult, TextBlock, EngineType

_log = __import__("logging").getLogger(__name__)


class PaddleOCREngine(BaseOCREngine):
    def __init__(self, config: dict):
        super().__init__(config)
        self.tier = config.get("tier", "medium")
        self.lang = config.get("lang", "ch")
        self._ocr = None

    def initialize(self):
        if self._ocr is not None:
            return
        try:
            from paddleocr import PaddleOCR
            _log.info("加载 PaddleOCR PP-OCRv6 (%s, lang=%s)...", self.tier, self.lang)
            self._ocr = PaddleOCR(
                ocr_version="PP-OCRv6",
                lang=self.lang,
                text_det_thresh=0.3,
            )
            _log.info("PaddleOCR 就绪")
        except Exception as e:
            raise RuntimeError(f"PaddleOCR 初始化失败: {e}")

    def process_image(self, path: str) -> OCRResult:
        self.initialize()
        t0 = time.time()
        result = OCRResult(engine=EngineType.PADDLE)
        try:
            raw = list(self._ocr.predict(path))
            page = PageResult(page_num=1, image_path=path)

            if raw:
                r = raw[0]
                rec_texts = r.get("rec_texts") or []
                rec_scores = r.get("rec_scores") or []
                dt_polys = r.get("dt_polys") or []

                for i, text in enumerate(rec_texts):
                    conf = rec_scores[i] if i < len(rec_scores) else None
                    poly = dt_polys[i].tolist() if i < len(dt_polys) else None
                    page.text_blocks.append(TextBlock(
                        text=text,
                        bbox=poly,
                        confidence=round(float(conf), 4) if conf else None,
                    ))

                page.text_blocks.sort(
                    key=lambda b: (b.bbox[0][1] if b.bbox else 0,
                                   b.bbox[0][0] if b.bbox else 0)
                )
                page.raw_text = "\n".join(b.text for b in page.text_blocks)

            result.pages.append(page)
            result.full_text = page.raw_text
            result.processing_time = round(time.time() - t0, 3)
            _log.info("PaddleOCR: %s  %.3fs  %d 块",
                       path, result.processing_time, len(page.text_blocks))
        except Exception as e:
            result.success, result.error = False, str(e)
            _log.error("PaddleOCR 处理失败: %s", e)
        return result

    def process_images(self, paths: list[str]) -> OCRResult:
        self.initialize()
        t0 = time.time()
        result = OCRResult(engine=EngineType.PADDLE)
        texts = []
        for i, p in enumerate(paths, 1):
            pr = self.process_image(p)
            if pr.pages:
                pr.pages[0].page_num = i
                result.pages.append(pr.pages[0])
                texts.append(pr.full_text)
        result.full_text = "\n".join(texts)
        result.processing_time = round(time.time() - t0, 3)
        return result

    def cleanup(self):
        self._ocr = None
