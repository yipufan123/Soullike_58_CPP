# template-sync: shared
"""Offline PIE evidence. Do not treat a native window, cancellation or unverified cleanup as a pass."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import time

from . import lookup


def advance(job):
    """Keep a short history of transitions, with no result payloads or retained editor objects."""
    state = _short(job.suite.state, 64)
    if not job.recent or job.recent[-1] != state:
        job.recent = job.recent[-4:] + [state]
    try:
        job.suite.advance()
    except Exception:
        capture_failure(job)
        raise


def capture_failure(job):
    """Optional, read-only suite probe before teardown. Never replace the original failure."""
    if job.incident is not None:
        return
    job.incident = dict(recent=job.recent.copy())
    try:
        probe = getattr(job.suite, "failure_probe", None)
        if probe is None:
            return
        fields = probe()
        if not isinstance(fields, dict) or len(fields) > 16 or any(
                not isinstance(k, str) or not k.isidentifier() or len(k) > 48
                or type(v) not in (int, float, bool) for k, v in fields.items()):
            raise ValueError("Use at most 16 numeric or boolean observations")
        encoded = json.dumps(fields, allow_nan=False)
        if len(encoded) > 2048:
            raise ValueError("Oversized observations")
        job.incident["observations"] = json.loads(encoded)
    except Exception as exc:
        job.incident["probe_error"] = type(exc).__name__


def _short(text, size=200):
    return " ".join(str(text).split())[:size]


def _error(text, step):
    text = str(text or step.get("actual") or step.get("error") or "No error detail").strip()
    lines = text.splitlines()
    frames = []
    for line in lines:
        m = re.search(r'File "([^"]+)", line (\d+), in (.+)', line)
        if m:
            name = m[1].replace("\\", "/").split("/")[-1]
            frames.append(f"{name}:{m[2]} {_short(m[3], 60)}")
    message = re.sub(r"0x[A-Fa-f0-9]+", "<addr>", lines[-1] if lines else "Unknown error")
    signature = re.sub(r"\b\d+(\.\d+)?\b", "#", message.casefold())
    location = re.sub(r":\d+ ", " ", frames[-1]) if frames else str(step.get("action", ""))
    key = hashlib.sha256((signature + "|" + location).encode("utf8")).hexdigest()[:16]
    error = dict(message=_short(message, 280), frames=frames[-2:], fingerprint=key)
    for field in ("index", "action", "expected", "actual"):
        if field in step and not (field == "actual" and "Traceback" in str(step[field])):
            error[field] = _short(step[field], 100) if field != "index" else step[field]
    return error


def _words(text):
    text = text.casefold()
    words = set(re.findall(r"[a-z][a-z0-9_]{3,}", text))
    for part in re.findall(r"[\u4e00-\u9fff]+", text):
        words.update(part[i:i+2] for i in range(len(part) - 1))
    return words.difference({"assertionerror", "runtimeerror", "exception", "true", "false", "none",
                             "python", "object", "failed", "error", "line", "attribute", "traceback"})


def _cases(error, query):
    # Same file can implement unrelated checks. Only consider the innermost callable.
    fn = (error.get("frames") or [""])[-1].partition(" ")[2]
    terms = _words(error["message"] + " " + query + " " + fn) - {"advance", "check", "inspect"}
    hits = []
    for row in lookup.records():
        match = terms & _words(row["title"] + " " + row["现象"])
        if len(match) >= 2 or any(len(t) >= 6 for t in match):
            hits.append((len(match), row))
    hits.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    return [dict(case=r["title"], source=r["path"], line=r["line"], scope=r["scope"],
                 suggestion=_short(r["处理"], 140)) for _, r in hits[:2]]


def _similar(folder, current, error):
    """Inspect at most 60 recent sibling summaries, never infer a fix from a later pass."""
    found = []
    order = current.removeprefix("job-")
    prior = sorted((p for p in folder.glob("*.json")
                    if re.fullmatch(r"(job-)?\d{8}T\d{6}Z-[a-zA-Z0-9]+", p.stem)
                    and p.stem.removeprefix("job-") < order),
                   key=lambda p: p.stem.removeprefix("job-"), reverse=True)
    for path in prior[:60]:
        try:
            if path.is_symlink() or path.stat().st_size > 2_000_000:
                continue
            old = json.loads(path.read_bytes())
            if (not isinstance(old, dict) or old.get("scenario") != path.stem
                    or old.get("status") != "failed" or not old.get("error")):
                continue
            previous = _error(old["error"], old.get("failure") or {})
            if error["fingerprint"] == previous["fingerprint"]:
                found.append(path.stem)
                if len(found) == 3:
                    break
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    return found


def log_issues(native):
    """Expose a small sample of explicit engine errors without echoing the full log."""
    lines = str(native.get("logDelta", "")).splitlines()
    return [_short(line, 160) for line in lines
            if re.search(r"(?:\bPIE|\bLog\w+|\bEnsureFailed):\s*(?:Error|Fatal):", line)][:2]


def collect_project_log(data, folder, native=None, *, native_dir=None, _windows=None):
    """Preserve error samples when the native delta is empty or clipped.

    Use the entire UTC job interval, including gaps between segmented windows.
    Never overwrite native files or infer success from an unreadable log.
    """
    if data.get("project_log") or data.get("status") != "passed":
        return
    saved = Path(folder).parent
    parts = data.get("segments")
    try:
        first = last = native
        if parts:
            def window(sid):
                if not re.fullmatch(r"[a-zA-Z0-9_-]{1,96}", sid):
                    raise ValueError("Invalid window ID")
                directory = Path(native_dir) if native_dir else saved / "VibeUE" / "Scenarios"
                path = directory / (sid + ".json")
                record = _windows[sid] if _windows is not None else json.loads(path.read_bytes())
                if record.get("id") != sid:
                    raise ValueError("Mismatched window")
                return record
            first, last = window(parts[0]), window(parts[-1])
        if not first or ("logDelta" not in first and "startedAtIso" not in first):
            return  # legacy records without native log metadata
        delta = first.get("logDelta") or ""
        if not parts and delta.strip() and len(delta) < 50000:
            return
        def stamp(value):
            return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ").strftime("[%Y.%m.%d-%H.%M.%S:%f")[:-3] + "]"
        start, end = stamp(first["startedAtIso"]), stamp(last["finishedAtIso"])
        if end < start:
            raise ValueError("Reversed interval")
        project, = saved.parent.glob("*.uproject")
        logs = saved / "Logs"
        files = [logs / (project.stem + ".log"), *sorted(logs.glob(project.stem + "-backup-*.log"), reverse=True)]
        for path in files:
            if not path.is_file() or path.is_symlink():
                continue
            count, errors = 0, []
            with path.open("rb") as stream:
                for raw in stream:
                    if not raw.startswith(b"[") or raw[24:25] != b"]":
                        continue
                    when = raw[:25].decode("ascii", "replace")
                    if start <= when <= end:
                        count += 1
                        if len(errors) < 2 and (b"Error:" in raw or b"Fatal:" in raw):
                            errors.extend(log_issues({"logDelta": raw.decode("utf-8", "replace")}))
            if count:
                data["project_log"] = dict(file=path.name, start=start, end=end, lines=count, errors=errors[:2])
                return
    except (OSError, ValueError, KeyError, TypeError):
        pass
    data["project_log"] = dict(lines=0, errors=[])


def summarize(data, native=None, *, folder=None, query=""):
    """For fixed runs combine the suite summary and the native report, matching by exact ID."""
    sid = data["scenario"]
    if native is not None and native.get("id") != sid:
        raise ValueError("Scenario ID mismatch")
    status = data["status"]
    reasons = []
    if folder is not None and native:
        data = data.copy()
        collect_project_log(data, folder, native)
    captured = data.get("project_log")
    if captured is not None and not captured.get("lines"):
        reasons.append("missing_project_log")
    logs = data.get("log_issues") or log_issues(native or {}) or (captured or {}).get("errors")
    if logs:
        reasons.append("log_review")
    failed = status in ("cancelled", "failed") or bool(data.get("error"))
    step = data.get("failure") or {}
    if data.get("segments"):
        parts = data["segments"]
        if not (len(parts) >= 2 and len(set(parts)) == len(parts) and sid == "job-" + parts[0]
                and data.get("confirmed") is True and 0 < data.get("advances", 0) <= data.get("scheduled", 0)):
            reasons.append("final_assertion")
    elif native is None:
        reasons.append("missing_native")
    else:
        rows = native.get("steps", [])
        step = next((s for s in rows if s.get("status") == "failed"), {})
        failed |= bool(step or native.get("status") in ("cancelled", "failed") or native.get("error"))
        if (native.get("status") != status or native.get("passed") is not True
                or native.get("teardownSucceeded") is not True):
            reasons.append("native_status")
        if not rows or any(s.get("index") != i or s.get("status") != "passed" for i, s in enumerate(rows)):
            reasons.append("steps")
        if any(c.get("success") is not True for c in native.get("compileResults", [])):
            failed = True
            reasons.append("compile")
    if status != "passed":
        reasons.append("status")
    if data.get("teardown") is not True:
        reasons.append("teardown")
        failed |= data.get("teardown") is False
    restored = None
    if isinstance(data.get("previous"), bool) and isinstance(data.get("throttling"), bool):
        restored = data["previous"] is data["throttling"]
    if restored is not True:
        reasons.append("throttle_restore")
        failed |= isinstance(data.get("previous"), bool) and data.get("throttling") is not None
    if not data.get("state") or "results" not in data:
        reasons.append("suite_evidence")
    if step or failed:
        reasons.append("failure")
        failed = True
    result = dict(scenario=sid, status=status, state=data.get("state"), teardown=data.get("teardown"),
                  restored=restored,
                  verdict="failed" if failed else "review" if reasons else "passed", reasons=reasons)
    name = (native or {}).get("name") or data.get("name")
    if name:
        result["name"] = name
    if data.get("retry", {}).get("failures"):
        result["retry"] = data["retry"]
    if logs:
        result["log_issues"] = logs[:2]
    for key in ("durationMs", "advances", "scheduled"):
        if key in data or key in (native or {}):
            result[key] = data.get(key, (native or {}).get(key))
    if failed:
        actual = str(step.get("actual", ""))
        trace = actual if "Traceback" in actual else ""
        error = _error(data.get("error") or trace or (native or {}).get("error"), step)
        result["error"] = error
        if status != "cancelled":
            if data.get("incident"):
                result["incident"] = data["incident"]
            if folder is not None:
                result["similar"] = _similar(Path(folder), sid, error)
            try:
                result["case_hints"] = _cases(error, query)
            except (ValueError, OSError) as exc:
                result["lookup_warning"] = _short(exc)
    return result


def read(scenario_id, folder, *, native_dir=None, query=""):
    """Load one known ID. Missing or corrupt reports never constitute successful evidence."""
    return _read(scenario_id, folder, native_dir=native_dir, query=query)


def _read(scenario_id, folder, *, native_dir=None, query="", captured=None):
    # Metrics can consume the same parsed documents within this call only.
    def load(path):
        row = json.loads(path.read_bytes())
        if captured is not None:
            captured[path] = row
        return row

    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,96}", scenario_id):
        raise ValueError("Invalid scenario ID")
    folder = Path(folder)
    directory = Path(native_dir) if native_dir else folder.parent / "VibeUE" / "Scenarios"
    summary_path = folder / (scenario_id + ".json")
    if not summary_path.is_file() and not scenario_id.startswith("job-"):
        native = load(directory / (scenario_id + ".json"))
        data = dict(scenario=scenario_id, status=native["status"], teardown=native.get("teardownSucceeded"))
        return summarize(data, native, folder=folder, query=query)
    data = load(summary_path)
    if data.get("scenario") != scenario_id:
        raise ValueError("Summary ID mismatch")
    native = None
    if not data.get("segments"):
        path = directory / (scenario_id + ".json")
        if path.is_file():
            native = load(path)
    brief = summarize(data, native, folder=folder, query=query)
    if brief["verdict"] != "failed" and data.get("segments"):
        total = 0
        boundaries = {}
        for index, part in enumerate(data["segments"]):
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,96}", part):
                raise ValueError("Invalid window ID")
            path = directory / (part + ".json")
            if not path.is_file():
                brief.update(verdict="review", reasons=["missing_window"])
                return brief
            window = load(path)
            if index in (0, len(data["segments"]) - 1):
                boundaries[part] = window
            logs = log_issues(window)
            if logs:
                brief.update(verdict="review", reasons=["log_review"], log_issues=logs)
            rows = window.get("steps", [])
            actions = [s.get("action") for s in rows]
            if index == len(data["segments"]) - 1:
                expected = ["python_assert"]
            else:
                pairs = actions.count("wait")
                if not pairs:
                    raise ValueError("Empty native window")
                total += pairs
                expected = (["start_pie", "wait_for_pie"] if index == 0 else []) + ["python_assert", "wait"] * pairs
            if (window.get("id") != part or window.get("status") != "passed"
                    or (data.get("name") and window.get("name") != f"{data['name']} [{index + 1}]")
                    or any(c.get("success") is not True for c in window.get("compileResults", []))
                    or window.get("passed") is not True or window.get("teardownSucceeded") is not True
                    or actions != expected or any(s.get("index") != i or s.get("status") != "passed"
                                                 for i, s in enumerate(rows))):
                brief.update(verdict="failed", reasons=["window_mismatch"])
                return brief
        if total != data["scheduled"]:
            brief.update(verdict="failed", reasons=["window_count"])
        elif brief["verdict"] == "passed" and not data.get("project_log"):
            data = data.copy()
            collect_project_log(data, folder, native_dir=directory, _windows=boundaries)
            brief = summarize(data, folder=folder, query=query)
    return brief


def acceptance(plan, evidence):
    """Require explicit named obligations. Omitted evidence or unresolved review prevents a pass."""
    if not isinstance(plan, dict) or not plan or not isinstance(evidence, dict):
        raise ValueError("Supply a nonempty plan and evidence keyed by check name")
    if set(evidence) - set(plan):
        raise ValueError("Evidence is outside the declared plan")
    failures, review = {}, {}
    for key, kind in plan.items():
        if not key or kind not in ("graph", "check", "scenario", "manual"):
            raise ValueError("Unknown requirement")
        item = evidence.get(key)
        if not isinstance(item, dict) or not item:
            review[key] = "missing"
            continue
        if kind == "scenario":
            if item.get("verdict") == "failed" or item.get("status") in ("failed", "cancelled"):
                failures[key] = item.get("reasons") or "failed"
            elif not (item.get("scenario") == key and item.get("verdict") == "passed"
                      and item.get("status") == "passed" and item.get("teardown") is True
                      and item.get("restored") is True and item.get("reasons") == []):
                review[key] = "scenario evidence"
            continue
        if item.get("passed") is False or any(item.get(k) for k in
                ("compile_issues", "errors", "failure", "failed", "differences")):
            failures[key] = "failed"
        elif (item.get("passed") is not True or item.get("requires_review") or item.get("incomplete")
              or item.get("review") or item.get("issues") or item.get("baseline") is False):
            review[key] = "unfinished"
        elif kind == "graph" and not (item.get("report") and item.get("comparison")
                                     and item.get("checked") and item.get("requires_review") is False):
            review[key] = "baseline or comparison"
        elif kind == "check" and not any(name in item for name in
                                         ("issues", "checked", "failed", "differences")):
            review[key] = "missing check details"
        elif kind == "manual" and not str(item.get("evidence") or "").strip():
            review[key] = "missing observation"
    return dict(verdict="failed" if failures else "review" if review else "passed",
                passed=not failures and not review, failures=failures, review=review, required=len(plan))


def wait_for_summary(scenario_id, folder, seconds):
    """External CLI only. Wait for the driver's atomic summary, never poll UE's game thread."""
    import sys
    if "unreal" in sys.modules:
        raise RuntimeError("Do not block the editor")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,96}", scenario_id) or type(seconds) is not int or not 1 <= seconds <= 600:
        raise ValueError("Supply a whole job ID and 1 to 600 seconds")
    path = Path(folder) / (scenario_id + ".json")
    end = time.monotonic() + seconds
    while not path.is_file():
        remaining = end - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(0.5, remaining))
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario_id")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--query", default="")
    parser.add_argument("--wait", type=int, help="Wait outside UE for a local job summary (seconds)")
    args = parser.parse_args()
    try:
        if args.wait is not None and not wait_for_summary(args.scenario_id, args.folder, args.wait):
            print(json.dumps(dict(scenario=args.scenario_id, verdict="review", reasons=["summary_pending"])))
            raise SystemExit(1)
        brief = read(args.scenario_id, args.folder, query=args.query)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(brief, ensure_ascii=False, separators=(",", ":")))
    raise SystemExit(0 if brief["verdict"] == "passed" else 1)
