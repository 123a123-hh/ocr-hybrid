"""
OCR 每日测试运行器 — 跑测试集 → 算精度 → 记录结果
"""
import os, sys, re, json, time, subprocess
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

TEST_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
PROJ_DIR = TEST_DIR.parent
IMG_DIR = TEST_DIR / "images"
EXP_DIR = TEST_DIR / "expected"
RES_DIR = TEST_DIR / "results"
OCR_CMD = ["python", str(PROJ_DIR / "scripts/ocr")]

os.makedirs(RES_DIR, exist_ok=True)
os.environ["GLOG_minloglevel"] = "3"
os.environ["PPOCR_LOG"] = "0"


def run_ocr(image_path: str) -> str:
    cmd = OCR_CMD + [image_path, "-f", "text"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120,
                            encoding="utf-8", errors="replace")
    out = result.stdout.strip()
    noise_patterns = [
        r'^ReduceMeanCheckIfOneDNNSupport.*$',
        r'^{.*"ReduceMean.*$',
    ]
    clean_lines = []
    for line in out.splitlines():
        skip = False
        for pat in noise_patterns:
            if re.match(pat, line.strip()):
                skip = True
                break
        if not skip:
            clean_lines.append(line)
    return "\n".join(clean_lines).strip()


def char_match_rate(pred: str, gt: str) -> float:
    if not gt:
        return 1.0 if not pred else 0.0
    if not pred:
        return 0.0
    pred_clean = re.sub(r'\s+', '', pred)
    gt_clean = re.sub(r'\s+', '', gt)
    if not gt_clean:
        return 1.0 if not pred_clean else 0.0
    matches = sum(1 for i in range(min(len(pred_clean), len(gt_clean)))
                  if pred_clean[i] == gt_clean[i])
    return matches / len(gt_clean)


def content_recall(pred: str, gt: str) -> float:
    if not gt:
        return 1.0 if not pred else 0.0
    if not pred:
        return 0.0
    pred_set = set(re.sub(r'\s+', '', pred))
    gt_set = set(re.sub(r'\s+', '', gt))
    if not gt_set:
        return 1.0
    found = sum(1 for c in gt_set if c in pred_set)
    return found / len(gt_set)


def check_repeating(text: str) -> float:
    if len(text) < 50:
        return 0.0
    lines = text.strip().split('\n')
    unique = len(set(lines))
    if len(lines) < 2:
        return 0.0
    return 1.0 - (unique / len(lines))


def run_all_tests() -> dict:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results = {
        "timestamp": timestamp,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "test_count": 0, "tests": [], "summary": {},
    }

    test_files = sorted(IMG_DIR.glob("*.png"))
    print(f"\n{'='*60}")
    print(f"  OCR 测试 — {results['date']}")
    print(f"  共 {len(test_files)} 个测试用例")
    print(f"{'='*60}\n")

    char_matches, content_recalls, repeat_rates = [], [], []

    for img_path in test_files:
        case_id = img_path.stem
        exp_path = EXP_DIR / f"{case_id}.txt"
        if not exp_path.exists():
            print(f"  ⚠️  跳过 {case_id}: 无基准答案")
            continue

        gt = exp_path.read_text(encoding="utf-8").strip()
        t0 = time.time()
        try:
            pred = run_ocr(str(img_path))
        except subprocess.TimeoutExpired:
            pred = ""
            print(f"  ⏰  {case_id}: 超时")
        except Exception as e:
            pred = ""
            print(f"  ❌  {case_id}: 错误 {e}")

        elapsed = time.time() - t0
        cm = char_match_rate(pred, gt)
        cr = content_recall(pred, gt)
        rep = check_repeating(pred)

        char_matches.append(cm)
        content_recalls.append(cr)
        repeat_rates.append(rep)

        status = "PASS" if cr >= 0.95 else "FAIL" if cr < 0.85 else "WARN"
        print(f"  [{status:4s}] {case_id:20s}  "
              f"CharMatch={cm:.1%}  ContentRecall={cr:.1%}  {elapsed:.1f}s")

        results["tests"].append({
            "case": case_id,
            "char_match": round(cm, 4),
            "content_recall": round(cr, 4),
            "repeat_rate": round(rep, 4),
            "time_seconds": round(elapsed, 2),
            "pred_len": len(pred), "gt_len": len(gt),
        })

    avg_cm = sum(char_matches) / len(char_matches) if char_matches else 0
    avg_cr = sum(content_recalls) / len(content_recalls) if content_recalls else 0
    passed = sum(1 for cr in content_recalls if cr >= 0.95)
    total = len(content_recalls)

    results["summary"] = {
        "avg_char_match": round(avg_cm, 4),
        "avg_content_recall": round(avg_cr, 4),
        "passed_95": passed, "total": total,
        "pass_rate_95": round(passed / total, 4) if total else 0,
    }

    print(f"\n{'─'*60}")
    print(f"  平均 CharMatch:      {avg_cm:.2%}")
    print(f"  平均 ContentRecall:  {avg_cr:.2%}")
    print(f"  通过率 (Recall>=95%): {passed}/{total} = "
          f"{passed/total:.0%}" if total else "  N/A")
    print(f"{'─'*60}\n")

    report_name = f"report_{timestamp}.json"
    report_path = RES_DIR / report_name
    report_path.write_text(json.dumps(results, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    print(f"  报告已保存: {report_path}\n")
    return results


def compare_with_previous() -> dict | None:
    reports = sorted(RES_DIR.glob("report_*.json"))
    if len(reports) < 2:
        return None
    prev = json.loads(reports[-2].read_text(encoding="utf-8"))
    curr = json.loads(reports[-1].read_text(encoding="utf-8"))
    diff = {
        "date_from": prev["date"],
        "date_to": curr["date"],
        "content_recall_change": round(
            curr["summary"]["avg_content_recall"]
            - prev["summary"]["avg_content_recall"], 4),
    }
    regressions = []
    for ct in curr["tests"]:
        case_name = ct["case"]
        pt = next((t for t in prev["tests"] if t["case"] == case_name), None)
        if pt and ct.get("content_recall", 0) < pt.get("content_recall", 0) - 0.02:
            regressions.append({
                "case": case_name,
                "prev": pt.get("content_recall", 0),
                "curr": ct.get("content_recall", 0),
                "drop": round(pt.get("content_recall", 0)
                              - ct.get("content_recall", 0), 4),
            })
    diff["regressions"] = regressions
    return diff


if __name__ == "__main__":
    results = run_all_tests()
    diff = compare_with_previous()
    if diff:
        print(f"  与上次对比 ({diff['date_from']}):")
        print(f"    ContentRecall 变化: {diff['content_recall_change']:+.2%}")
        if diff["regressions"]:
            print(f"    退步用例: {len(diff['regressions'])} 个")
            for r in diff["regressions"]:
                print(f"      {r['case']}: {r['prev']:.1%} -> {r['curr']:.1%} "
                      f"(↓{r['drop']:.1%})")
    else:
        print("  (首次运行，无历史对比)")
