# CatalystKB

CatalystKB 为 CO₂ 加氢制甲醇研究积累可追溯的实验数据与条件化知识。Cat_AI 通过获准的只读版本包消费数据。 [项目总体设计](docs/project_design.md)

## 项目入口

| 要查什么 | 从哪里开始 |
| --- | --- |
| 当前任务、依赖、授权和门禁 | [任务台账](docs/tasks.yaml) · [决策记录](docs/decision_log.md) · [开发路线](docs/roadmap.md) |
| 工作区规范、协作及环境 | [AGENTS.md](AGENTS.md) · [项目管理](docs/project_management.md) · [环境核查](docs/environment_assessment.md) |
| 科研数据结构、字段和版本包 | [数据库设计](docs/database_design.md) · [数据字典](docs/data_dictionary.md) · [Cat_AI 交换契约](docs/exchange_contract.md) |
| 文献来源、题录登记和筛选 | [K1 文献登记与解析](docs/literature_intake.md) · [文献池处理协议 `lp-intake-1.0`](docs/literature_pool_protocol.md) · [V1.0 文献池筛选依据 `lp-screening-3.1`](docs/literature_screening_protocol_v3_1.md) |
| 阶段实施与评审 | [实施计划](docs/plans/) · [规划评审与 Agent 执行记录](docs/reviews/) · [运行与验收证据](artifacts/) |

## 文献池专项

CatalystKB 第一阶段已正式完成。LP-05、LP-06、LP-07 通过限定范围验收，总文献池 V1.0 保留 2,175 个 DOI 的筛选账和 1,626 篇纳入文献。第二阶段待规划、待授权。

- 查第一阶段收口范围、隔离处理和验收依赖。 [收口执行安排](docs/plans/LP_stage1_closeout.md)
- 查总文献池 V1.0 的纳入规模、候选口径、延期事项和正式验收证据。 [第一阶段正式收口报告](artifacts/LP/stage1_closeout.md) · [V1.0 汇总统计](artifacts/LP/pool_v1.0_statistics.md)
- 查任务顺序、交付要求和工作台状态。 [LP 实施计划](docs/plans/LP_implementation_plan.md)
- 查三维筛选变更、原冻结样本池的沿用决定和评价安排。 [三维变更与评价计划](docs/plans/LP_screening_v2_change_plan.md)
- 查三维评价进度、评分口径、冻结配置和历次运行证据。 [LP-04 文档入口](artifacts/LP/LP-04/README.md)

已安装本地快照的工作区可通过以下命令查看概览。检索和版本参数见 [工作台集成与验证](artifacts/LP/LP-07/workbench_acceptance.md)。

```powershell
uv run --offline --locked --no-sync catalystkb literature pool-overview --version 1.0
```

## 历史方案与原始输入

原始方案存于 [docs/references/](docs/references/)。其中 [CatalystKB 总体设计 V1.3](docs/references/CatalystKB_Codex_开发总体设计_V1.3.md)、[多 Agent 与科研生产优化 V1.1](docs/references/CatalystKB_多Agent开发与科研生产优化方案_V1.1.md) 和 [文献池原始方案 V1.0](docs/references/CatalystKB_文献池处理实施方案_V1.0.md) 用于回溯需求。随仓库留存的 Cat_AI 规划输入包括 [一区论文科研思路](<docs/references/一区论文科研总体思路 v0.1.md>) 和 [第二阶段科研计划](docs/references/Cat_AI_implementaion_plan_stage2_1126.md)。

Scopus 原始 CSV 和 M3 盲评工作簿沿用 `docs/` 下的原文件路径。核查批次来源、许可及复现步骤时，从各阶段证据进入。 [LP-01 复算与指纹](artifacts/LP/LP-01/review_submission.md) · [M3 验收材料](artifacts/K4/M3_acceptance.md)
