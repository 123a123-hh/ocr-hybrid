"""OCR CLI 引擎基类与类型定义"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class EngineType(str, Enum):
    PADDLE = "paddle"
    STRUCTURE_V3 = "structure_v3"
    RAPID_DOC = "rapid_doc"


@dataclass
class TextBlock:
    text: str
    bbox: Optional[list] = None
    confidence: Optional[float] = None
    block_type: str = "text"


@dataclass
class PageResult:
    page_num: int
    text_blocks: list[TextBlock] = field(default_factory=list)
    raw_text: str = ""
    markdown: str = ""
    image_path: Optional[str] = None


@dataclass
class OCRResult:
    engine: EngineType
    pages: list[PageResult] = field(default_factory=list)
    full_text: str = ""
    full_markdown: str = ""
    processing_time: float = 0.0
    success: bool = True
    error: Optional[str] = None


class BaseOCREngine(ABC):
    def __init__(self, config: dict):
        self.config = config
        self._model = None

    @abstractmethod
    def initialize(self): ...

    @abstractmethod
    def process_image(self, path: str) -> OCRResult: ...

    @abstractmethod
    def process_images(self, paths: list[str]) -> OCRResult: ...

    def process_pdf(self, pdf_path: str, dpi: int = 300) -> OCRResult:
        from ocr_cli.preprocessor.input_preprocessor import pdf_to_images
        images = pdf_to_images(pdf_path, dpi)
        return self.process_images(images)

    def cleanup(self):
        self._model = None
