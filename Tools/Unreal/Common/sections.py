# template-sync: shared
"""Read a Markdown outline or one exact heading and its subsections from the project."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat


def _document(path):
    root = Path(__file__).resolve().parents[3]
    rel = Path(path)
    if (rel.anchor or ".." in rel.parts or ":" in str(rel) or rel.suffix.lower() != ".md"
            or not (rel.as_posix() == "AGENTS.md" or rel.parts[0] == "Docs"
                    or rel.parts[:2] == (".agents", "skills"))):
        raise ValueError("Use a relative Markdown path under Docs or .agents/skills, or AGENTS.md")
    target = root
    for part in rel.parts:
        target /= part
        mode = target.lstat()
        if stat.S_ISLNK(mode.st_mode) or getattr(mode, "st_file_attributes", 0) & 0x400:
            raise ValueError("Links and junctions are not supported")
    if not target.resolve().is_relative_to(root) or not target.is_file():
        raise ValueError("Invalid project document")
    return target.read_text(encoding="utf-8-sig")


def _headings(lines):
    fence = None
    for i, line in enumerate(lines):
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = None
            continue
        start = re.match(r" {0,3}(\x60{3,}|~{3,})", line)
        if start:
            fence = start[1]
            continue
        match = re.match(r" {0,3}(#{1,6})[ \t]+(.+)", line)
        if match:
            yield i, len(match[1]), re.sub(r"\s+#+\s*$", "", match[2]).strip()


def select(text, *, title=None, line=None, match=None, offset=0, limit=3200):
    """Offsets are characters within the selected section or outline, never bytes."""
    if not (0 <= offset and 1 <= limit <= 12000):
        raise ValueError("Use a nonnegative offset and a limit from 1 to 12000")
    lines = text.splitlines(keepends=True)
    headings = list(_headings(lines))
    if title is None and line is None:
        entries = [f"{i + 1} {'#' * depth} {name}\n" for i, depth, name in headings
                   if not match or match.casefold() in name.casefold()]
        body = "".join(entries)
        label = f"headings={len(entries)}"
    else:
        if match is not None:
            raise ValueError("Use match for the outline only")
        found = [(i, d) for i, d, name in headings
                 if (title is None or name == title) and (line is None or i + 1 == line)]
        if len(found) != 1:
            raise ValueError(f"Expected one heading, found {len(found)}. Check the outline or use --line")
        start, depth = found[0]
        end = next((i for i, d, _ in headings if i > start and d <= depth), len(lines))
        body = "".join(lines[start:end])
        label = f"lines={start + 1}-{end}"
    if offset > len(body):
        raise ValueError("Offset outside selection")
    end = offset + limit
    next_page = f" next={end}" if end < len(body) else ""
    return f"{label} offset={offset}{next_page}\n" + body[offset:end]


def stamp(path, text, options):
    """Bind a conditional read to this project, exact query, reader and document content."""
    key = [str(Path(__file__).resolve()), str(path), options, text, 1]
    return hashlib.sha256(json.dumps(key, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:32]


def read(path, *, known=None, show_stamp=False, **options):
    text = _document(path)
    if known is None and not show_stamp:
        return select(text, **options)
    current = stamp(path, text, options)
    if known == current:
        return "unchanged\n"
    return f"stamp={current} " + select(text, **options)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--match", help="Filter heading names by substring")
    parser.add_argument("--title", help="Exact heading text")
    parser.add_argument("--line", type=int, help="One-based heading line to disambiguate duplicates")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=3200)
    parser.add_argument("--stamp", dest="show_stamp", action="store_true",
                        help="Show a project and query specific fingerprint")
    parser.add_argument("--known", help="Return only unchanged when the fingerprint matches")
    args = vars(parser.parse_args())
    path = args.pop("path")
    try:
        print(path, read(path, **args), end="")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
