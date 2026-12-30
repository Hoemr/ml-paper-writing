"""Read a local LaTeX project without expanding macros or executing TeX."""

import bisect
import hashlib
import re
from pathlib import Path

INCLUDE = re.compile(r"\\(?:input|include)\s*\{([^{}]+)\}")
BIB = re.compile(r"\\(?:bibliography|addbibresource)\s*(?:\[[^]]*\]\s*)?\{([^{}]+)\}")
CITE = re.compile(
    r"\\(?:cite(?:p|t|alp|alt|author|year|num)?|parencite|textcite|autocite|footcite|smartcite|footfullcite)\*?\s*(?:\[[^]]*\]\s*){0,2}\{([^{}]+)\}",
    re.I,
)
SKIP = re.compile(
    r"\\begin\{(comment|verbatim\*?|lstlisting|minted)\}.*?\\end\{\1\}|\\iffalse\b.*?\\fi\b|\\verb\*?([^a-zA-Z\s])(.*?)\2",
    re.S,
)
GRAPHIC = re.compile(r"\\includegraphics\*?\s*(?:\[[^]]*\]\s*)?\{([^{}]+)\}")


STYLES = re.compile(
    r"\\(usepackage|RequirePackage|documentclass|LoadClass|bibliographystyle)\s*"
    r"(?:\[[^]]*\]\s*)?\{([^{}]+)\}"
)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def uncomment(s):
    return re.sub(r"(?<!\\)((?:\\\\)*)%.*", r"\1", s)


class Source:
    def __init__(self, main):
        self.main = Path(main).resolve()
        self.base = self.main.parent
        self.inputs = {}
        self.problems = []
        self.parts, self.starts, self.lines = [], [], []
        self.size = 0
        self.expand(self.main, ())
        self.text = "".join(self.parts)
        marker = re.search(r"\\begin\s*\{document\}", self.text)
        self.full = bool(marker)
        self.begin = marker.end() if marker else 0
        end = self.text.find(r"\end{document}", self.begin)
        self.body = self.text[self.begin : end if end >= 0 else None]
        if self.full and end < 0:
            self.problems.append("缺少文档结束标记。")
        if not re.sub(
            r"\\(?:section|label|title|author|begin|end)\*?\{[^{}]*\}|[\s{}\\]", "", self.body
        ):
            self.problems.append("正文为空或只有标题。")
        if re.search(r"\\(?:includeonly|subfile|import|subimport|input|include)\b", self.text):
            self.problems.append("存在未支持的包含方式，请提供可展开的源码。")
        self.cites = {
            k.strip() for m in CITE.finditer(self.body) for k in m[1].split(",") if k.strip()
        }

    def add(self, chunk, name, n):
        if not chunk:
            return
        self.lines.append((name, n))
        self.starts.append(self.size)
        self.size += len(chunk)
        self.parts.append(chunk)

    def loc(self, offset):
        if not self.starts:
            return self.main.name
        i = max(0, bisect.bisect_right(self.starts, offset) - 1)
        name, n = self.lines[i]
        return f"{name}:{n}"

    def expand(self, path, stack):
        if path in stack:
            self.problems.append(f"循环包含 {path.name}")
            return
        if path.suffix.lower() not in (".tex", ".ltx", ".bbl") or not path.is_file():
            self.problems.append(f"缺少 TeX 输入或不支持的格式 {path}")
            return
        name = str(path.relative_to(self.base)) if self.base in path.parents else str(path)
        self.inputs[path] = sha(path)
        s = SKIP.sub(lambda m: "\n" * m[0].count("\n"), path.read_text(encoding="utf-8-sig"))
        for n, raw in enumerate(s.splitlines(), 1):
            line = uncomment(raw)
            done = r"\end{document}" in line
            if done:
                line = line.split(r"\end{document}")[0] + r"\end{document}"
            if raw.strip() and not line.strip():
                continue
            last = 0
            for m in INCLUDE.finditer(line):
                self.add(line[last : m.start()], name, n)
                value = m[1].strip()
                if "\\" in value or not value:
                    self.problems.append(f"{name}:{n} 无法展开动态路径 {value}")
                else:
                    inc = self.base / value
                    self.expand(
                        (inc if inc.suffix else inc.with_suffix(".tex")).resolve(), stack + (path,)
                    )
                last = m.end()
            if last == 0 or line[last:].strip():
                self.add(line[last:] + "\n", name, n)
            if done:
                break

    def bibliography(self):
        entries, issues = {}, []
        seen = set()
        for m in BIB.finditer(self.text):
            for raw in m[1].split(","):
                path = self.base / raw.strip()
                if not path.suffix:
                    path = path.with_suffix(".bib")
                if path.suffix.lower() != ".bib" or not path.is_file():
                    issues.append(f"缺少书目 {path}")
                    continue
                if path in seen:
                    continue
                seen.add(path)
                self.inputs[path] = sha(path)
                data = path.read_text(encoding="utf-8-sig")
                heads = list(re.finditer(r"(?m)^\s*@(\w+)\s*[{(]\s*([^,{}\s]+)\s*,", data))
                for i, h in enumerate(heads):
                    if h[1].lower() in ("string", "comment", "preamble"):
                        continue
                    if h[2] in entries:
                        issues.append(f"书目键重复 {h[2]}")
                    entries[h[2]] = data[
                        h.start() : heads[i + 1].start() if i + 1 < len(heads) else len(data)
                    ]
        for h in re.finditer(r"\\bibitem(?:\[[^]]*\])?\{([^}]+)\}", self.body):
            entries[h[1]] = ""
        return entries, issues

    def styles(self):
        """Collect local style dependencies for review and release from the same source."""
        todo = [self.text]
        while todo:
            for cmd, names in STYLES.findall(todo.pop()):
                extension = (
                    ".bst"
                    if cmd == "bibliographystyle"
                    else (".cls" if cmd in {"documentclass", "LoadClass"} else ".sty")
                )
                for name in names.split(","):
                    path = self.base / (name.strip() + extension)
                    if path.is_file() and path not in self.inputs:
                        self.inputs[path] = sha(path)
                        todo.append(uncomment(path.read_text(encoding="utf-8")))

    def graphics(self):
        if hasattr(self, "assets"):
            return self.asset_issues
        self.assets = {}
        dirs = [self.base]
        for p in re.findall(r"\\graphicspath\s*\{((?:\s*\{[^{}]+\}\s*)+)\}", self.text):
            dirs += [self.base / x for x in re.findall(r"\{([^{}]+)\}", p)]
        issues = []
        for m in GRAPHIC.finditer(self.body):
            file = m[1].strip()
            candidates = (
                folder / (file + ext)
                for folder in dirs
                for ext in ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps")
            )
            found = next((f for f in candidates if f.is_file()), None)
            if found:
                self.assets[file] = found
                self.inputs[found] = sha(found)
            else:
                issues.append(f"{self.loc(self.begin + m.start())} 图形文件未定位 {file}")
        self.asset_issues = issues
        return issues
