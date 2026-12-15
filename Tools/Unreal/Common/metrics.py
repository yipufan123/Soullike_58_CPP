# template-sync: shared
"""Compare whole-job duration and diagnostic payload sizes without counting native windows twice."""
import argparse
import json
from math import isfinite
from pathlib import Path
import subprocess

from . import diagnostics


def _compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def o200k(texts):
    """Optional local js-tiktoken adapter. No package installation or network calls."""
    code = """
const enc = require('js-tiktoken').getEncoding('o200k_base');
const texts = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(texts.map(s => enc.encode(s, [], []).length)));
"""
    result = subprocess.run(["node", "-e", code], input=_compact(texts).encode("utf-8"),
                            capture_output=True, check=True, timeout=90)
    return json.loads(result.stdout)


def _sizes(full, returned):
    return dict(full=full, returned=returned, saved=full - returned,
                saved_percent=round((full - returned) * 100 / full, 2) if full else None)


def _read(folder, native, sid):
    captured = {}
    brief = diagnostics._read(sid, folder, native_dir=native, captured=captured)
    path = folder / (sid + ".json")
    summary = captured.get(path)
    windows = (summary or {}).get("segments") or []
    if sid.startswith("job-") != bool(windows):
        raise ValueError("Expected a whole-job summary")
    if windows and (sid != "job-" + windows[0] or len(set(windows)) != len(windows)):
        raise ValueError("Invalid or repeated window")
    reports = [summary] if summary else []
    for part in windows or [sid]:
        if not isinstance(part, str) or not part.isascii() or not part.replace("-", "").replace("_", "").isalnum():
            raise ValueError("Invalid native ID")
        target = native / (part + ".json")
        item = captured[target] if target in captured else json.loads(target.read_bytes())
        if item.get("id") != part:
            raise ValueError("Mismatched native ID")
        reports.append(item)
    elapsed = brief.get("durationMs")
    if type(elapsed) not in (int, float) or not isfinite(elapsed) or elapsed < 0:
        elapsed = None
    row = dict(scenario=sid, name=brief.get("name"), mode="segmented" if windows else "fixed",
               verdict=brief["verdict"], reasons=brief["reasons"], durationMs=elapsed,
               windows=len(windows) or 1)
    if windows:
        row.update(advances=brief.get("advances"), scheduled=brief.get("scheduled"))
    else:
        row["scheduled"] = sum(s.get("action") == "wait" for s in item.get("steps", []))
    return row, set(windows or [sid]), (_compact(reports), _compact(brief))


def report(folder, ids, *, native_dir=None, counter=None, encoding=None, session=None):
    """Account raw report arrays versus one compact diagnostic per job. Does not grant acceptance."""
    if not isinstance(ids, (list, tuple)) or not ids or not all(isinstance(s, str) for s in ids):
        raise ValueError("Supply a nonempty list of whole-job IDs")
    if counter is not None and (not isinstance(encoding, str) or not encoding.strip()):
        raise ValueError("Identify the local encoding")
    folder = Path(folder)
    native = Path(native_dir) if native_dir is not None else folder.parent / "VibeUE" / "Scenarios"
    rows, texts, claimed = [], [], set()
    for sid in dict.fromkeys(ids):
        row, parts, pair = _read(folder, native, sid)
        if parts & claimed:
            raise ValueError("Do not mix an overall job and its native windows")
        claimed.update(parts)
        rows.append(row)
        texts.extend(pair)
    totals = dict(jobs=len(rows), duplicate_ids=len(ids) - len(rows), windows=len(claimed))
    durations = [r["durationMs"] for r in rows]
    totals["sum_duration_ms"] = round(sum(durations), 2) if None not in durations else None
    totals["unverified"] = sum(r["verdict"] != "passed" for r in rows)
    measures = {"bytes": [len(s.encode("utf-8")) for s in texts]}
    if counter is not None:
        lengths = list(counter(texts))
        if len(lengths) != len(texts) or any(type(n) is not int or n < 0 for n in lengths):
            raise ValueError("Invalid token counts")
        measures["tokens"] = lengths
    for unit, values in measures.items():
        for i, row in enumerate(rows):
            row[unit] = _sizes(*values[2*i:2*i+2])
        totals[unit] = _sizes(sum(values[::2]), sum(values[1::2]))
    result = dict(totals=totals, jobs=rows, encoding=encoding if counter is not None else None)
    if session is not None:
        # Session reuse and pagination can overlap the same task. Never add them to PIE savings.
        result["session"] = session.summary()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("ids", nargs="+")
    parser.add_argument("--native-dir", type=Path)
    parser.add_argument("--o200k", action="store_true", help="Use already installed Node and js-tiktoken")
    args = parser.parse_args()
    try:
        result = report(args.folder, args.ids, native_dir=args.native_dir,
                        counter=o200k if args.o200k else None, encoding="o200k_base")
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    print(_compact(result))
    raise SystemExit(1 if result["totals"]["unverified"] else 0)
