#!/usr/bin/env python3
"""把外部 GitHub 仓库加入本仓库镜像（见同目录 SKILL.md）。"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ENCODE = str.maketrans({"%": "%25", ":": "%3A", "*": "%2A", "?": "%3F",
                        '"': "%22", "<": "%3C", ">": "%3E", "|": "%7C"})
NOTICE_RE = re.compile(r"即将删库|即将删除|即将下架|will be deleted|will be removed|"
                       r"being taken down|going away|仓库(将被|会被)(删除|清空)", re.I)


def sh(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, text=True,
                          capture_output=True).stdout.strip()


def repo_root():
    here = Path(__file__).resolve()
    for p in here.parents:
        if (p / ".github/workflows/sync-mirrors.yml").is_file():
            return p
    sys.exit("找不到仓库根目录（缺 .github/workflows/sync-mirrors.yml）")


def safe_name(base):
    s = base.translate(ENCODE)
    if s.endswith((".", " ")):
        s = s[:-1] + "_"
    return s


def sanitize(root):
    # 目录名也要编码，自底向上改名避免路径失效
    for p in sorted(root.rglob("*"), key=lambda x: len(x.parts), reverse=True):
        s = safe_name(p.name)
        if s != p.name:
            p.rename(p.with_name(s))


def clone(url, branch, tmp):
    sh("git", "clone", "--depth", "1", "--branch", branch, url, tmp)
    for md in [tmp / "README.md", tmp / "NOTICE", *tmp.glob("*.md")]:
        if md.is_file() and NOTICE_RE.search(md.read_text(errors="ignore")):
            sys.exit(f"上游根级文档 {md.name} 出现删库预告，放弃添加")
    if not sh("git", "-C", tmp, "ls-files").splitlines():
        sys.exit("上游工作树为空，放弃添加")


def update_workflow(root, category, url, branch, name):
    wf = root / ".github/workflows/sync-mirrors.yml"
    lines = wf.read_text().splitlines()
    start = lines.index("  TARGETS: |")
    end = start + 1
    while end < len(lines) and lines[end].startswith("    "):
        end += 1
    if any(f"|{url}|" in l for l in lines[start + 1:end]):
        return False
    new = f"    {category}|{url}|{branch}" + (f"|{name}" if name else "")
    pos = end
    for i in range(start + 1, end):  # 插在同一分类的最后一行后
        if lines[i].strip().startswith(category + "|"):
            pos = i + 1
    lines.insert(pos, new)
    wf.write_text("\n".join(lines) + "\n")
    return True


def update_readme(root, category, repo, slug, branch):
    readme = root / "README.md"
    lines = readme.read_text().splitlines()
    line = f"{category}/{repo}/".ljust(42) + f"github.com/{slug} ({branch})"
    if any(f"github.com/{slug} " in l for l in lines):
        return False
    in_section = in_block = False
    for i, l in enumerate(lines):
        if l.startswith("## 目录结构"):
            in_section = True
        elif in_section and l.startswith("```"):
            if in_block:  # 目录块闭合处前插入
                lines.insert(i, line)
                readme.write_text("\n".join(lines) + "\n")
                return True
            in_block = True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("category")
    ap.add_argument("--branch")
    ap.add_argument("--name", help="落地目录名；同名上游仓库必填")
    a = ap.parse_args()

    url = a.url.rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    slug = url.removeprefix("https://github.com/")
    if "/" not in slug or slug.count("/") != 1:
        sys.exit("只支持 https://github.com/<owner>/<repo> 形式")
    name = a.name or slug.split("/")[1]
    category = a.category.strip("/")
    root = repo_root()

    meta = json.loads(sh("gh", "api", f"repos/{slug}"))
    if meta.get("archived") or meta.get("disabled") or meta.get("visibility", "public") != "public":
        sys.exit(f"上游不可镜像：archived={meta.get('archived')} disabled={meta.get('disabled')} "
                 f"visibility={meta.get('visibility')}")
    branch = a.branch or meta["default_branch"]

    dest = root / category / name
    if dest.exists():
        sys.exit(f"{dest} 已存在；删除或换 --name 后再添加")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "repo"
        clone(url, branch, tmp)
        sha = sh("git", "-C", tmp, "rev-parse", "HEAD")
        sanitize(tmp)
        shutil.rmtree(tmp / ".git")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(tmp), dest)

    (dest / "SYNC-INFO.json").write_text(json.dumps(
        {"upstream": url, "branch": branch, "commit": sha, "upstreamId": meta["id"]},
        separators=(",", ":"), ensure_ascii=False) + "\n")

    added_wf = update_workflow(root, category, url, branch, a.name)
    added_readme = update_readme(root, category, name, slug, branch)
    print(f"已镜像 {slug}@{sha[:7]} -> {category}/{name}/")
    print(f"TARGETS {'已追加' if added_wf else '已存在，跳过'}；"
          f"README {'已追加' if added_readme else '已存在或未找到目录块'}")


if __name__ == "__main__":
    main()
