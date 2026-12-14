# LP-05 首批 500 篇运行指令

2026-12-11 · 首轮从题录无登记冲突的 1,724 个新候选中，按已核对清单的规范化 DOI 顺序取前 500 个。共 50 批，每批 10 篇。既有 450 条 V3.1 运行记录和 1 条登记待确认均不进入本批。剩余 1,224 个新候选留待后续批次。 [范围对账](../../artifacts/LP/LP-05/dispatch_offline_validation.md#已筛记录复用与新筛选范围)

## 启动与查看

在 PowerShell 中执行。`verify` 只核对冻结输入和并行配置。`run` 调度四个独立进程，各自通过已验收的 Codex CLI 配置调用 `gpt-6-luna` / `high`，同时至多处理四个互斥批次。依原 V3.1 配置，每个版本最多启动两次，50 批合计最多 1,000 次启动，含重试。每批独立保存回件，主调度进程追加记录结果及断点。

若原单席命令还在跑，可先在原终端按 `Ctrl+C`，等命令退出再启动并行入口。两种入口共用原批次账和调度锁。已有完成批次直接复用，进行中或中断的记录按原尝试账接续。中断前已经发起的调用会计入尝试次数。若强制终止了调度进程，在续跑前确认该次运行的工作进程和 Codex CLI 都已退出。

```powershell
Set-Location -LiteralPath 'D:\work\CatalystKB'
uv run --offline --locked --no-sync python .catalystkb/lp05/run_first_500_parallel.py verify
if ($LASTEXITCODE -ne 0) { throw 'LP-05 冻结计划验证失败' }
uv run --offline --locked --no-sync python .catalystkb/lp05/run_first_500_parallel.py run
```

可在另一终端查看已完成和剩余批次数。`replay` 只读复算已完成批次处置与用量。全批完成时，核对 `completed_batches` 等于 50、`complete_dois` 等于 500，纳入、排除、待确认及技术失败的合计也应为 500。

```powershell
uv run --offline --locked --no-sync python .catalystkb/lp05/run_first_500_parallel.py progress
uv run --offline --locked --no-sync python .catalystkb/lp05/run_first_500_parallel.py replay
```

任一席报告额度时，调度器停止投递新批，其余在途批次仍可按各自批预算收尾。命令暂停时退出码为 2，`progress` 可查看停投原因。确认额度恢复或本地故障解除后，在同一工作目录提供真实恢复依据，沿原批次账续跑。已完成批次直接重放，已消耗的尝试计数继续累计。

```powershell
uv run --offline --locked --no-sync python .catalystkb/lp05/run_first_500_parallel.py run --resume-evidence '填入实际恢复依据或回执路径'
```

## 冻结证据与离线验证

- 首批计划 `.catalystkb/lp05/first-500-v3-1-r1/execution-plan.json`，SHA-256 `bad83da73b38faffad9f1563ba16b025b49eff2ca5af81d603851ad01df16ec1`。绑定已验收 V3.1 计划及 LP-05 本地范围指纹。每批清单另有独立摘要。
- 四席调度配置 `.catalystkb/lp05/first-500-v3-1-r1/parallel-dispatch-4-r2.json`，SHA-256 `197804526027ac332e2193a698caa5aec12016dd265f2a0d895a11139b7428fa`，绑定原首批计划和调度账。原双席配置另行留档。
- 离线验证使用 `D:/work/CatalystKB/.venv/Scripts/python.exe`（Python 3.12.13），`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。定向回归 16 项通过。`uv run --offline --locked --no-sync python .catalystkb/lp05/check_parallel_dispatch.py` 使用合成题录验证四个独立进程、空回滚日志归档、拒绝移动非空日志、复用已有完成批次、额度停投、在途批次收尾、续跑与重放。
- 并行入口经 Terra High 只读审核，审核记录包含在途批次的额度边界、强制中断后的恢复条件及空日志归档顺序。 [独立审核](../../artifacts/LP/LP-05/dispatch_offline_independent_review.md#首批四席与空回滚日志复审)
- 2026-12-14 · 原单席中断后，`production-001` 留下 0 字节 SQLite 回滚日志，双席入口因此报 `active batch journal`。使用 `uv run --offline --locked --no-sync python .catalystkb/lp05/run_first_500_parallel.py recover` 在调度锁和批库锁下归档空日志并通过 SQLite 一致性检查。恢复前后批库 SHA-256 均为 `677b2ceb8ccfecc87e480508d567b91402c8a14c203578c48c0467bfa675ec90`，13 次启动、12 条完成事件与 4 条通过校验的回件均保留。`recover` 命令只恢复本地账，无模型请求。四席真实运行由 `run` 启动。
