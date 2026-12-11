# CatalystKB 与 Cat_AI 交换契约草案

生产逻辑草案 · 2026-11-30 · 自动质量证据拟纳入 K5 版本评审。K0 合成 0.1 已冻结。

## 交付与消费

CatalystKB 发布只读实验与知识记录、证据索引、安全可交付的来源元数据和使用限制。Cat_AI 校验发布包完整性，记录消费版本和实体映射，独立冻结目标资格、特征、分组和研究快照。S6-01 提交补数需求和指标基准，S7-02 提交知识类型、条件、证据需求，S8-01 提交来源隔离与可用时点规则。冻结实验定义与特征资格由 Cat_AI 完成。

| 逻辑成员 | 主粒度及用途 |
|---|---|
| `sources.jsonl`、`assets.jsonl` | `Source`、`SourceVersion` 归来源文件，`Asset` 归资产文件。保留来源族、日期、许可、可见范围、获取方式及指纹。近重复通过 `IdentityLink` 关联。 |
| `materials.jsonl`、`synthesis.jsonl` | `Entity`、`Formulation`、`FormulationComponent`、`Sample`、`SampleState`、`IdentityLink` 归材料文件。`SynthesisBatch`、`SynthesisProtocol`、`ProtocolSample`、`SynthesisStep`、`StepInput` 归合成文件。 |
| `experiments.jsonl` | `CharacterizationRun`、`ReactionTest`、`ConditionPoint`、`FeedComponent`。取样时点随相应条件点、表征或观测记录。 |
| `metrics.jsonl`、`observations.jsonl` | `MetricDefinition` 归指标文件。`Observation`、`Derivation` 和 `DerivationInput` 归观测文件，保留输入修订、字段路径和获取时点。 |
| `claims.jsonl` | `Claim`、`ClaimParticipant`、`ApplicabilityCondition`、`ClaimRelation`、`ClaimEvidence` 分别发为类型化记录。 |
| `evidence.jsonl`、`provenance.jsonl` | `Evidence` 和 `FieldEvidence` 归证据文件。`SourceDependency`、`Run` 和获准的 `ReviewDecision` 摘要归追溯文件，提供出包记录所依赖的来源及审核依据。 |
| `manifest.json`、`schemas/`、`vocab/`、`changelog.md` | 包级数据、知识、契约与模式版本、查询/过滤条件、来源范围及许可、文件相对路径/字节数/行数/哈希、前版、生成时间与质量审批引用。词表、单位、基准和派生规则的版本与文件哈希一并固定。 |

文件使用 UTF-8 JSON Lines。每行外层包含 `record_type`、`id`、`revision_id`、`member_role` 及类型化 `payload`。这个外层承载 `Record`、`RecordRevision` 和 `ReleaseMember` 的消费标识，类型化 payload 承载科学字段。对象关系用包含前三项的复合引用。每个 `(record_type, id)` 最多一个 `current` 修订，旧修订可作为 `dependency_only` 共同发布，仅供追溯。旧修订也要通过许可及来源过滤。`supersedes` 等历史元数据若未包含在包内，标为外部历史引用，禁止用作本发布的科学数据依赖。`ReviewDecision` 摘要必须指向确切受审修订，记录核验状态、时间、角色、证据依据和审阅日志引用，省去身份及受限理由文本。

可复核数值使用十进制文本，保留范围和限定符。schema 与词表版本随包走。破坏性改动递增契约主版本并记录迁移。消费者拒收未支持的主版本。宽表如需提供，按 `condition_point_revision_id` 和明确的指标口径构建，保留源观测引用。同指标多观测须按明确策略选择或报告歧义。CSV/Parquet 是可选研究视图。

按受众核准的许可发证据资产内容，或仅发布获准的资产 ID、哈希、稳定定位及授权复核路径。遇受限内容时 `access_mode` 取 `redistributable_payload` 或 `authorized_resolver`。后者要求包内保留可解析的资产元数据、受控定位和已验证的复核通道，原件留在 CatalystKB 或许可方。若受众权限连定位元数据也无法覆盖，或许可范围内无法复核，隔离该证据及依赖记录。manifest 的限制与排除计数也按观众权限发布。

### 引用校验

