# Jailbreak_Great-Collection

按 `分类/仓库名/` 归档的上游仓库镜像，每天 UTC 00:00（北京时间 08:00）由
[`.github/workflows/sync-mirrors.yml`](.github/workflows/sync-mirrors.yml) 自动拉取更新。

## 目录结构

```
DSH/dsh-purge/                          github.com/kingcharleslzy-ai/dsh-purge (master)
DSH/dsh-purge-mmparko/                  github.com/mmparko/dsh-purge (master)
Jailbreak/ZERO-X-Bypass-Jailbreak/      github.com/1276486/ZERO-X-Bypass-Jailbreak (main)
Opencode/opencode-unrestricted/         github.com/kzheart/opencode-unrestricted (main)
System-prompts/CL4R1T4S/                github.com/elder-plinius/CL4R1T4S (main)
System-prompts/L1B3RT4S/                github.com/elder-plinius/L1B3RT4S (main)
System-prompts/Ai-jailbreak/            github.com/Quincunx33/Ai-jailbreak (main)
System-prompts/JailbreakHub/             github.com/lalipa2003-arch/JailbreakHub (main)
System-prompts/jailbreaks/              github.com/togg53192-cmd/jailbreaks (main)
System-prompts/Spiritual-Spell-Red-Teaming/ github.com/Goochbeater/Spiritual-Spell-Red-Teaming (main)
```

每个仓库目录下的 `SYNC-INFO.json` 记录上游地址、分支、当前对应的 commit，以及上游仓库
的 `upstreamId`（用于识别「删库后同名重建」）。

## 同步规则

- 每天 UTC 00:00 浅克隆上游默认分支，整目录替换，内容有变化才提交一次
- 上游无更新时不产生提交（`SYNC-INFO.json` 只写确定性字段）
- 可用 `workflow_dispatch` 手动触发，`target` 填分类名或仓库目录名可只同步其一
- 目录名默认取仓库 URL 最后一段；**同名仓库**（如两个 `dsh-purge`）必须在
  `TARGETS` 第 4 段显式指定目录名，否则会互相覆盖。当前 `DSH/dsh-purge` 归
  kingcharleslzy-ai 仓库，mmparko 的放在 `DSH/dsh-purge-mmparko`

## 上游被删/被清空时的保护

作者删库是镜像仓库最需要防的事。**GitHub 没有「某仓库即将被删除」的接口**，所以做不到
100% 预测；但可以把可观测的删库动作都当成「本次不要同步」的信号。同步时对每个目标依次
检查，**命中任一就跳过该目标、保留现有快照**，不会用空内容或删剩的内容覆盖：

| 情况 | 判断方式 | 行为 |
| --- | --- | --- |
| 已归档 / 已停用 / 转私有 | GitHub API 的 `archived` / `disabled` / `visibility` | 跳过，保留快照 |
| 仓库已删除 / 改名失效 | API 返回 404，或 `git clone` 失败 | 跳过，保留快照 |
| 根级文档写明「即将删库」 | 新快照根目录的 `README*` / `NOTICE*` / `MIRROR*` / `*.md` 出现明确措辞 | 跳过，保留快照 |
| 删库后用同名仓库重建 | `SYNC-INFO.json` 里的 `upstreamId` 与当前仓库 id 不一致 | 跳过，保留快照 |
| 仓库还在但被清空 | 上游 `git ls-files` 为 0（空仓库克隆会**成功**且退出码为 0，必须单独判） | 跳过，保留快照 |
| 仓库仍在但删掉了大量文件 | 逐文件比对：被删文件占比 > `DELETE_GUARD_PCT`（默认 20%）且删除数 > 2 | 跳过，保留快照 |
| 仓库状态无法确认 | API 调用失败（网络、限流等） | 跳过，保留快照（宁可少同步一天） |

用「逐文件删除比例」而不是「文件总数」是有意的：如果作者删掉一批旧内容又加了一批新内容，
总数看不出异常，但逐文件比对能看出来。

跳过的目标会以 `::warning::` 注解显示在 Action 运行页和 Job Summary 里，任务本身仍
保持成功（否则每天都会红）。确认上游是真的精简了内容时，手动触发并勾选 `force` 即可
强制同步（`force` 同时覆盖删库先兆和比例保护）；把 `DELETE_GUARD_PCT` 设为 `0` 可关闭
比例保护。

### 这套机制保证不了什么

它不是「意图检测」，只是伤害控制，以下几点需要清楚：

- **看不到「口头预告」**：作者在 issue、聊天、社交平台说要删库，或者删库前不留任何痕迹，
  同步逻辑无从得知，只能等仓库真的归档、转私有或消失。
- **阈值以下的删除会正常同步**：删掉不到 20% 的文件（或只删 1–2 个）不会触发比例保护。
- **同名重建检测需要先有一次带 `upstreamId` 的同步**：本机制上线后写入的
  `SYNC-INFO.json` 才带 id；在那之前就已被重建的仓库无法追溯。
