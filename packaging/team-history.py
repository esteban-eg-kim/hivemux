#!/usr/bin/env python3
"""Write share/teams/<id>/history.json: each role file's past versions from git, so a project made before
roles/.base finds which one it started from (bin/hivemux-team upgrade_roles). Run before a release.
share/teams/<id>/history.json 을 쓴다: git 에 남은 역할 파일의 지난 판들. roles/.base 가 생기기 전 프로젝트가
어느 판에서 시작했는지 찾는다 (bin/hivemux-team upgrade_roles). 릴리스 전에 돌린다."""
import json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout


for tid in sorted(os.listdir(os.path.join(ROOT, "share", "teams"))):
    tdir = os.path.join(ROOT, "share", "teams", tid)
    if not os.path.isdir(os.path.join(tdir, "roles")):
        continue
    out = {}
    for name in sorted(os.listdir(os.path.join(tdir, "roles"))):
        if not name.endswith(".md"):
            continue
        rel = f"share/teams/{tid}/roles/{name}"
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            now = f.read()
        past = []
        for c in git("log", "--reverse", "--format=%H", "--", rel).split():
            try:
                v = git("show", f"{c}:{rel}")
            except subprocess.CalledProcessError:
                continue
            if v != now and v not in past:
                past.append(v)
        if past:
            out[f"roles/{name}"] = past
    with open(os.path.join(tdir, "history.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"{tid}: {sum(map(len, out.values()))} past versions of {len(out)} files")
