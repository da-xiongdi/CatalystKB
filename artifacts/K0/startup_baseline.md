# K0 启动基线

2026-11-29 · `D:/work/CatalystKB` · 用户确认首轮总体方向、Python 3.12 和 K0-01～04。授权与阶段界线见 [决策记录](../../docs/decision_log.md#k0-执行授权)。

| 实际检查 | 启动时结果 |
|---|---|
| `git status --short --branch` | 退出 0。本地 `main` 尚无提交，`AGENTS.md` 与 `docs/` 未跟踪。 |
| `git rev-parse --show-toplevel`、`git remote -v` | 均退出 0。顶层为 `D:/work/CatalystKB`，远程列表为空。 |
| `Get-FileHash -Algorithm SHA256 -LiteralPath <三份规划输入>` | 全部与首轮交付的指纹相同，见下表。 |
| 阅读台账、K0 计划、决策、规划报告和独立复验 | 初始为 `pre_k0`。本次激活 K0 和 K0 授权，M0 及以后门禁待验收。K0-01 先于 K0-02、K0-04，K0-03 等待契约独立审核与技术冻结。 |
| 阅读数据库设计、数据字典和交换契约 | IR-02 引用闭包、IR-03 受限证据可达性、IR-04 字段级时点在规划层已整改，离线实证归 K0。IR-01 的真实联合消费仍属 K5/M4。 |

| 规划输入 | SHA-256 |
|---|---|
| [`docs/CatalystKB_Codex_开发总体设计_V1.3.md`](../../docs/references/CatalystKB_Codex_开发总体设计_V1.3.md) | `0f7d2ed8b1c90f79b3c15dea7bfd97e41d14d56893dbb34a797bd6744a88e20a` |
| [`docs/一区论文科研总体思路 v0.1.md`](<../../docs/references/一区论文科研总体思路 v0.1.md>) | `b8213d9eae6ec8475d16cb7dff419ed04c12ccbb0d6c41710766c777e4ca6dc5` |
| [`docs/Cat_AI_implementaion_plan_stage2_1126.md`](../../docs/references/Cat_AI_implementaion_plan_stage2_1126.md) | `e51b11e3f27bb40eca8b6edd294eb2f3c8404b13155d0efa88e5b62a1fa4a1a2` |
