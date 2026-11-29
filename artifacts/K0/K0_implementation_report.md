# CatalystKB K0 实施报告

2026-11-29 · Windows x64 · K0-01～04 子任务已按用户授权验收，M0 材料提交用户评审。起始工作区已有空的本地 `main` 仓库。三份规划输入 SHA-256 与上轮一致。 [授权](../../docs/decision_log.md#k0-执行授权) · [启动基线](startup_baseline.md) · [台账](../../docs/tasks.yaml)

| 任务 | 实测与交付 |
|---|---|
| K0-01 环境 | uv 0.10.12、CPython 3.12.13、项目 `.venv`、锁定同步及全新重建。SQLite 3.50.4 拒绝坏外键，事务回滚保持一致。初次 BOM 错误整改后通过，硬链接回退为复制。旧的重建环境因自动执行策略拒绝清理而留在 Git 忽略路径中。 [环境执行](K0-01/environment.md) · [主 Agent 复核](K0-01/main_verification.md) |
| K0-02 科研与契约 | 冻结合成契约 0.1，实跑 12 项契约测试及独立挑战。SQLite 从验证过的同套夹具执行 S6/S7/S8 代表性查询。初审误接收项经两轮整改后通过复验。 [冻结及指纹](K0-02/freeze.md) · [独立复验](K0-02-independent/review-revision-next.md) |
| K0-03 离线运行 | 通过安装后的正常 CLI，从固定合成 IR 运行实验与知识两通道。正文跨页及独立 SI 关联确定修订，两条有效候选均有固定成员映射。坏候选逐条隔离。主 Agent 和独立审核均实跑 34 项全量测试，另复核包内容变化、损坏、引用、非法路径、同内容重跑、历史修订、模拟中断及软件禁网。 [整改及复验](K0-03/remediation.md) · [最终正常运行日志](main_final_verification.log) · [独立复验](integration-independent/review-recheck.md) |
| K0-04 质量和 K1 准备 | 公开书目和出版方元数据形成候选清单。主文、SI 与数据用途逐项待核，覆盖仅作优先级线索。标注、仲裁、盲评分母、阈值冻结、访问分工和 K1 解析比较已成稿，并对照冻结版核验。 [样本及质量草案](K0-04/sample_and_quality_plan.md) · [K1 计划](../../docs/plans/K1_implementation_plan.md) |

## 最终离线产物

项目 `catalystkb==0.1.0`，锁 SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。项目解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`。主 Agent 从 uv 管理底座解释器建全新环境，清空测试进程的 `PYTHONPATH` 后完成锁定安装及正常入口测试。 [安装记录](main_installation.md) · [实际命令、退出码与指纹](main_final_verification.log)

最终预览包含 IR、候选、隔离记录、成员映射、审计及其版本化 JSONL 包。包 ID 为 `528f80c4-a645-52c3-a44e-33f80b5e2c19`，manifest SHA-256 为 `e5b5283bf63d93cce9ed253ec915b7846f77ed291b594da4f08e00600e357322`。同路径重跑及独立路径重跑的 16 个文件一致。 [最终包](K0-03/preview-final/package/manifest.json) · [预览审计](K0-03/preview-final/audit.json)

以下入口已实跑。其中输出路径可复用相同内容。

```powershell
uv lock --check --offline
uv run --offline --no-sync python -m pytest -q -p no:cacheprovider
uv run --offline --no-sync catalystkb offline-run --fixture tests/offline/fixtures --ir tests/offline/fixtures/ir.json --output artifacts/K0/K0-03/preview-final
uv run --offline --no-sync catalystkb validate-preview artifacts/K0/K0-03/preview-final
uv run --offline --no-sync catalystkb validate artifacts/K0/K0-03/preview-final/package
```

## 适用范围与待验

- 包的用途和范围均为 `synthetic_only`。证据权限及可达性使用模拟 resolver，知识候选映射限定合成夹具，正式人审、真实许可及起始文献覆盖待相应阶段核验。
- K0 契约在有限子集使用内嵌派生输入和条件文本精确匹配。完整逻辑实体、多轴条件、正式交换中的关联成员与许可证明、Cat_AI 联合消费待后续核验。
- 禁网结论适用于测试覆盖的当前 Python 进程连接路径。异常清理为模拟故障实证。断电恢复和操作系统级禁网未验证。
- 各 Terra High 调度均有真实任务标识。后端精确推理遥测未由调度工具提供。 [实际多 Agent 记录](../../docs/reviews/K0_agent_execution_log.md)
- 工作区交付为本地文件，Git 仍为无提交的 `main`，无远程。运行端真实 API、文献上传、旧库访问和远程推送均未执行。

K1 的准入由用户确认 M0、另行授权 K1 并按获准样本确定实际权利、保管和复核安排。 [M0 验收材料](M0_acceptance.md)
