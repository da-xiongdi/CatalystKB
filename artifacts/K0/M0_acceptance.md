# CatalystKB M0 验收材料

2026-11-29 · **提交用户验收**。K0-01～04 已由主 Agent 根据本轮授权、独立复核和实测证据验收。材料提交时 M0 为 `in_review`。用户随后确认 M0 并授权 K1。 [用户验收](../../docs/decision_log.md#m0-用户验收) [台账](../../docs/tasks.yaml) · [K0 实施报告](K0_implementation_report.md)

| 验收项 | 本次提交的证据 |
|---|---|
| K0-01 独立环境 | 项目 Python 3.12.13、uv 锁和干净环境重建，SQLite 外键与回滚实测。 [环境](K0-01/environment.md) · [最终安装](main_final_verification.log) |
| K0-02 合成契约 | 固定模型、词表、正反夹具及 SHA-256。12 项契约测试，SQLite 可核查查询，独立审核与两轮复验。 [冻结](K0-02/freeze.md) · [独立复验](K0-02-independent/review-revision-next.md) |
| K0-03 双通道闭环 | 安装入口、合成正文跨页与 SI、好坏候选隔离、分文件包及字节一致重跑。主 Agent 全新环境和独立审核均实跑 34 项测试，并复验包 ID、篡改、路径、坏页、模拟异常与软件禁网。 [最终包](K0-03/preview-final/package/manifest.json) · [整改](K0-03/remediation.md) · [独立复验](integration-independent/review-recheck.md) |
| K0-04 样本和质量 | 元数据候选、待核许可、标注及盲评草案、K1 解析器比较和冻结对齐。 [样本与质量](K0-04/sample_and_quality_plan.md) · [K1 计划](../../docs/plans/K1_implementation_plan.md) |

独立复验同意按合成范围提交 M0。实际命令、解释器、锁和产物指纹集中归档。 [主 Agent 最终运行](main_final_verification.log) · [独立运行](integration-independent/recheck-output.txt) · [Agent 调度记录](../../docs/reviews/K0_agent_execution_log.md)

## K1 准入条件

1. 用户确认 M0，另行授权 K1-01～03 的执行范围。
2. 逐项核准优先材料、候选来源及每份主文和 SI 的获取、保存、解析和复核权限，明确保管、访问及科研审核责任。许可或覆盖不足的候选需记入隔离或备选流程。
3. K1-01 先完成获准资产登记、版本和哈希。K1-02 使用冻结输入、人工锚点和独立环境运行 Docling、MinerU 与原生文本基准。K1-03 回查真实 IR，证据纳入 M1。
4. 真实运行端 API 仍须单独确认供应商、模型、预算和获准载荷。Cat_AI 联合读取、正式科研发布、独立质量盲评与正式阈值在对应阶段另行验收。

本次结论适用于 K0 离线合成。真实文献覆盖与许可、真实解析、断电恢复、系统级禁网及 Cat_AI 消费仍待验证。