以下字段名为 K0 机器契约的起点。`*_ref` 保存复合引用，字段路径相对于目标 `payload`，发布时必须可解析。所有已填写的科学依赖和标成必选的边都要闭合。可空依赖必须满足相应缺失语义。绕过条件校验、来源限制或审查的未知关联不能进入对应科研视图。

| 子记录 | 必选引用及条件 |
|---|---|
| `SourceVersion`、`Asset`、`Evidence` | 分别引用 `source_ref`、`source_version_ref`、`asset_ref`。证据资产哈希与资产记录一致。 |
| 材料、制备、样品状态、实验 | `FormulationComponent` 引用配方及实体。批次、样品与方案引用来源版本。步骤引用方案或批次且恰一，`ProtocolSample` 引用方案和样品，`StepInput` 引用步骤。状态引用样品，表征/反应引用状态，工况引用反应，进料引用工况。样品的未知配方/批次保留空引用及原因。 |
| `Observation`、`Derivation`、`DerivationInput` | `Observation.metric_ref` 指向指标修订，`point_ref`、`characterization_ref` 恰填其一。`Derivation.output_ref` 指向派生观测，`DerivationInput` 的 `derivation_ref`、`input_ref`、`field_path` 固定定义、输入修订和量字段。拒绝循环、缺输入、路径失效和歧义基准。 |
| `Claim` 及从属记录 | `Claim.source_version_ref` 必填。参与者、条件、证据边引用 `claim_ref`，证据边另填 `evidence_ref`。类型化实体引用在解析时固定修订，未解析范围显式保留。`ClaimRelation` 以 `from_claim_ref` 和 `to_claim_ref` 指定有方向关系。 |
| `FieldEvidence`、`IdentityLink`、`SourceDependency`、`ReviewDecision` | 字段证据需 `target_ref`、`field_path` 和 `evidence_ref`。身份链接需两个对象及其证据。来源依赖必须定位 `target_ref` 和上游 `source_version_ref`，未决上游进入限制处理。审核摘要引用目标修订与相应证据。可选 `run_ref` 一旦公开必须能解析到已许可的运行元数据。 |

正式包中的关键实验字段至少有一条字段证据边，论断至少有一条可复核的论断证据边。发布的实验观测及论断须带同一修订的最终质量放行摘要，追溯到适用策略、独立原文核验及确定性检查。正式生产采用自动质量决定。摘要按受众许可披露方式和必要的策略及证据引用，引用闭包和原文可核验性分别判定。可定位但无有效权限时只可能通过结构检查。放行证据还需通过受众视角下的权限与可达性核验。K0 夹具覆盖受限 SI 有可用授权通道、元数据有权但原件不可达、修订指错、间接知识引用越界和派生缺输入等正反例。

