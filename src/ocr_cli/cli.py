#!/usr/bin/env python3
"""
ocr — 高性能 OCR CLI 工具

PP-OCRv6 + RapidDoc 双引擎，智能路由，混合融合。

用法:
    ocr <file>                         自动识别 → 输出 Markdown 到 stdout
    ocr <file> -o result.md            输出到文件
    ocr <file> --mode paddle           强制 PaddleOCR (高保真文字)
    ocr <file> --mode rapid-doc        强制 RapidDoc (版面+表格)
    ocr <file> --mode hybrid           V3 骨架 + v6 文字融合
    ocr --batch *.pdf --outdir ./out   批量处理
    cat doc.pdf | ocr -                管道输入
    ocr --list-engines                 列出可用引擎
    ocr --verbose                      详细日志
"""
import argparse, sys, os, time, json, glob, logging

# ── Windows 控制台 UTF-8 编码 ──────────────────────
if sys.platform == "win32" and sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.platform == "win32" and sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ── 标识 ────────────────────────────────────────────
APP = "ocr-cli"
VERSION = "1.0.0"

_log = logging.getLogger(APP)


# ── 引擎工厂 (懒加载) ───────────────────────────────

class EngineFactory:
    """引擎工厂 — 按需加载, 用完即焚"""

    _paddle = None
    _v3 = None
    _rapid = None

    @classmethod
    def get_paddle(cls, config: dict):
        if cls._paddle is None:
            from ocr_cli.engines.paddle_ocr_engine import PaddleOCREngine
            cls._paddle = PaddleOCREngine(config)
            cls._paddle.initialize()
        return cls._paddle

    @classmethod
    def get_v3(cls, config: dict):
        if cls._v3 is None:
            from ocr_cli.engines.structure_v3_engine import StructureV3Engine
            cls._v3 = StructureV3Engine(config)
            cls._v3.initialize()
        return cls._v3

    @classmethod
    def get_rapid(cls, config: dict):
        if cls._rapid is None:
            from ocr_cli.engines.rapid_doc_engine import RapidDocEngine
            cls._rapid = RapidDocEngine(config)
            cls._rapid.initialize()
        return cls._rapid

    @classmethod
    def cleanup(cls):
        for e in ['_paddle', '_v3', '_rapid']:
            eng = getattr(cls, e, None)
            if eng:
                eng.cleanup()
                setattr(cls, e, None)
        _log.debug("引擎资源已释放")


# ── 核心处理 ───────────────────────────────────────

def process_file(path: str, mode: str, config: dict, fmt: str = "markdown") -> dict:
    """处理单个文件, 返回结果 dict"""
    from ocr_cli.preprocessor.input_preprocessor import DocInfo, pdf_to_images, normalize_image, is_supported

    if not is_supported(path):
        return {"success": False, "error": f"不支持的文件: {path}"}

    doc = DocInfo(path)
    images = pdf_to_images(path) if doc.ext == ".pdf" else [normalize_image(path)]
    t0 = time.time()

    if mode == "paddle":
        eng = EngineFactory.get_paddle(config.get("paddle", {}))
        result = eng.process_images(images)
        engine_name = "paddle"

    elif mode == "structure-v3":
        eng = EngineFactory.get_v3(config.get("structure_v3", {}))
        result = eng.process_images(images)
        engine_name = "structure_v3"

    elif mode == "rapid-doc":
        eng = EngineFactory.get_rapid(config.get("rapid_doc", {}))
        # RapidDoc handles PDFs natively - pass original path
        if doc.ext == ".pdf":
            result = eng.process_images([path])
        else:
            result = eng.process_images(images)
        engine_name = "rapid_doc"

    elif mode == "hybrid":
        eng_p = EngineFactory.get_paddle(config.get("paddle", {}))
        eng_v = EngineFactory.get_v3(config.get("structure_v3", {}))
        pr = eng_p.process_images(images)
        vr = eng_v.process_images(images)
        from ocr_cli.fusion.result_fuser import ResultFuser
        fused = ResultFuser(config.get("fusion", {})).fuse(pr, vr)
        engine_name = "hybrid"
        result_dict = {
            "success": True, "engine": engine_name,
            "markdown": fused.full_markdown, "text": fused.full_text,
            "pages": len(fused.pages), "confidence": round(fused.confidence, 4),
            "time": round(time.time() - t0, 3),
        }
        if fmt == "json":
            return result_dict
        return result_dict

    else:  # auto - smart routing
        if doc.ext == ".pdf" or doc.page_count > 3:
            eng = EngineFactory.get_rapid(config.get("rapid_doc", {}))
            if doc.ext == ".pdf":
                result = eng.process_images([path])
            else:
                result = eng.process_images(images)
            engine_name = "rapid_doc"
        else:
            eng = EngineFactory.get_paddle(config.get("paddle", {}))
            result = eng.process_images(images)
            engine_name = "paddle"

    elapsed = round(time.time() - t0, 3)
    if not result.success:
        return {"success": False, "error": result.error}

    return {
        "success": True, "engine": engine_name,
        "markdown": result.full_markdown or result.full_text,
        "text": result.full_text,
        "blocks": [
            {"text": b.text, "poly": b.bbox, "conf": b.confidence}
            for p in result.pages for b in p.text_blocks
        ],
        "pages": len(result.pages), "time": elapsed,
    }