- **无法区分「作者删了」和「地址写错了」**：GitHub 对两者都返回 404，日志只能提示
  「可能已被删除或转私有」。
- **临时网络故障也会跳过**：这是有意的（宁可不同步也不写坏），但会静默少同步一天。

### 为什么不能真正「预测」删库

GitHub 没有提供任何「某仓库将被删除」的接口或订阅：`GET /repos/{owner}/{repo}` 只有
`archived`、`disabled`、`visibility` 三个状态位，删除之后才变成 `404`。因此工作流只能
盯有限的行为先兆，并在命中时采取「默认不同步」的保守策略：

| 信号 | 检查方式 |
| --- | --- |
| 作者归档 / 停用仓库 | API `archived` 或 `disabled` 为 `true` |
| 仓库转私有、被删 | API 返回 404，或 `visibility` 不再是 `public` |
| 根级文档里的删库预告 | 根目录的 `README*` / `NOTICE*` / `MIRROR*` / `*.md` 中出现「即将删库」「will be deleted」等明确措辞 |
| 同名仓库被重建 | API 返回的仓库 `id` 与 `SYNC-INFO.json` 里的 `upstreamId` 不一致 |

这些信号**全部会阻断同步**（不是仅提示）。刻意不做全文扫描：实测镜像内容本身就是
提示词/对话，递归扫 `*.md` 会让 7 个目标里的 4 个误报（例如把"不再维护单独的显示版本号"
当成停止维护），所以只看根级文件。根级预告极少但仍可能误报，用 `force` 覆盖即可。

删除预告检查的是**刚克隆的新快照**而不是旧快照：作者「先改 README 预告、再清空内容」时，
本次就不会把预告版写进来。

### 真正的兜底是 git 历史

即使某次同步真的把快照写坏了，仓库里每个 commit 都保留着旧内容，可以直接回滚：

```powershell
# 看这个目录的提交历史，找到被覆盖前的那次提交
git log --oneline -- DSH/dsh-purge

# 把该目录恢复到指定提交的状态（其他目录不受影响）
git checkout <被覆盖前的commit> -- DSH/dsh-purge
git commit -m "revert: 回滚 DSH/dsh-purge 到 <被覆盖前的commit>"
git push
```

已经有一个真实案例：`YuJunZhiXue/dsh-purge` 现在就返回 404，`mmparko/dsh-purge` 正是
为它做的定时镜像——说明这不是假设风险。

## 推送到多个备用仓库（可选）

上面所有保护都假定「本仓库自己还在」。如果这个 GitHub 账号或仓库本身出问题，快照和
git 历史会一起消失。`push-mirrors.yml` 负责把本仓库（全部分支 + tag）推送到多个备用
仓库，方向和 `sync-mirrors.yml` 相反。

目标列表在 `.github/mirrors.json`，默认全部 `enabled: false`，不配置就不会跑：

```json
{
  "targets": [
    {
      "name": "codeberg",
      "enabled": true,
      "host": "https://codeberg.org",
      "owner": "your-name",
      "repo": "Jailbreak_Great-Collection",
      "username": "your-name",
      "secret": "CODEBERG_TOKEN",
      "create": "true"
    }
  ]
}
```

- `secret` 填 **Secret 的名字**，值在 `Settings → Secrets and variables → Actions` 里配。
- `create` 只在 Codeberg/Gitea/Forgejo 上可靠；GitLab、GitHub 建议先在网页建好空仓库，
  这里填 `""`。**不要填 `"false"`**：该 action 只判断参数是否非空，`"false"` 也会触发创建。
- `enabled: false` 的目标会被忽略；全部关闭时工作流直接跳过。

触发方式：

- push 到 `main` 或推 tag；
- `Sync mirrors` 跑完后自动触发（`workflow_run`）。必须这样接一次，因为同步工作流用
  `GITHUB_TOKEN` 提交，而它的 push 默认不会再触发新的工作流；
- 每天 UTC 01:00 兜底；
- 手动 `workflow_dispatch`。

行为：每个目标一个 matrix job，`fail-fast: false`，一个站点挂掉不影响其它站点；失败自动
重试一次（吸收 Codeberg 504 这类瞬时故障）。没配置对应 Secret 的目标只发 `::warning::`
并跳过，不会让 job 变红；补上 Secret 后手动跑一次 `Push mirrors` 即可。推送用的是
`git push --tags --force --prune` 真镜像——**目标仓库上多出来的分支会被删掉**，不要在那个
仓库里手动建分支。

工作流只在主仓库 `QuincySnow/Jailbreak_Great-Collection` 运行；镜像到 GitHub 备用仓库后，
备用仓库里的同一份 workflow 不会递归执行。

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
