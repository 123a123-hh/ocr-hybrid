"""
RapidDoc 引擎 — 表格/版面/公式识别
使用 ONNX 模型, 无需 PaddlePaddle, 避开 oneDNN bug
"""
import time, re
from ocr_cli.engines import BaseOCREngine, OCRResult, PageResult, TextBlock, EngineType

_log = __import__("logging").getLogger(__name__)


class RapidDocEngine(BaseOCREngine):
    def __init__(self, config: dict):
        super().__init__(config)
        self._engine = None

    def initialize(self):
        if self._engine is not None:
            return
        try:
            from rapid_doc import RapidDoc
            from rapidocr import OCRVersion, ModelType
            _log.info("loading RapidDoc with PP-OCRv6 SMALL...")
            self._engine = RapidDoc(
                ocr_config={
                    "Det.ocr_version": OCRVersion.PPOCRV6,
                    "Det.model_type": ModelType.SMALL,
                    "Rec.ocr_version": OCRVersion.PPOCRV6,
                    "Rec.model_type": ModelType.SMALL,
                    "Cls.model_type": ModelType.MOBILE,
                    "Cls.ocr_version": OCRVersion.PPOCRV4,
                }
            )
            _log.info("RapidDoc ready (PP-OCRv6 SMALL)")
        except ImportError as e:
            raise ImportError("install rapid-doc[cpu]: pip install rapid-doc[cpu]") from e

    def process_image(self, path: str) -> OCRResult:
        return self._process([path])

    def process_images(self, paths: list[str]) -> OCRResult:
        return self._process(paths)

    def _process(self, paths: list[str]) -> OCRResult:
        self.initialize()
        t0 = time.time()
        result = OCRResult(engine=EngineType.RAPID_DOC)

        try:
            input_path = paths[0] if len(paths) == 1 else paths
            raw = self._engine([input_path], output_dir=None)
            doc = raw[0]

            items = doc.content_list_json or []
            _log.info("content items: %d", len(items))

            md_parts = []
            page_map = {}
            for item in items:
                item_type = item.get("type", "")
                page_idx = item.get("page_idx", 0)

                part = ""
                if item_type == "text":
                    t, lv = item.get("text", ""), item.get("text_level", "")
                    part = f"{'#'*int(lv)} {t}" if lv else t
                elif item_type == "table":
                    part = item.get("table_body", "")
                elif item_type in ("figure", "chart"):
                    cap = item.get("text", "")
                    part = f"![{cap}]()" if cap else ""

                if part:
                    md_parts.append(part)
                    page_map.setdefault(page_idx, []).append(part)

            result.full_markdown = "\n\n".join(md_parts)
            from ocr_cli.postproc import fix_markdown
            result.full_markdown = fix_markdown(result.full_markdown)
            result.full_text = self._strip_markdown(result.full_markdown)

            max_page = max(page_map.keys()) if page_map else 0
            for i in range(max_page + 1):
                page = PageResult(page_num=i + 1)
                page_parts = page_map.get(i, [])
                page.markdown = "\n\n".join(page_parts)
                page.raw_text = self._strip_markdown(page.markdown)
                result.pages.append(page)

            result.processing_time = round(time.time() - t0, 3)
            _log.info("RapidDoc done: %d pages, %.3fs, %d items, %d tables",
                       len(paths), result.processing_time, len(items),
                       sum(1 for it in items if it["type"] == "table"))

        except Exception as e:
            result.success, result.error = False, str(e)
            _log.error("RapidDoc failed: %s", e)
        return result

    @staticmethod
    def _strip_markdown(md: str) -> str:
        text = re.sub(r"<[^>]+>", "", md)
        text = re.sub(r"\|.*?\|", "", text, flags=re.MULTILINE)
        text = re.sub(r"#{1,6}\s+", "", text)
        text = re.sub(r"\*{1,3}", "", text)
        text = re.sub(r"`{1,3}", "", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def cleanup(self):
        self._engine = None
