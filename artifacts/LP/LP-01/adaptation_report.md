# LP-01 现状核查与方案适配

2026-12-04 · 基线 `16ba48e` 与本轮开始时的工作树，含另有记录的 M4 在途材料。读取本仓库设计、任务、代码和获准的本地登记库。 [专项方案](../../../docs/references/CatalystKB_文献池处理实施方案_V1.0.md) · [研发路线](../../../docs/roadmap.md) · [台账](../../../docs/tasks.yaml)

## 现有功能与专项接入

| 阶段与当前证据 | 可复用机制 | LP 适配和现有缺口 |
|---|---|---|
| K1-01～03 已验收，M1 已验收。本机 SQLite 登记可读 | Zotero 指定分类和本地清单适配，预览、按白名单应用、观察与修订历史、逐资产批准和 SHA-256 校验，按批准范围解析和回查 IR | DOI 目前只作重复提示。Scopus 题录需要批次与行身份、规范化 DOI 逻辑唯一键、DOI 到各源题录及 K1 条目的映射、冲突及处置。题录自有证据锚点，文件资产及 IR 从已获准正文/SI 构建 |
| K2/K3 已验收，M2 已验收 | 离线模拟、Codex 任务及 Responses 冻结/运行/回执重放、结构化候选与原文定位 | 现代码按冻结原文的科研任务、资产和阶段执行，复用请求冻结、校验和审计机制，LP-03 补标题摘要筛选接口、四维判定、冲突路由、批量恢复与 K2/K3 预分配 |
| K4-01 已验收，K4-02/03 各自 `in_review`，M3 已限定验收 | 固定语料、独立原文复核、确定性检查、分母与结果审计、限制用途 | 为 LP-04 定义文献相关性参考和独立测试。既有 K4 质量证据适用于相应科研提取与查询，不支持本批文献筛选精准度或自动放行 |
| K5-01～03 和 M4 首候选本地准入已验收，M4 正式门禁为 `pending` | 不可变 manifest、成员与修订闭包、只读重放、本地更正与撤回验证 | 复用版本思路，LP-06 为文献池编制独立 manifest 和资格视图。K5 科学记录导出与 Cat_AI 消费用途按既有门禁处理 |
| K6-01 为 `planned`、授权 `pending` | 按需扩展的立项方式 | 样本扩容或新的工作台业务在 LP 专项立项。现有 K6 阶段及其授权依原台账 |

主要实现定位

