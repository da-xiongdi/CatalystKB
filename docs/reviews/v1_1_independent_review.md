# V1.1 落地独立审核

2026-11-30 · 基线 `a621123cda80d1e73be5e27379aeb380ea4d5f16`。依据 V1.1、`AGENTS.md`、阶段授权、任务台账及实际工作区差异独立核对。本席继承主会话配置，工具无独立的后端模型及档位遥测。运行仅使用本地项目环境、合成预览及固定测试夹具。

| 初审问题及影响 | 定向复验 |
|---|---|
| 决策日志曾把 `gpt-6-luna` 写成不在当前选择器中，可能误挡后续模型辅助工作。工具描述实际列出该模型。 | 日志已改为记录显式席位请求获接受、合成探针完成及遥测限制。真实文献载荷许可、运行 API、预算与科研质量仍按各自范围确认。见 [落地决策](../decision_log.md#v11-差异与落地决策)。 |
| K1 计划把 K0-04 质量草案列为执行依据，总体设计未限定 V1.3 的引用范围。旧的多小时、双人标注和人工发布流程可能被再次采用。K1 还笼统写作真实覆盖及许可待核。 | K1 已指向现行抽检口径，总体设计已注明 V1.3 的历史用途。四份正文 PDF 和一份 DOCX SI 的已核实本地范围，与待核 PDF SI、真实 IR 结构缺口和新增用途许可已分别说明。见 [K1 计划](../plans/K1_implementation_plan.md)、[总体设计](../project_design.md#设计输入)。 |
| 初稿未明确 Luna 辅助阅读待执行时 M1 受限范围能否提交，可能卡住已获准的本地工程交付。 | 计划现已明确，获准真实 IR 与原文定位须有工程核验、独立复验和限时抽检证据方可提交 M1。真实 Luna 双通道能力由获准的 M2 实证。K1-03 仍为 `planned`，M1 尚待验收，K2 及以后授权仍待确认。见 [K1 门禁](../plans/K1_implementation_plan.md#门禁)、[任务台账](../tasks.yaml)。 |

两条主线均有可追溯落点。开发端复用既有任务台账、按需独立审核和定向整改。科研端规定开发抽检同篇累计最多 10 分钟，生产无常规人工审核。覆盖清单须在候选不可见时从原文形成，纠错生成新修订并重验，自动放行绑定当前修订、独立核验、确定性检查及获准用途。M2–M4 依次补实证、质量策略和双方联调证据。复验未见阻碍本轮文档及规划落地的实质问题。见 [开发管理](../project_management.md)、[总体设计](../project_design.md#科研生产工作流)、[交换契约](../exchange_contract.md)、[阶段路线](../roadmap.md)。

## 独立运行

- 项目解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13。`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。
- `uv run --offline --locked --no-sync python -m pytest -q -p no:cacheprovider` 退出 0，49 项通过。其中独立先跑 `tests/K0 tests/offline`，34 项通过。
- `uv run --offline --locked --no-sync catalystkb validate-preview artifacts/K0/K0-03/preview-final` 退出 0。用同一 CLI 的 `validate` 检查 `preview-final/package` 亦退出 0。整改前 `preview/package` 和 `preview-v2/package` 均退出 1，原因是包标识与 manifest 内容不匹配。原记录已注明这两份是开发快照，M0 验收使用 `preview-final`。见 [K0 整改记录](../../artifacts/K0/K0-03/remediation.md)、[K0 验收](../../artifacts/K0/K0-03/offline_acceptance.md)。
- `git -c core.safecrlf=false diff --check` 退出 0。`git diff --name-only -- src tests artifacts pyproject.toml uv.lock` 无输出，冻结的机器契约和夹具在本轮差异中保持原版。

本轮证据覆盖文档和历史合成基线的兼容性。真实 IR、论文模型辅助阅读及提取、自动质量放行、受众证据可达性与 Cat_AI 实际消费仍各待对应阶段运行和验收。
