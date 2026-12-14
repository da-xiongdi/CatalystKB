# LP-05 剩余 1,224 篇运行指令

2026-12-14 · 冻结上一轮未筛的全部 1,224 篇，批号 `production-051` 至 `production-173`。前 122 批各 10 篇，末批 4 篇。同一时间最多处理 4 批，沿用 V3.1 与 Codex CLI `gpt-6-luna` / `high`。范围排除 LP-04 已有 450 篇、LP-05 首批 500 篇及未解决的 1 篇题录冲突。首批 6 篇技术失败随原批留档，待常规筛选全部完成后汇总重试。 [首批报告](../../artifacts/LP/LP-05/screening_run.md)

## 启动

```powershell
Set-Location -LiteralPath 'D:\work\CatalystKB'
uv run --offline --locked --no-sync python .catalystkb/lp05/run_remaining.py verify
if ($LASTEXITCODE -ne 0) { throw 'LP-05 后续计划验证失败' }
uv run --offline --locked --no-sync python .catalystkb/lp05/run_remaining.py run
```

`verify` 在本地核对 123 批及各题录指纹。`run` 启动正式筛选。本轮沿用每个题录版本最多两次启动的现行策略，技术错误发生时运行器可在批内尝试第二次，全部耗尽后才记为技术失败。1,224 篇合计最多 2,448 次启动，含批内重试。等整轮结束后，再按此前决定处理仍标为技术失败的条目。

## 查询与接续

```powershell
uv run --offline --locked --no-sync python .catalystkb/lp05/run_remaining.py progress
uv run --offline --locked --no-sync python .catalystkb/lp05/run_remaining.py replay
```

`progress` 显示运行和剩余批次。`replay` 只读重放完成批次，全部处理时 `completed_batches` 应为 123，`complete_dois` 应为 1224。四类处置加总应为 1,224 篇。

任一席报告额度时，调度器停止投递新批，其余在途批次可以收尾。退出码 2 表示暂停。确认额度恢复或本地错误已解除后，提供实际恢复依据，沿同一计划和账本续跑。若之前的调度进程被强制终止，先确认本轮工作进程及 CLI 已退出。

```powershell
uv run --offline --locked --no-sync python .catalystkb/lp05/run_remaining.py run --resume-evidence '实际恢复依据或回执路径'
```

## 复验及证据

- 后续计划 `.catalystkb/lp05/remaining-1224-v3-1/execution-plan.json`，SHA-256 `e746a5216b589e3e6a87b3ee8e729b29274c4ee2f8fa7ab29974ecf322c3261c`。绑定前轮封存报告、原范围清单、失败清单和四席配置。后续工作目录和运行账与首批分开。
- 项目解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`（Python 3.12.13），`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。16 项定向回归及合成四席停投、续跑、重放通过。清单逐版本对账覆盖所有剩余候选，末批 4 篇。
- 本轮准备实际模型请求为 0。四席运行结果、尝试和用量以本轮私有运行账登记。 [只读审核](../../artifacts/LP/LP-05/dispatch_offline_independent_review.md#剩余-1224-篇运行入口复核)
