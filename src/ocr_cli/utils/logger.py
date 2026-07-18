import logging, sys


def setup_logger(verbose: bool = False):
    level = logging.DEBUG if verbose else logging.WARNING
    fmt = "%(asctime)s | %(levelname)-5s | %(message)s"
    logging.basicConfig(level=level, format=fmt, stream=sys.stderr)
    return logging.getLogger("ocr")
