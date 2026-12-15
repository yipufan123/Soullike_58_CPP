# template-sync: shared
"""Project Markdown lookup and explicitly scoped, reviewed troubleshooting notes."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import stat

from . import sections, session

BOOKS = {"shared": ".agents/skills/ue-report-query/references/troubleshooting.md",
         "project": "Docs/排障记录.md"}
FIELDS = ("环境", "现象", "处理", "验证", "依据", "日期")


def _markdown():
    """Only project Docs. Never walk linked directories, generated output or other skills."""
    root = Path(__file__).resolve().parents[3]
    pending = [root / "Docs"]
    while pending:
        path = pending.pop()
        mode = path.lstat()
        if stat.S_ISLNK(mode.st_mode) or getattr(mode, "st_file_attributes", 0) & 0x400:
            continue
        if stat.S_ISDIR(mode.st_mode):
            pending.extend(sorted(path.iterdir(), reverse=True))
        elif stat.S_ISREG(mode.st_mode) and path.suffix.lower() == ".md":
            rel = path.relative_to(root).as_posix()
            if rel.casefold() != BOOKS["project"].casefold():
                yield rel


def _norm(value):
    return re.sub(r"[\s_\-]+", "", value.casefold())


def _terms(query):
    terms = list(dict.fromkeys(filter(None, map(_norm, query.split()))))
    if not terms:
        raise ValueError("Provide a search term")
    return terms


def _parts(text):
    lines = text.splitlines()
    heads = list(sections._headings(lines))
    for j, (start, level, title) in enumerate(heads):
        stop = heads[j + 1][0] if j + 1 < len(heads) else len(lines)
        yield start + 1, level, title, lines[start + 1:stop]


def _parse_cases(text, scope, path):
    entries = []
    for line, level, title, body in _parts(text):
        if level == 1:
            continue
        row = {}
        for raw in body:
            if not raw.strip():
                continue
            item = re.fullmatch(r"- (\S+)\s+(.+)", raw.strip())
            if not item or item[1] in row:
                raise ValueError(f"Invalid case field at {path} heading line {line}")
            row[item[1]] = item[2]
        if level != 2 or set(row) != set(FIELDS) or not title:
            raise ValueError(f"Incomplete case at {path} heading line {line}")
        date.fromisoformat(row["日期"])
        entries.append(dict(scope=scope, title=title, path=path, line=line, **row))
    return entries


def records(scope="all"):
    """Yield reviewed local and shared notes without loading runtime reports."""
    if scope not in (*BOOKS, "all"):
        raise ValueError("Expected shared, project or all")
    for origin, path in BOOKS.items():
        if scope not in ("all", origin):
            continue
        try:
            text = sections._document(path)
        except FileNotFoundError:
            if origin == "project":
                continue
            raise
        yield from _parse_cases(text, origin, path)


def cases(query, *, scope="all", offset=0, limit=3, meter=None):
    """Shared evidence is read only from the skill. Local evidence stays in the project."""
    terms = _terms(query)
    matches = []
    for row in records(scope):
        title = _norm(row["title"])
        body = _norm(" ".join(row[key] for key in FIELDS))
        if all(t in title or t in body for t in terms):
            matches.append((sum(t in title for t in terms), row))
    matches.sort(key=lambda item: (-item[0], item[1]["title"], item[1]["scope"]))
    return session.page("cases", [row for _, row in matches], offset=offset, limit=limit, meter=meter)


class Docs:
    """Reuse parsed sections in memory. Content checks also catch same-size edits."""
    def __init__(self):
        self._files = {}
        self.rebuilt = 0

    def _refresh(self):
        files = {}
        self.rebuilt = 0
        for path in _markdown():
            text = sections._document(path)
            digest = session._hash(text.encode())
            old = self._files.get(path)
            if old and old[0] == digest:
                files[path] = old
                continue
            self.rebuilt += 1
            rows = []
            for line, _, title, body in _parts(text):
                rows.append((line, title, _norm(title), [_norm(s) for s in body]))
            files[path] = (digest, rows)
        self._files = files

    def find(self, query, *, offset=0, limit=5, meter=None):
        terms = _terms(query)
        self._refresh()
        matches = []
        for path, (_, rows) in self._files.items():
            name = _norm(Path(path).stem)
            for line, title, head, body in rows:
                weight = 0
                first = None
                for term in terms:
                    if term in head:
                        weight += 10 if term == head else 6
                    elif term in name:
                        weight += 2
                    else:
                        hit = next((i for i, s in enumerate(body, line + 1) if term in s), None)
                        if hit is None:
                            break
                        first = min(first, hit) if first else hit
                        weight += 1
                else:
                    row = dict(path=path, line=line, title=title)
                    if first:
                        row["match_line"] = first
                    matches.append((-weight, path, line, row))
        return session.page("docs", [r[-1] for r in sorted(matches)], offset=offset, limit=limit, meter=meter)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["docs", "cases"])
    parser.add_argument("query", nargs="+")
    parser.add_argument("--scope", choices=["shared", "project", "all"])
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()
    meter = session.Session() if args.stats else None
    kw = dict(offset=args.offset, meter=meter)
    if args.limit is not None:
        kw["limit"] = args.limit
    query = " ".join(args.query)
    try:
        if args.mode == "cases":
            output = cases(query, scope=args.scope or "all", **kw)
        else:
            if args.scope:
                parser.error("Use --scope only with cases")
            output = Docs().find(query, **kw)
        if meter:
            output["stats"] = meter.summary()
        print(session._json(output))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
