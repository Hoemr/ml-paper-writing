#!/usr/bin/env python3
"""Check a local anonymous source bundle or publish a verified PDF and ZIP offline."""

import contextlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import verify_paper
from paper_checks import build, project
from paper_checks.source import Source, sha
from paper_checks.terminology import literal


class Violation(Exception):
    """The proposed submission differs from its source or violates a hard rule."""


def parser():
    cli = verify_paper.parser(release=True)
    cli.description = __doc__
    cli.allow_abbrev = False
    cli.add_argument("--source-zip", type=Path, help="已有候选包。省略时从当前入口的依赖生成")
    cli.add_argument("--check-only", action="store_true", help="仅核包，不做全稿复验或签发")
    cli.add_argument("--trust-tex", action="store_true", help="已核实本地源码可信，允许解包后编译")
    cli.add_argument(
        "--anonymous-checked", action="store_true", help="已人工检查匿名性，包括图像和注释"
    )
    return cli


def manifest(main, config):
    """Only transitive manuscript inputs and referenced local template files."""
    src = Source(main)
    _, issues = src.bibliography()
    issues += src.problems + src.graphics()
    if not src.full or issues:
        raise ValueError("需要完整论文与依赖 " + " / ".join(issues))
    src.styles()
    paths = set(src.inputs)
    names = {}
    for path in paths:
        rel = path.relative_to(src.base)
        if (
            path.resolve() != path
            or any(s.startswith(".") for s in rel.parts)
            or {"verification", "private", "evidence"}.intersection(s.lower() for s in rel.parts)
            or re.search(r"[:\\\x00-\x1f]", str(rel))
            or rel.suffix.lower()
            not in {
                ".tex",
                ".ltx",
                ".bbl",
                ".bib",
                ".cls",
                ".sty",
                ".bst",
                ".pdf",
                ".png",
                ".jpg",
                ".jpeg",
                ".eps",
            }
        ):
            raise Violation(f"包内路径或格式不适用 {rel}")
        names[rel.as_posix()] = path
    if len({s.casefold() for s in names}) != len(names):
        raise Violation("文件名大小写冲突")
    facts = project.read_json(config) if config else {}
    if "release" in facts:
        release = facts["release"]
        files = release["files"]
        if (
            set(release) != {"files"}
            or not isinstance(files, list)
            or not all(isinstance(f, str) and f.strip() for f in files)
        ):
            raise ValueError("release 只支持 files 文件列表")
        locked = {(config.parent / f).resolve() for f in files}
        if len(files) != len(locked) or locked != paths:
            raise Violation(f"release.files 清单与实际依赖不符 {locked ^ paths}")
    exclude = facts.get("exclude", [])
    if not isinstance(exclude, list) or not all(isinstance(t, str) and t.strip() for t in exclude):
        raise ValueError("exclude 必须为禁入词数组")
    return names, exclude


def scan_text(name, text, exclude, personal=False):
    for term in exclude:
        if literal(term).search(text):
            raise Violation(f"{name} 命中禁入项 {term!r}")
    if re.search(r"(?:/Users/|/home/|[A-Za-z]:[\\/]Users[\\/])[^/\s]+", text):
        raise Violation(f"{name} 含个人目录")
    if personal:
        for value in re.findall(r"\\(?:icml)?(?:author|correspondingauthor)\s*\{([^}]*)", text):
            if value.strip() and not re.fullmatch(
                r"(?i)anonymous(?: authors?)?|匿名作者", value.strip()
            ):
                raise Violation(f"{name} 有未匿名的作者字段")
        # ICML replaces the blinded address in the PDF with this placeholder.
        text = text.replace("anon.email@domain.com", "")
        if re.search(r"[\w.+-]+@(?!example\.(?:org|com|net)\b)[\w.-]+\.\w+", text, re.I):
            raise Violation(f"{name} 有非示例邮箱")


