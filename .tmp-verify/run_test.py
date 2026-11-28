"""Dry-run the nested <category>/<repo>/ mirror workflow against a throwaway bare repo."""
import json
import os
import shutil
import subprocess

import yaml

WS = r"C:\Users\asus\Documents\Jailbreak_Great-Collection"
WF = os.path.join(WS, ".github", "workflows", "sync-mirrors.yml")
BASH = r"C:\Users\asus\scoop\apps\git\current\bin\bash.exe"
TMP = os.path.join(WS, ".tmp-wft")

GIT_ID = ["-c", "user.name=test", "-c", "user.email=test@example.com"]


def run(cmd, cwd=None, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def git(*args, cwd=None, env=None):
    return run(["git", *args], cwd=cwd, env=env)


def force_rm(path):
    if not os.path.isdir(path):
        return
    subprocess.run(["cmd", "/c", "attrib", "-R", "/S", "/D", os.path.join(path, "*")],
                   capture_output=True)
    shutil.rmtree(path, ignore_errors=True)


def main():
    force_rm(TMP)
    os.makedirs(TMP)
    remote, work, runner = (os.path.join(TMP, x) for x in ("remote.git", "work", "runner"))
    os.makedirs(runner)

    assert git("init", "--bare", "-b", "main", remote)[0] == 0
    assert git("clone", remote, work)[0] == 0

    with open(os.path.join(work, "README.md"), "w", encoding="utf-8") as fh:
        fh.write("# test\n")
    # 模拟旧布局：分类目录下直接放文件，迁移后必须被清理
    for cat in ("DSH", "Jailbreak"):
        os.makedirs(os.path.join(work, cat))
        with open(os.path.join(work, cat, "STALE.txt"), "w", encoding="utf-8") as fh:
            fh.write("stale\n")

    base = dict(os.environ)
    base.update({
        "GITHUB_REF_NAME": "main",
        "RUNNER_TEMP": runner,
        "GITHUB_ENV": os.path.join(TMP, "gh_env.txt"),
        "ONLY": "",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.sslBackend",
        "GIT_CONFIG_VALUE_0": "openssl",
        "GIT_AUTHOR_NAME": "gh-actions[bot]",
        "GIT_AUTHOR_EMAIL": "bot@example.com",
        "GIT_COMMITTER_NAME": "gh-actions[bot]",
        "GIT_COMMITTER_EMAIL": "bot@example.com",
    })

    assert run(["git", *GIT_ID, "add", "-A"], cwd=work)[0] == 0
    assert run(["git", *GIT_ID, "commit", "-m", "init"], cwd=work)[0] == 0
    assert run(["git", "push", "-u", "origin", "main"], cwd=work)[0] == 0

    with open(WF, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    base.update({str(k): str(v) for k, v in (doc.get("env") or {}).items()})
    steps = doc["jobs"]["sync"]["steps"]
    fetch = next(s for s in steps if s.get("id") == "fetch")["run"]
    commit = next(s for s in steps if "Commit" in (s.get("name") or ""))["run"]
    for name, script in (("fetch", fetch), ("commit", commit)):
        with open(os.path.join(TMP, name + ".sh"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(script)

    results = {"runs": []}

    def cycle(tag):
        env = dict(base)
        rc, out = run([BASH, os.path.join(TMP, "fetch.sh")], cwd=work, env=env)
        results["runs"].append({"round": tag, "step": "fetch", "rc": rc, "out": out.strip()[-600:]})
        assert rc == 0, out
        with open(base["GITHUB_ENV"], encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("SYNC_SUMMARY="):
                    env["SYNC_SUMMARY"] = line.strip().split("=", 1)[1]
        rc, out = run([BASH, os.path.join(TMP, "commit.sh")], cwd=work, env=env)
        results["runs"].append({"round": tag, "step": "commit", "rc": rc, "out": out.strip()[-600:]})
        assert rc == 0, out

    cycle("1st")
    cycle("2nd (expect no-op)")

    tracked = git("--git-dir", remote, "-c", "core.quotePath=false",
                  "ls-tree", "-r", "--name-only", "main")[1].splitlines()
    results["commits"] = len(git("--git-dir", remote, "log", "--oneline")[1].strip().splitlines())
    results["remote_log"] = git("--git-dir", remote, "log", "--oneline", "-3")[1].strip()
    results["layout"] = {}
    for cat, repo in (("DSH", "dsh-purge"), ("Jailbreak", "ZERO-X-Bypass-Jailbreak")):
        prefix = f"{cat}/{repo}/"
        results["layout"][f"{cat}/{repo}"] = {
            "files": sum(1 for t in tracked if t.startswith(prefix)),
            "stale_gone": f"{cat}/STALE.txt" not in tracked,
            "readme": prefix + "README.md" in tracked,
            "sync_info": git("--git-dir", remote, "show", f"main:{prefix}SYNC-INFO.json")[1].strip(),
        }
    print(json.dumps(results, ensure_ascii=False, indent=2))
    force_rm(TMP)


main()
