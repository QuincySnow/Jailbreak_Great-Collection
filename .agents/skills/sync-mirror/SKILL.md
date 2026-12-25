---
name: sync-mirror
description: 手动触发或本地复现本仓库的镜像同步：按 sync-mirrors.yml 的删库/骤减保护规则拉取单个目标，或通过 GitHub Actions workflow_dispatch 跑线上同步。
whenToUse: 用户要求「同步某个镜像」「更新某个仓库」或刚添加完目标需要立即拉取快照时。
---

# 同步镜像

## 线上触发（推荐）

```bash
gh workflow run sync-mirrors.yml -f target=<仓库名或分类名>
gh run watch
```

`target` 可填目录名（如 `Spiritual-Spell-Red-Teaming`）或分类（如 `System-prompts`），留空同步全部。上游确实精简了内容被保护挡住时加 `-f force=true`。

## 本地补拉（不依赖 Actions）

1. 从 `.github/workflows/sync-mirrors.yml` 的 `TARGETS` 找到 `分类|URL|分支|目录名`（目录名缺省取 URL 末段）。
2. 先确认上游状态：`gh api repos/<owner>/<repo> --jq '"\(.id) \(.archived) \(.disabled) \(.visibility)"'`；归档、停用、非 public 或 404 时不覆盖现有快照。
3. `git clone --depth 1 --branch <分支> <URL> <临时目录>`；上游 `git ls-files` 为空、根级文档出现删库预告、或相对现有快照删除文件超过 20%（且超 2 个）时中止，保留旧快照。
4. 按 sync-mirrors.yml 的 `win_safe_name` 规则重命名 `% : * ? " < > |` 与结尾 `.`/空格，删除 `.git` 后整目录替换 `分类/目录名/`。
5. 写入 `SYNC-INFO.json`：`{"upstream":"<URL>","branch":"<分支>","commit":"<sha>","upstreamId":<id>}`。
6. `git status` 检查后按用户要求提交推送；内容无变化就不产生提交。

新目标的完整添加流程用 `add-mirror` 技能。