def scan_pdf(path, exclude):
    import pymupdf

    with pymupdf.open(path) as pdf:
        if not pdf.is_pdf or pdf.needs_pass or pdf.is_repaired or not len(pdf) or pdf.embfile_count():
            raise Violation(f"{path.name} PDF 异常或含附件")
        author = pdf.metadata.get("author") or ""
        if author and not re.fullmatch(r"(?i)\s*(?:anonymous(?: authors?)?|匿名作者)\s*", author):
            raise Violation(f"{path.name} PDF 作者元数据未匿名")
        scan_text(path.name, str(pdf.metadata) + pdf.get_xml_metadata(), exclude)
        for page in pdf:
            scan_text(f"{path.name} p.{page.number + 1}", page.get_text(), exclude, True)


def prepare(args, archive, work, pdf):
    files, exclude = manifest(args.main, args.project)
    if args.source_zip:
        with zipfile.ZipFile(args.source_zip) as z:
            if z.comment or any(i.comment for i in z.infolist()):
                raise Violation("候选包含额外注释")
            if len(z.namelist()) != len(files) or set(z.namelist()) != files.keys():
                raise Violation(f"候选包有重复、缺失或多余文件 {set(z.namelist()) ^ files.keys()}")
            for info in z.infolist():
                path = files[info.filename]
                if (
                    stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)
                    or info.file_size != path.stat().st_size
                    or z.read(info) != path.read_bytes()
                ):
                    raise Violation(f"候选包与当前论文不一致 {info.filename}")
    # Repack without archive comments, machine-specific metadata or local paths.
    with zipfile.ZipFile(archive, "w") as z:
        for name, path in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name), path.read_bytes(), zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(archive) as z:
        z.extractall(work)
    for name in files:
        scan_text(name, name, exclude)
        path = work / name
        ext = path.suffix.lower()
        if ext == ".pdf":
            scan_pdf(path, exclude)
        elif ext not in {".png", ".jpg", ".jpeg"}:
            scan_text(
                name,
                path.read_text(encoding="utf-8", errors="replace"),
                exclude,
                ext in {".tex", ".ltx"},
            )
    scan_pdf(pdf, exclude)
    return {name: sha(work / name) for name in files}


def compare_pages(left, right):
    import pymupdf

    with pymupdf.open(left) as a, pymupdf.open(right) as b:
        if len(a) != len(b):
            raise Violation("重建 PDF 页数不一致")
        for p, q in zip(a, b):
            if p.get_text() != q.get_text():
                raise Violation(f"重建 PDF 第 {p.number + 1} 页文字不一致")
            if p.rect != q.rect or p.get_pixmap(dpi=144).digest != q.get_pixmap(dpi=144).digest:
                raise Violation(f"重建 PDF 第 {p.number + 1} 页渲染不一致")
        return len(a)


