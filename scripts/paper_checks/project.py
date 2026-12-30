"""Local manuscript-specific facts and evidence. Never execute referenced files."""

import json
import re
from pathlib import Path

from .source import sha

FIELDS = set(
    "terms symbols proofs exclude sources metrics protocols results figure_sources displays release".split()
)


def unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("JSON 重复键 " + key)
        data[key] = value
    return data


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def load(src, explicit, files):
    path = (explicit or src.base / "verification/paper.json").resolve()
    if not explicit and not path.exists():
        return {}
    data = read_json(path)
    if not isinstance(data, dict) or set(data) - FIELDS:
        raise ValueError("paper.json 字段错误，支持 " + ", ".join(sorted(FIELDS)))
    for key, block in data.items():
        if key == "exclude":
            if not isinstance(block, list) or not all(
                isinstance(x, str) and x.strip() for x in block
            ):
                raise ValueError("exclude 应为非空词的列表。")
        elif not isinstance(block, dict) or any(not name.strip() for name in block):
            raise ValueError(f"{key} 需要带标识符的对象。")
        elif key not in ("proofs", "sources", "release") and not all(
            isinstance(row, dict) for row in block.values()
        ):
            raise ValueError(f"{key} 中每项应为对象。")
    files[str(path)] = sha(path)
    for ident, value in data.get("sources", {}).items():
        if (
            not re.fullmatch(r"[A-Za-z0-9_-]+", ident)
            or not isinstance(value, str)
            or not value.strip()
        ):
            raise ValueError(f"sources.{ident} 需有效标识符和文件路径。")
        source = (path.parent / value).resolve()
        if not source.is_file():
            raise ValueError(f"缺少证据 {ident} · {source}")
        files[str(source)] = sha(source)
        data["sources"][ident] = str(source)
    return data


# A reviewer can refer to a real line, PDF page, manuscript label or registered file.
LOCATION = re.compile(
    r"(?P<file>[\w./-]+\.(?:tex|ltx|bib|bbl|csv|tsv|md|txt|log|py|jsonl?))(?::|\s+line\s+)(?P<row>\d+)(?:-(?P<end>\d+))?"
    r"|@(?P<id>[a-zA-Z0-9_-]+):(?P<pos>\d+)"
    r"|#(?P<label>[\w:.-]+)"
    r"|PDF:(?P<page>\d+)",
    re.I | re.ASCII,
)
EMPTY = re.compile(
    r"(?:已看过?|已[复检核]查|已复核|已确认|无误|无问题|略|同上|通过|ok|passed?|done|reviewed|checked|yes|n/?a|x|test)\b",
    re.I,
)


class Locations:
    def __init__(self, src, pdf, project):
        self.pdf = pdf
        self.labels = set(re.findall(r"\\label\s*\{([^{}]+)\}", src.body))
        self.sources = {k: Path(v) for k, v in project.get("sources", {}).items()}
        self.paths = {
            str(p.relative_to(src.base)) if src.base in p.parents else str(p): p for p in src.inputs
        }
        for p in self.sources.values():
            if p.name not in self.paths:
                self.paths[p.name] = p
            elif self.paths[p.name] != p:
                self.paths[p.name] = None
        self.sizes = {}

    def size(self, path):
        if path not in self.sizes:
            if path.suffix.lower() == ".pdf":
                try:
                    import pymupdf

                    with pymupdf.open(path) as doc:
                        size = len(doc)
                except (ImportError, OSError, RuntimeError, ValueError) as exc:
                    raise ValueError(f"不能核对 PDF 页码 {path}") from exc
            else:
                with path.open(encoding="utf-8-sig") as data:
                    size = sum(1 for _ in data)
            self.sizes[path] = size
        return self.sizes[path]

    def validate(self, value, item, external=False):
        if not isinstance(value, str):
            raise ValueError(f"{item} 需文字证据。")
        matches = list(LOCATION.finditer(value))
        reason = re.sub(r"^[\W_]+|[\W_]+$", "", LOCATION.sub("", value))
        if not matches or not reason or EMPTY.fullmatch(reason) or reason.isdigit():
            raise ValueError(f"{item} 缺少可核对的位置和具体判断，如 main.tex:12 及相应依据。")
        if external and not any(m["id"] for m in matches):
            raise ValueError(f"{item} 请用 @资料编号:页码或行号 登记资料、结果或核验记录。")
        for match in matches:
            if match["label"]:
                if match["label"] not in self.labels:
                    raise ValueError(f"{item} 找不到稿件标签 {match[0]}")
                continue
            path = (
                self.pdf
                if match["page"]
                else self.sources.get(match["id"])
                if match["id"]
                else self.paths.get(match["file"])
            )
            if path is None:
                raise ValueError(f"{item} 位置未登记 {match[0]}，请在 sources 登记外部文件。")
            first = int(match["pos"] or match["row"] or match["page"])
            if not 1 <= first <= int(match["end"] or first) <= self.size(path):
                raise ValueError(f"{item} 超出实际页码或行数 {match[0]}")
