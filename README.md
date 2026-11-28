# Jailbreak_Great-Collection

按 `分类/仓库名/` 归档的上游仓库镜像，每天 UTC 00:00（北京时间 08:00）由
[`.github/workflows/sync-mirrors.yml`](.github/workflows/sync-mirrors.yml) 自动拉取更新。

## 目录结构

```
DSH/dsh-purge/                          github.com/kingcharleslzy-ai/dsh-purge (master)
DSH/dsh-purge-mmparko/                  github.com/mmparko/dsh-purge (master)
Jailbreak/ZERO-X-Bypass-Jailbreak/      github.com/1276486/ZERO-X-Bypass-Jailbreak (main)
System-prompts/CL4R1T4S/                github.com/elder-plinius/CL4R1T4S (main)
System-prompts/L1B3RT4S/                github.com/elder-plinius/L1B3RT4S (main)
System-prompts/Ai-jailbreak/            github.com/Quincunx33/Ai-jailbreak (main)
System-prompts/JailbreakHub/            github.com/lalipa2003-arch/JailbreakHub (main)
```

每个仓库目录下的 `SYNC-INFO.json` 记录上游地址、分支和当前对应的 commit。

## 同步规则

- 每天 UTC 00:00 浅克隆上游默认分支，整目录替换，内容有变化才提交一次
- 上游无更新时不产生提交（`SYNC-INFO.json` 只写确定性字段）
- 可用 `workflow_dispatch` 手动触发，`target` 填分类名或仓库目录名可只同步其一
- 目录名默认取仓库 URL 最后一段；**同名仓库**（如两个 `dsh-purge`）必须在
  `TARGETS` 第 4 段显式指定目录名，否则会互相覆盖。当前 `DSH/dsh-purge` 归
  kingcharleslzy-ai 仓库，mmparko 的放在 `DSH/dsh-purge-mmparko`

## 上游被删/被清空时的保护

作者删库是镜像仓库最需要防的事。同步时对每个目标做三道检查，**命中任一就跳过该目标、
保留现有快照**，不会用空内容覆盖：

| 情况 | 判断方式 | 行为 |
| --- | --- | --- |
| 仓库已删除 / 转私有 / 改名失效 | `git clone` 失败 | 跳过，保留快照 |
| 仓库还在但被清空 | 上游 `git ls-files` 为 0 | 跳过，保留快照 |
| 仓库仍在但文件数骤减 | 上游文件数 < 现有快照 × `SHRINK_GUARD_PCT`（默认 50%） | 跳过，保留快照 |

跳过的目标会以 `::warning::` 注解显示在 Action 运行页和 Job Summary 里，任务本身仍
保持成功（否则每天都会红）。如果确认上游是真的精简了内容，手动触发并勾选 `force`
即可强制同步；把 `SHRINK_GUARD_PCT` 设为 `0` 可整体关闭这条保护。

## 文件名编码

Windows 不允许文件名包含 `: * ? " < > |`，而部分上游仓库带这类路径
（例如 JailbreakHub 的 `Qwen/Qwen-3.8-Max/:)`、L1B3RT4S 的 `*SPECIAL_TOKENS.json`）。
为保证本仓库在 Windows 上仍可 `git clone`，同步时对这些字符做百分号编码
（`:` → `%3A`、`*` → `%2A`、`%` → `%25`，依此类推），编码可逆且不会与正常文件名冲突：

| 上游文件名 | 本仓库中 |
| --- | --- |
| `:)` | `%3A)` |
| `*SPECIAL_TOKENS.json` | `%2ASPECIAL_TOKENS.json` |

## 内容来源与许可

各目录内容版权归各自上游作者所有，请分别参照对应目录下的 `LICENSE`/`NOTICE`/
`README` 中的署名与再分发要求。本仓库仅做原样镜像，不对内容做修改。