def compile_bundle(work, main, pdf):
    local = work / main.name
    if not re.fullmatch(r"[\w][\w.-]*\.tex", local.name):
        raise ValueError("请使用简单的 .tex 入口文件名")
    env = dict(PATH=os.environ["PATH"], HOME=str(work), openin_any="p", openout_any="p")

    def execute(*cmd):
        result = subprocess.run(
            cmd,
            cwd=work,
            env=env,
            timeout=180,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        if result.returncode:
            raise Violation(
                f"{cmd[0]} 独立编译失败\n" + result.stdout[-900:].decode(errors="replace")
            )

    tex = ("pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", local.name)
    execute(*tex)
    if b"\\bibdata{" in local.with_suffix(".aux").read_bytes():
        execute("bibtex", local.stem)
    execute(*tex)
    execute(*tex)
    if b"Rerun to get cross-references right" in local.with_suffix(".log").read_bytes():
        execute(*tex)
    rebuilt = local.with_suffix(".pdf")
    status, summary, issues = build.check(Source(local), rebuilt, local.with_suffix(".log"), [])
    if status != "pass":
        raise Violation(summary + " / ".join(issues))
    return compare_pages(pdf, rebuilt)


def verify_all(args, audit, main, pdf):
    args.out = audit
    capture = io.StringIO()
    with contextlib.redirect_stdout(capture):
        code = verify_paper.run(args)
    print(capture.getvalue().replace(str(audit / "report.md"), "").rstrip())
    if code:
        return code, None
    report = project.read_json(audit / "report.json")
    rules = report["rules"]
    if (
        report["code"]
        or report["scope"] != "全部默认项"
        or report["file"] != str(main)
        or set(rules) != set(verify_paper.rules(args)[-1])
        or any(r["status"] not in {"pass", "na"} for r in rules.values())
        or rules["build"]["status"] != "pass"
    ):
        raise Violation("本轮全稿复核未通过")
    artifacts = {"pdf": pdf, "log": args.log or pdf.with_suffix(".log")}
    for name, digest in report["inputs"].items():
        path = artifacts.get(name, Path(name.removeprefix("old/")))
        if sha(path) != digest:
            raise Violation(f"复核期间文件发生变化 {path}")
    return 0, report


def run(args):
    if (
        not args.main
        or args.only is not None
        or args.list
        or args.rules != verify_paper.ROOT / "author-preferences.json"
    ):
        raise ValueError("正式入口需要 main.tex 和默认规则，不接受局部检查或清单模式")
    dest = args.out
    if not args.check_only:
        if not args.trust_tex or not dest:
            raise ValueError("正式交付需要 --trust-tex 和 --out 指向新目录")
        if dest.exists() or dest.is_symlink():
            raise ValueError("交付目录已存在，请为新版指定新目录")
        if not args.anonymous_checked:
            print("请复核 PDF 和源文件匿名性，确认后使用 --anonymous-checked。", file=sys.stderr)
            return 3
    main = args.main.resolve()
    pdf = (args.pdf or main.with_suffix(".pdf")).resolve()
    config = main.parent / "verification" / "paper.json"
    if not args.project and config.is_file():
        args.project = config
    records = {
        k: sha(p)
        for k, p in vars(args).items()
        if k in {"review", "project", "source_zip"} and p is not None
    }
    with tempfile.TemporaryDirectory(dir=None if args.check_only else dest.parent) as tmp:
        work, stage = Path(tmp) / "source", Path(tmp) / "release"
        stage.mkdir()
        draft, archive = stage / "paper.pdf", stage / "source.zip"
        shutil.copyfile(pdf, draft)
        hashes = prepare(args, archive, work, draft)
        if args.trust_tex:
            pages = compile_bundle(work, main, draft)
            print(f"独立编译完成，{pages} 页文字与渲染一致。")
        if args.check_only:
            print(f"仅核包，共 {len(hashes)} 个文件。未执行全稿复验，未签发。")
            return 0
        code, report = verify_all(args, Path(tmp) / "audit", main, pdf)
        if code:
            return code
        if (
            report["inputs"]["pdf"] != sha(draft)
            or any(sha(getattr(args, k)) != v for k, v in records.items())
            or hashes != {k: sha(v) for k, v in manifest(main, args.project)[0].items()}
        ):
            raise Violation("检查期间输入发生变化，请重新验证")
        receipt = dict(
            fingerprint=report["fingerprint"],
            kind=args.kind,
            scope=report["scope"],
            records=records,
            rules={key: row["status"] for key, row in report["rules"].items()},
            anonymous_checked=True,
            pages=pages,
            files=hashes,
            finalizer=sha(Path(__file__)),
            outputs={p.name: sha(p) for p in (draft, archive)},
        )
        (stage / "receipt.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        stage.rename(dest)
        print(f"已核验成稿 {dest}")
        return 0


if __name__ == "__main__":
    try:
        sys.exit(run(parser().parse_args()))
    except Violation as error:
        print(f"交付不符合 · {error}", file=sys.stderr)
        sys.exit(1)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RuntimeError,
        ImportError,
        zipfile.BadZipFile,
        subprocess.TimeoutExpired,
    ) as error:
        print(f"交付未完成 · {error}", file=sys.stderr)
        sys.exit(2)