- K1 条目 ID 按 provider、库和外部 item key 建立，源元数据进入 `SourceVersion`，资产按附件 key 和字节指纹独立修订。`_doi` 去常见前缀并小写，`LiteratureRegistry._sync` 仅报告 DOI 重复并保留各源。当前公共 CLI 支持 Zotero/本地清单的 `scan`、`sync`、`history`、`inputs`，其中 `sync` 默认预览。LP-02 应在现有登记架构增加 DOI 与来源关系和批次治理，迁移时先验证旧库只读及原 ID 重放。 [登记代码](../../../src/catalystkb/literature.py) · [登记规范](../../../docs/literature_intake.md) · [CLI](../../../src/catalystkb/cli.py)
- SQLite 登记库只读核对，SQLite 3.50.4，`application_id=1129005617`。实际登记表为 `revisions`、`observations`、`latest`、`scope_versions`，行数分别为 9、9、9、1。使用项目 Python 通过文件 URI `?mode=ro&immutable=1` 查询 SQLite 表与计数，本次读取前后库文件 SHA-256 一致。表结构没有唯一 DOI、题录批次行、AI 筛选或文献池快照语义。新的关系留待 LP-02 后明确迁移策略。附件和科研发布的生命周期分别由原入口处理。 [逻辑结构](../../../docs/database_design.md) · [发布生命周期](../../../src/catalystkb/release_lifecycle.py)
- `offline.run` 有模拟 provider，`prototype_responses.build_request`、`validate_result`、`parse_response` 涵盖冻载荷及结果校验，`prototype_codex` 提供按既定语料准备任务的入口。题录级提示词、版本冲突与可靠的逐 DOI 批次、重试和审核记录需要 LP-03 增补。论文材料的历史真实调用权限绑定既有项目、载荷和运行条件。 [离线及真实入口](../../../docs/plans/K2_K3_offline_plan.md) · [运行端](../../../src/catalystkb/prototype_responses.py) · [Codex 执行](../../../src/catalystkb/prototype_codex.py)
- 当前 CatalystKB 以文件、Git、任务台账和证据管理项目。仓库没有可核验的独立工作台代码或同步配置。另一项目规划提到的工作台不能直接充当 CatalystKB 数据库写入入口。本轮将任务状态、授权和依赖同步到文件化工作台任务视图，既有外部工作台如存在需提供目标。只读 Linear 查询要求重新认证。 [总体设计 V1.3](../../../docs/references/CatalystKB_Codex_开发总体设计_V1.3.md) · [工作台任务视图](../../../docs/plans/LP_implementation_plan.md#工作台任务视图)

## Scopus 只读复算

文件为 `docs/export_f52d56c2-4e16-4a0e-a2a1-c518359e4d70_2026-12-04T063342.968351975.csv`，7,941,783 字节，UTF-8 BOM，23 列。项目 Python 标准库严格 CSV 解析和 PowerShell / .NET 独立复算均得到 2,411 个数据记录，原字节 SHA-256 为 `7c98b8459501cc2424c1556d8fe76486c31c3c9f286a30fd7c1c248fb50acfea`，同 V1.0。

| 步骤 | 本步排除或合并 | 保留 |
|---|---:|---:|
| 原始逻辑行 | 0 | 2,411 |
| 规范化 DOI 空值 | 132 | 2,279 |
| 排除非 Article/Review | 101 | 2,178 |
| 规范化 DOI 分组 | 3 条重复来源行 | 2,175 个 DOI |

带 DOI 的原始记录分布为 Article 2,078、Review 100、Conference paper 69、Book chapter 16、Erratum 7、Note 4、Letter 3、Short survey 2。去重后 2,075 Article 与 100 Review，占原始记录约 90.2%，这些是筛选前候选。只读补查在全部 2,279 条非空 DOI 中发现 2,276 个唯一 DOI，重复也仅见以下三组，无新增跨类型重复。合格类型记录中 192 条 DOI 原值发生规范化变化。2,178 个 DOI 字符串均通过本地形态检查，注册未验证。

| DOI | CSV 数据行号（从 1 开始，表头不计） | 观察与处理 |
|---|---|---|
| `10.3866/pku.whxb202007089` | 1164、1401 | 双语题名并伴随摘要和来源字段差异。保留原始两版及精确证据归属 |
| `10.3866/pku.whxb202009101` | 1201、1478 | 题名大小写、来源标题等不同。保留两条映射 |
| `10.1039/b105235g` | 2144、2213 | 分别涉及 Pt 柱撑黏土催化剂、Ga 促进铜基甲醇合成，作者和摘要均有差异。保留一个候选身份和两条题录，待授权来源确认归属 |

合格类型记录中 3 个 DOI 缺摘要，均为 `[No abstract available]`，原始池缺摘要共 12 条。35 条 2027 年卷期记录全部通过确定性过滤，对应 35 个 DOI。当前导出没有关键词字段。检索式、查询日期和参数需实际记录，许可与覆盖边界另确认。 [复算脚本](verify_scopus.py) · [机器可读结果](scopus_baseline.json)

## 需要决策的范围

- 项目已有的来源修订与 LP DOI 身份职责不同。按协议保留两种身份映射，LP-02 对数据库迁移、应用内单写者、事务与重放补验。
- 对有问题的 DOI，题录冲突与载荷失败均留痕。真实来源核验与导出许可按获准范围办理。标题摘要只能用于文献相关性，不能代替科研原文证据。
- 质量阈值、参考判定责任、样本规模、全量许可及工作台目标的确认项汇总于专项计划。 [待确认清单](../../../docs/plans/LP_implementation_plan.md#需要用户确认)
