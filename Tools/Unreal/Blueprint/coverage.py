# template-sync: shared
"""Risk and coverage for a declared change set. Route matches do not prove runtime behavior."""
from ..Validation.connections import need

LEVELS = ("low", "medium", "high")


def _keys(values, label):
    need(isinstance(values, (tuple, list, set, frozenset)) and
         all(isinstance(v, str) and v.strip() for v in values), label)
    return set(values)


def assess(plan, catalog, *, critical=(), risks=(), behaviors=(), tests=None, unavailable=()):
    """Apply project policy without removing any checks. Unknown behavior requires separate evidence."""
    known = _keys(catalog, "Supply a scenario catalog")
    need(known and len(known) == len(catalog), "Expected distinct scenario keys")
    wanted = set(plan["suites"])
    need(wanted <= known, "Unknown selected suite")
    high = {"critical:" + key for key in _keys(critical, "Expected critical packages") & set(plan["via"])}
    high.update("risk:" + k for k in _keys(risks, "Expected cross-cutting risk flags"))
    gaps = set(plan["fallback"])
    unavailable = _keys(unavailable, "Expected missing suite keys")
    tests = tests or {}
    for behavior in sorted(_keys(behaviors, "Expected behavior keys")):
        keys = _keys(tests.get(behavior, ()), "Expected test mapping")
        if not keys or not keys <= known:
            gaps.add("untested:" + behavior)
        wanted.update(keys & known)
    if len(plan["via"]) >= 4:
        high.add("wide_impact")
    if gaps or high or wanted & unavailable:
        wanted = known
    gaps.update("unavailable:" + k for k in wanted & unavailable)
    reasons = high | gaps
    if reasons:
        level = "high"
    else:
        if any(plan["changes"].values()):
            reasons.add("graph_change")
        if len(plan["via"]) > 1:
            reasons.add("multiple_packages")
        if len(wanted) > 2:
            reasons.add("multiple_suites")
        level = "medium" if reasons else "low"
    selected = [s for s in catalog if s in wanted]
    checks = plan["checks"].copy()
    if level == "high":
        checks["coverage"] = "manual"
    for gap in gaps:
        if gap.startswith(("unmapped:", "untested:", "missing_graph:")):
            checks["gap:" + gap] = "manual"
    risk = dict(level=level, reasons=sorted(reasons) or ["local_scope"], reuse=level != "high")
    return dict(plan, risk=risk, gaps=sorted(gaps), suites=selected, checks=checks,
                required_suites=selected.copy())


def combine(plans, suites):
    """Retain the highest risk and every unresolved gap on either side of an edit."""
    levels = [p["risk"]["level"] for p in plans if "risk" in p]
    if not levels:
        return {}
    level = max(levels, key=LEVELS.index)
    reasons = sorted({r for p in plans for r in p.get("risk", {}).get("reasons", ())})
    gaps = sorted({g for p in plans for g in p.get("gaps", ())})
    required = list(dict.fromkeys(suites + [s for p in plans for s in p.get("required_suites", ())]))
    return dict(risk=dict(level=level, reasons=reasons, reuse=level != "high"),
                gaps=gaps, required_suites=required)


def audit(plan, jobs, checks, verdict=None):
    """Report missing obligations before running, or verified evidence after acceptance."""
    required = set(plan.get("required_suites", ())) | set(plan["suites"])
    missing = sorted(s for s in required if not jobs.get(s))
    missing_checks = sorted(k for k in plan["checks"] if not checks.get(k))
    gaps = list(plan.get("gaps", ()))
    result = dict(risk=plan.get("risk"), gaps=gaps, required=len(required),
                  missing_suites=missing, missing_checks=missing_checks, verified=None)
    if verdict is not None:
        invalid = set(verdict["review"]) | set(verdict["failures"])
        passed = sorted(s for s in required if jobs.get(s) and jobs[s] not in invalid)
        result.update(verified=passed, unverified=sorted(required - set(passed)),
                      complete=bool(verdict["passed"] and not gaps and not missing and not missing_checks))
    return result