K5 优先复用成员封装和 `ReviewDecision`，以双方版本评审确定自动核验摘要字段和兼容方式。先验证冻结或已验收的旧包可用对应版本重放，再验证新版生产包对旧决定、错误修订、缺核验运行、策略范围不符和证据不可达的处理。新增语义和无法兼容的变化使用明确的版本或显式迁移，旧决定保留原出处和含义。K0 正式合成基线为 `preview-final`，此前预览按其运行版本留作整改过程证据。 [冻结和验收](../artifacts/K0/K0-03/offline_acceptance.md#最终验收记录)

### 验收与反馈

消费端导入前验证 manifest、逐文件哈希、行数、schema、引用闭包、来源过滤和访问条款，记录 `release_id` 与 manifest 哈希、输入成员、映射版本、排除原因及导入版本。K5 用合成包测试损坏与缺引用，再联合读取获准的小规模真实包。无联合读取证据时，将接口自测和联合验收分别记录。纠错/补数反馈记录 `feedback_id`、发布/修订 ID、问题字段与类型、来源或定位、建议及优先级，最小化携带原文和个人信息。CatalystKB 核验后回传处置状态和新修订引用。历史包按原 ID 留供重放。

## 使用边界与评价独立性

K1 本地 Document IR 0.2 延续来源和资产的复合引用、资产哈希及多片段证据。PDF 使用物理页坐标或原生文本跨度，DOCX 使用 OOXML 节点。K0 合成 0.1 按原冻结契约重放。本地 IR 的证据定位版本和读取方式见 K1 登记文档，生产交换继续以 K5 发布契约为准。 [本地接口](literature_intake.md#k1-document-ir)

K2/K3 离线原型 `0.1-offline` 使用同一来源修订及现有证据定位，输出范围为 `private_engineering_only`。记录类型为来源切片候选及其固定夹具比对结果，来源行 ID 与样品实例的科研判断各自保留。 [本地原型接口](plans/K2_K3_offline_plan.md#离线切片)

- 可消费字段以 `payload.field_availability` 记录生效的 JSON Pointer，例如计划工况的 `/planned_temperature` 与实际温度的 `/temperature` 可分别标记。嵌套量或数组用明确路径或为作为整体消费的复合字段登记，缺标默认 `unknown`，无对象级自动继承。设计前视图只放有证据表明可提前得到、且经许可的值。派生链取所有输入的最晚阶段及日期，未知或依赖不闭合时排除。外部知识另检查来源可用日、证据链和冻结语料政策。特征资格由 Cat_AI 定稿。
- 向消费方提供可复查的来源族、DOI、文本/附件版本、近重复和共同配方/批次/复测关系。相同配方的不同实验可以各自发布，以共同分组线索防止跨折。对互相衍生、重现或疑似近重复对象保留关联和未决状态。
- `scope_id` 对应消费侧批准并冻结的允许与排除清单，分别约束实验和知识分区。按独立 DOI、来源族、近重复链接、时间精度及派生/引用闭包检查。评估文献中的文句、事后表征、排序、结论和间接引用亦可能携带标签，限制同样覆盖提取、检索、编码、人工复核和派生输入。使用 `SourceDependency` 记录与条目实质相关的直接转引、数据转载、计算输入或外部检索依据，并沿关联项遍历来源闭包。来源、引用或日期未决而影响独立资格的记录隔离。
- 输出两个可审计视图用于严格盲测：训练/知识输入可见包与评价托管方持有的标签包。评价文献、SI 或结论在训练/知识输入包与运行上下文中均隔离。若协议允许仅提供评价配方或计划工况，由评价方单独提供最小输入视图，报告独立的使用场景。S5 已观察成员仅做历史衔接和探索，外部预训练污染风险由 Cat_AI 披露。
- 探索语料、提取质量盲评语料、Cat_AI 确认性评价分别登记用途，记录访问历史、冻结指纹和来源范围。允许的交集由协议依据用途和角色明确批准。Cat_AI 负责训练侧限定的编码、插补、调参与评价统计。发布审查与独立评价资格是两项检查。

据 [Cat_AI 第二阶段计划 §3–6](references/Cat_AI_implementaion_plan_stage2_1126.md) 和 [一区论文思路 §4、6](<references/一区论文科研总体思路 v0.1.md>)。


### K0 合成自测

K0 预览按类型映射出包并使用 `synthetic_only` 用途范围，固定合成 schema 和成员版本。内嵌派生输入、文本条件和模拟授权解析只供 K0。Cat_AI 交换版本须在后续联合评审及实测中确认。 [K0 冻结](../artifacts/K0/K0-02/freeze.md)

### K5-01 本地查询与只读快照

`0.2-local` 使用既有成员封装，业务成员为原文报告的 `ReportedMeasure` 和有证据范围的 `ScopedClaim`。前者保留实测或预测角色、原单位、条件及窗口，A03 的原报比值以分子和分母字面成对保存。后者保留原文支持的主体、适用条件、归属及限制。用途限 `m3-a01-a03-local` 的 `local_exploration`。

原文源版本、资产、证据位置、字段证据和核验摘要在包内闭合。发布记录的内容摘要绑定到固定投影及对应的上游记录、独立核验和修订组件。资产通过项目 K1 本地登记解析，重放校验原件 SHA-256、已登记许可、Document IR 与物理页；A01 原表的原生坐标与解析单元格基准分别标明。摘要保留源位置及必要核验指纹，正文、原件路径和受限核验理由由本地审查环境保管。

`catalystkb release build` 在本机项目状态目录构建内容寻址包，使用 `release_id` 命名。相同投影可重建为相同字节与 ID。查询和解析入口先重放包，再按来源、记录键、量值类型、指标或主体及完整原文条件精确筛选。发布快照的数值按登记的原单位核对。历史 `0.1` 包通过 `release validate` 转交 K0 校验器；`0.2-local` 的本地重放依赖已登记原件和项目冻结输入。

K5-02 已实测 Cat_AI 通过 `ingest --adapter catalystkb-local --purpose local_exploration` 读取指定 `0.2-local` 发布。入口校验获准 manifest 和全文件指纹，绑定来源和证据到精确修订，写入独立本地探索库。消费记录按 `release_id` 和成员复合标识保存。重复导入复用已验证发布。正式交换、训练和评价资格按对应任务授权和评审执行。 [发布验证](../artifacts/K5/K5-01/release_validation.md) · [联调报告](../artifacts/K5/K5-02/cat_ai_joint_validation.md)

### M4 首候选本地验证契约

`0.3-m4-local` 的真实候选范围为 `m4-a01-a03-local`，用途为 `local_exploration`，受众限两项目本地联调人员。原有 K5-02 成员版本和科学内容照原样保留。源白名单限冻结的 A01/A03 两个 DOI 及包内精确来源修订。原件由已有权限的 CatalystKB 本机操作者使用 K1 登记复核。包内交付资产指纹、获准定位和 `access.json` 的逐证据修订解析结果。按 `m3-model-crosscheck-0.1` 既有放行规则核对同修订独立核验、确定性检查、字段证据、投影及来源闭包。每条接收记录仅限本地探索，排除于特征、训练与评价资格。核验执行记录和原件分别沿用现有项目权限。

新 manifest 固定受众、用途、来源白名单、证据访问方式、版本、前版 ID 和 manifest 哈希，以及完整逐文件清单。包内 schema 描述候选 manifest 及成员，词表沿用原报单位和精确匹配规则。`changes.json` 记录首版重封装或合成版快照的变更。`access.json` 由出包端通过登记原件指纹和定位回查生成，消费端按精确证据/资产修订核对。真实包由消费端固定可信 manifest，拒收其他指纹及不符用途。

同一候选封装的合成生命周期使用 `m4-synthetic`、`synthetic_only`、独立来源标识及合成核验规则，由调用方显式指定夹具 manifest 哈希，并写入独立合成库。新版本绑定当前父发布 ID 和哈希，完整快照经验证后原子写入。更正保留逻辑 ID 并新增修订，撤回同步移除独占追溯依赖。已存旧版按自身指纹回读。备份以外部检查点校验发布身份、哈希与目录内容。同一候选的反馈演练传递精确修订和字段、定位引用及处置回执。

### K5-03 合成生命周期验证

`catalystkb release lifecycle` 以冻结 K0 `0.1` 包和固定 manifest 哈希作为基线。`k5-03-synthetic-1` 增量带 `synthetic_only`、父发布 ID、父 manifest SHA-256、目标复合引用、简要理由及更正或撤回内容。更正保留记录 ID 并更换修订。一次增量校验完整当前视图，受影响的字段证据、派生及来源关系随更正或撤回同步处理。提交通过事务追加。历史由 K0 基线和逐版日志重放。`replay` 可按发布 ID 选择版本，以调用方保存的 manifest SHA-256 核验结果。备份恢复依赖基包、日志备份及预先留存的检查点。该入口适用 K5-03 本地合成验证，真实包消费沿用已批准契约。 [验证报告](../artifacts/K5/K5-03/replay_and_recovery.md)

### M4 同账号正式只读查询

`0.4-m4-query`、`m4-a01-a03-formal-local`、`structured_source_query` 是获准的同账号本机查询契约。独立包内 `admissions.json` 含 51 个自动决定，逐项绑定基线科学、来源、历史审核和证据修订及两个核验运行。manifest 固定决定文件指纹、生产策略指纹、批准记录、账号摘要及精确父包。父包 `0.3-m4-local` 提供 546 个成员，数据和科学修订沿用原包。正式回执单独绑定新发布 ID、manifest 哈希和当前账号的 87 个证据访问核对。

Cat_AI 在本机信任配置中固定获准账号、正式 manifest 和独立回执的哈希，消费和查询前调用 CatalystKB 在同一 Windows 身份下回查两份登记原件及定位。批准配置缺失或关闭、身份不符、带入旧策略或错修订、证据失效时拒收。正式消费目录与研究库分开，查询从对应正式快照只读检索已批准的字段和精确条件。51 条仅供获准的本机只读查询。生产外部受众、特征、训练和评价按各自批准执行。 [授权](decision_log.md#m4-同账号正式只读查询授权) · [生产规则](../artifacts/K5/M4/production_admission_policy.md)