def print_output(data: dict, fmt: str, output_file: str = None):
    """输出结果"""
    if not data["success"]:
        print(f"错误: {data['error']}", file=sys.stderr)
        sys.exit(1)

    out = ""
    if fmt == "json":
        out = json.dumps(data, ensure_ascii=False, indent=2)
    elif fmt == "text":
        out = data.get("text", "")
    elif fmt == "table":
        from ocr_cli.tableifier import tableify
        blocks = data.get("blocks", [])
        tbl = tableify(blocks)
        if tbl:
            out = tbl + "\n\n---\n\n" + data.get("text", "")
        else:
            out = data.get("text", "")
            _log.info("未检测到表格结构, 输出纯文本")
    else:
        out = data.get("markdown", "")

    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(out)
        _log.info("已写入 %s", output_file)
    else:
        print(out)


# ── 主入口 ─────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ocr",
        description=f"OCR CLI v{VERSION} — PP-OCRv6 + RapidDoc 双引擎",
        epilog="示例: ocr doc.pdf | ocr img.png --mode hybrid -o result.md",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("file", nargs="?", help="输入文件 (PDF/图片), 用 - 表示 stdin")
    p.add_argument("-m", "--mode", choices=["auto", "paddle", "structure-v3", "rapid-doc", "hybrid"],
                   default="auto", help="引擎模式 (默认 auto)")
    p.add_argument("-o", "--output", help="输出文件 (默认 stdout)")
    p.add_argument("-f", "--format", choices=["markdown", "text", "json", "table"],
                   default="markdown", help="输出格式: markdown/text/json/table")
    p.add_argument("--batch", nargs="*", help="批量处理: ocr --batch *.pdf")
    p.add_argument("--outdir", default=None, help="批量输出目录")
    p.add_argument("--list-engines", action="store_true", help="列出可用引擎")
    p.add_argument("-v", "--verbose", action="store_true", help="详细日志")
    p.add_argument("--version", action="store_true", help="版本信息")
    return p


def main(argv: list[str] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.version:
        print(f"ocr-cli v{VERSION}")
        return 0

    from ocr_cli.utils.logger import setup_logger
    setup_logger(args.verbose)

    if args.list_engines:
        print(f"ocr-cli v{VERSION}")
        print()
        print("可用引擎:")
        for name, ok, desc in [
            ("paddle", True, "PP-OCRv6  — 高保真文字识别 (轻量, CPU)"),
            ("rapid-doc", True, "RapidDoc  — 表格识别 (SLANet+ONNX, 推荐)"),
            ("structure-v3", True, "PP-StructureV3 — 坐标重建表格 (备选)"),
            ("hybrid", True, "融合模式 — V3 结构骨架 + v6 高保真文字"),
        ]:
            print(f"  [{'OK' if ok else '--'}] {name:15s}  {desc}")
        print()
        print("用法: ocr <文件> --mode <引擎>")
        return 0

    cpu_threads = os.environ.get("OCR_CPU_THREADS", "4")
    os.environ.setdefault("OMP_NUM_THREADS", cpu_threads)
    os.environ.setdefault("MKL_NUM_THREADS", cpu_threads)
    os.environ.setdefault("OPENBLAS_NUM_THREADS", cpu_threads)

    config = {
        "paddle": {"tier": os.environ.get("OCR_TIER", "medium"), "lang": "ch"},
        "structure_v3": {"lang": "ch", "use_table_recognition": True, "use_formula_recognition": True},
        "rapid_doc": {},
        "fusion": {"prefer_paddle_on_conflict": True},
    }

    if args.batch is not None:
        files = []
        for pattern in args.batch:
            files.extend(glob.glob(pattern, recursive=True))
        files = [f for f in files if os.path.isfile(f)]
        if not files:
            print("未找到匹配的文件", file=sys.stderr)
            return 1
        outdir = args.outdir or "ocr_output"
        os.makedirs(outdir, exist_ok=True)
        _log.info("批量处理 %d 个文件 → %s", len(files), outdir)
        results = []
        for f in files:
            data = process_file(f, args.mode, config, args.format)
            results.append({"file": f, **data})
            ext = ".md" if args.format in ("markdown", "table") else ".txt"
            base = os.path.splitext(os.path.basename(f))[0]
            out_path = os.path.join(outdir, f"{base}{ext}")
            print_output(data, args.format, out_path)
        ok = sum(1 for r in results if r["success"])
        _log.info("批量完成: %d/%d 成功", ok, len(results))
        EngineFactory.cleanup()
        return 0 if ok == len(results) else 1

    if not args.file:
        parser.print_help()
        return 0

    if args.file == "-":
        import tempfile
        data_in = sys.stdin.buffer.read()
        if not data_in:
            print("stdin 为空", file=sys.stderr)
            return 1
        tmp = tempfile.NamedTemporaryFile(prefix="ocr_stdin_", suffix=".png", delete=False)
        tmp.write(data_in)
        tmp.close()
        path = tmp.name
        is_pipe = True
    else:
        path = args.file
        is_pipe = False

    try:
        data = process_file(path, args.mode, config, args.format)
        print_output(data, args.format, args.output)
        return 0 if data["success"] else 1
    finally:
        EngineFactory.cleanup()
        if is_pipe:
            try:
                os.unlink(path)
            except OSError:
                pass
