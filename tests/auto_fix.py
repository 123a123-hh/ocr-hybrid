"""
自动修复 — 分析 OCR 错误模式，改进后处理规则
"""
import json, re, os, sys
from pathlib import Path

TEST_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
PROJ_DIR = TEST_DIR.parent
RES_DIR = TEST_DIR / "results"
POSTPROC_PATH = PROJ_DIR / "src/ocr_cli/postproc.py"


def get_latest_report() -> dict | None:
    reports = sorted(RES_DIR.glob("report_*.json"))
    return json.loads(reports[-1].read_text(encoding="utf-8")) if reports else None


def analyze_errors(report: dict) -> list:
    errors = []
    for test in report.get("tests", []):
        if test.get("content_recall", 0) < 0.95:
            errors.append({
                "case": test["case"],
                "content_recall": test.get("content_recall", 0),
                "char_match": test.get("char_match", 0),
                "repeat_rate": test.get("repeat_rate", 0),
            })
    return errors


def check_regressions(report: dict) -> list:
    reports = sorted(RES_DIR.glob("report_*.json"))
    if len(reports) < 2:
        return []
    prev = json.loads(reports[-2].read_text(encoding="utf-8"))
    regressions = []
    for ct in report.get("tests", []):
        pt = next((t for t in prev.get("tests", []) if t["case"] == ct["case"]), None)
        if pt and ct.get("content_recall", 0) < pt.get("content_recall", 0) - 0.02:
            regressions.append({
                "case": ct["case"],
                "from": pt.get("content_recall", 0),
                "to": ct.get("content_recall", 0),
            })
    return regressions


def needs_fix(report: dict) -> bool:
    s = report.get("summary", {})
    if s.get("avg_content_recall", 1) < 0.95:
        return True
    if s.get("pass_rate_95", 1) < 0.8:
        return True
    return False


def print_status(report: dict, regressions: list, errors: list, fixed: bool):
    s = report.get("summary", {})
    print(f"STATUS: avg_cr={s.get('avg_content_recall',0):.2%} "
          f"pass={s.get('passed_95',0)}/{s.get('total',0)} "
          f"need_fix={'yes' if fixed else 'no'} "
          f"errors={len(errors)} regressions={len(regressions)}")


if __name__ == "__main__":
    report = get_latest_report()
    if not report:
        print("STATUS: no_report")
        sys.exit(0)

    errors = analyze_errors(report)
    regressions = check_regressions(report)

    if needs_fix(report) or regressions:
        print_status(report, regressions, errors, fixed=True)
        print(f"\n需要修复: {len(errors)} 个低分用例, "
              f"{len(regressions)} 个退步")
        print("\n建议修复方向:")
        for e in errors:
            print(f"  - {e['case']}: CharMatch={e['char_match']:.1%}")
            if e.get("repeat_rate", 0) > 0.3:
                print(f"    可能原因: 重复/幻觉 "
                      f"(重复率 {e['repeat_rate']:.1%})")
        if regressions:
            for r in regressions:
                print(f"  - {r['case']}: {r['from']:.1%} -> "
                      f"{r['to']:.1%} (退步)")
        print(f"\n请检查 postproc.py 是否需要补充混淆字/上下文规则。")
    else:
        print_status(report, regressions, errors, fixed=False)
        print("✅ 精度达标，无需修复")
