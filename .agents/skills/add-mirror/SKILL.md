---
name: add-mirror
description: 把一个外部 GitHub 仓库加入本仓库镜像：写入 sync-mirrors.yml 的 TARGETS、按同步规则拉取快照并生成 SYNC-INFO.json、更新 README 目录清单。
whenToUse: 用户要求「把某个仓库/项目添加到某分类」或新增镜像目标时。
---

# 添加镜像仓库

在仓库根目录执行（脚本只依赖 `git`、`gh`、Python 3 标准库）：

```bash
python3 .agents/skills/add-mirror/add_mirror.py <仓库URL> <分类目录> [--branch 分支] [--name 落地目录名]
# 例：
python3 .agents/skills/add-mirror/add_mirror.py https://github.com/owner/repo System-prompts
```

脚本会依次完成：

1. `gh api repos/<owner>/<repo>` 取 `upstreamId` 与默认分支（未传 `--branch` 时使用默认分支），并拒绝归档/停用/非公开仓库。
2. 在 `.github/workflows/sync-mirrors.yml` 的 `TARGETS` 末尾（同分类最后一行的后面）追加 `分类|URL|分支[|目录名]`，已存在则跳过。
3. 浅克隆上游，检查根级文档的删库预告，按工作流同一规则做 Windows 文件名百分号编码（`% : * ? " < > |` 及结尾 `.`/空格）。
4. 替换 `分类/目录名/` 并写入 `SYNC-INFO.json`（`upstream`、`branch`、`commit`、`upstreamId`）。
5. 在 `README.md` 的目录结构清单里补一行。

完成后检查 `git status`，按用户要求决定是否提交推送。同名仓库（URL 末段相同）必须用 `--name` 指定不同落地目录。删除已镜像仓库或修改已有目标仍然手动编辑 `TARGETS`。
