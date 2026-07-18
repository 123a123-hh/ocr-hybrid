"""
输入预处理: 格式统一, PDF 转图, 文档分析
"""
import os, tempfile
from pathlib import Path

SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".pdf"}


def pdf_to_images(pdf_path: str, dpi: int = 300) -> list[str]:
    import fitz
    doc = fitz.open(pdf_path)
    tmp = tempfile.mkdtemp(prefix="ocr_pages_")
    mat = fitz.Matrix(dpi / 72, dpi / 72)
    out = []
    for i, page in enumerate(doc):
        p = os.path.join(tmp, f"p{i+1:04d}.png")
        page.get_pixmap(matrix=mat).save(p)
        out.append(p)
    doc.close()
    return out


def is_supported(path: str) -> bool:
    return Path(path).suffix.lower() in SUPPORTED_EXT


def normalize_image(path: str) -> str:
    from PIL import Image
    img = Image.open(path)
    if img.mode != "RGB":
        img = img.convert("RGB")
    base, _ = os.path.splitext(path)
    out = f"{base}.png"
    if path != out:
        img.save(out, "PNG")
        return out
    return path


class DocInfo:
    def __init__(self, path: str):
        self.path = path
        self.ext = Path(path).suffix.lower()
        self.page_count = 1
        self._analyze()

    def _analyze(self):
        if self.ext == ".pdf":
            import fitz
            doc = fitz.open(self.path)
            self.page_count = len(doc)
            doc.close()
