# template-sync: shared
"""Offline checks for project Markdown, skill metadata and searchable case books."""
import json
import os
from pathlib import Path
import posixpath
import re
import stat
from urllib.parse import unquote

from . import lookup, sections

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ".agents/skills/"
LINK = re.compile(r"(?<!\\)\[([^\]]*)\]\((<[^>]+>|[^\s()]+)(?:\s+\"[^\"]*\")?\)")


def _target(source, href):
    path, _, anchor = href.partition("#")
    path = unquote(path.strip("<>")).replace("\\", "/")
    if re.match(r"^(?:https?://|mailto:)", path, re.I):
        return None
    rel = posixpath.normpath(posixpath.join(posixpath.dirname(source), path)) if path else source
    if rel.startswith(("/", "../")) or rel == ".." or ":" in path or "\0" in path:
        raise ValueError("outside project")
    return rel, unquote(anchor)


def links(text):
    """Single-line inline links, excluding code samples."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = None
            continue
        start = re.match(r" {0,3}(\x60{3,}|~{3,})", line)
        if start:
            fence = start[1]
            continue
        line = re.sub(r"(\x60+).*?\1", "", line)
        for label, href in LINK.findall(line):
            yield number, label, href.strip("<>")


def _anchors(text):
    result = set()
    for _, _, title in sections._headings(text.splitlines()):
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        key, index = slug, 0
        while key in result:
            index += 1
            key = f"{slug}-{index}"
        result.add(key)
    return result


def _linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def _exists(rel, directories):
    current = ROOT
    parts = Path(rel).parts
    for index, part in enumerate(parts):
        current /= part
        if current in directories:
            continue
        try:
            if _linked(current):
                raise ValueError("link or junction")
        except (FileNotFoundError, NotADirectoryError):
            return False
        if index < len(parts) - 1:
            directories.add(current)
    return current.is_file() or (not current.suffix and current.is_dir())


class Audit:
    def __init__(self, *, optional_roots=("Saved",), reference_prefix="参考项目"):
        self.optional_roots = optional_roots
        self.reference_prefix = reference_prefix
        self.docs = {}
        self.skills = set()
        self.counts = dict(documents=0, links=0, references=0, skills=0)
        self.issues = []

    def issue(self, code, path, line, detail, *, warning=False):
        self.issues.append(dict(code=code, path=path, line=line, detail=detail,
                                severity="warning" if warning else "error"))

    def _load(self):
        def fail(error):
            raise error

        paths = {"AGENTS.md", lookup.BOOKS["shared"]}
        for folder in ("Docs", ".agents/skills"):
            try:
                if not _exists(folder, set()):
                    raise ValueError("missing directory")
                for root, dirs, files in os.walk(ROOT / folder, onerror=fail):
                    base = Path(root).relative_to(ROOT)
                    for name in sorted(dirs.copy()):
                        if _linked(ROOT / base / name):
                            dirs.remove(name)
                            self.issue("unsafe_directory", (base / name).as_posix(), 1, "link or junction")
                    paths.update((base / f).as_posix() for f in files if f.lower().endswith(".md"))
                    if base.as_posix() == folder == ".agents/skills":
                        paths.update(f"{SKILLS}{d}/SKILL.md" for d in dirs)
            except (ValueError, OSError) as exc:
                self.issue("directory", folder, 1, str(exc))
        for path in sorted(paths):
            try:
                self.docs[path] = sections._document(path)
            except (OSError, ValueError) as exc:
                self.issue("document", path, 1, str(exc))

    def _skill(self, path, text):
        name = path.split("/")[2]
        self.skills.add(name)
        lines = text.splitlines()
        if not lines or lines[0] != "---" or "---" not in lines[1:]:
            self.issue("skill_header", path, 1, "missing front matter")
            return
        end = lines.index("---", 1)
        fields = {}
        for n, line in enumerate(lines[1:end], 2):
            key, sep, value = line.partition(":")
            if not sep or key in fields or key not in ("name", "description"):
                self.issue("skill_field", path, n, key)
            fields[key] = value.strip().strip("\"'").strip()
        if fields.get("name") != name or not re.fullmatch(r"[a-z0-9-]{1,64}", name):
            self.issue("skill_name", path, 1, f"expected {name}")
        description = fields.get("description", "")
        if not 0 < len(description) <= 1024 or re.search(r"[<>]|: | #", description):
            self.issue("skill_description", path, 1, name)
        body = "\n".join(lines[end + 1:])
        if not re.sub(r"<!--.*?-->", "", body, flags=re.S).strip():
            self.issue("skill_body", path, end + 1, name)

    def _book(self, scope, path, text):
        count = 0
        seen = set()
        for line, level, title, body in lookup._parts(text):
            if level == 1 and line == 1:
                continue
            if title in seen:
                self.issue("duplicate_case", path, line, title)
            seen.add(title)
            block = "\n".join(["#" * level + " " + title, *body])
            try:
                entries = lookup._parse_cases(block, scope, path)
                if len(entries) != 1:
                    raise ValueError("expected second-level heading")
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", entries[0]["日期"]):
                    raise ValueError("expected YYYY-MM-DD")
                count += 1
            except ValueError as exc:
                keys = set(re.findall(r"^- (\S+)[ \t]+\S", block, re.M))
                missing = [k for k in lookup.FIELDS if k not in keys]
                reason = "missing " + ", ".join(missing) if missing else str(exc).split(" at ")[0]
                self.issue("case", path, line, f"{title} / {reason}")
        self.counts[scope + "_cases"] = count
        if not seen:
            self.issue("empty_book", path, 1, scope)

    def inspect(self):
        anchors = {p: _anchors(t) for p, t in self.docs.items()}
        directories = set()
        for path, text in self.docs.items():
            if re.fullmatch(r"\.agents/skills/[^/]+/SKILL\.md", path):
                self._skill(path, text)
            for n, label, href in links(text):
                if (self.reference_prefix and path.startswith("Docs/") and
                        label.startswith(self.reference_prefix) and href.startswith("../../")):
                    self.counts["references"] += 1
                    continue
                try:
                    target = _target(path, href)
                    if not target:
                        continue
                    rel, anchor = target
                    self.counts["links"] += 1
                    if rel not in self.docs and not _exists(rel, directories):
                        self.issue("missing_link", path, n, href,
                                   warning=rel.split("/")[0] in self.optional_roots)
                    elif anchor and rel.lower().endswith(".md") and anchor not in anchors.get(rel, ()):
                        self.issue("anchor", path, n, href)
                    if rel.endswith("/SKILL.md") and label.startswith("ue-") and label != rel.split("/")[-2]:
                        self.issue("skill_link", path, n, label + " -> " + href)
                except (ValueError, OSError) as exc:
                    self.issue("link", path, n, f"{href} / {exc}")
        for scope, path in lookup.BOOKS.items():
            if path in self.docs:
                self._book(scope, path, self.docs[path])
        self.counts.update(documents=len(self.docs), skills=len(self.skills))
        return self

    def run(self):
        self._load()
        return self.inspect()

    def report(self):
        errors = sum(i["severity"] == "error" for i in self.issues)
        return dict(passed=not errors, counts=self.counts, errors=errors,
                    warnings=len(self.issues) - errors, issues=self.issues)


def output(audit):
    report = audit.report()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(output(Audit().run()))
