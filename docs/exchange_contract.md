# CatalystKB 与 Cat_AI 交换契约草案

版本 0.1 · 待 K0 技术冻结与双方联调确认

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

正式包中的关键实验字段至少有一条字段证据边，论断至少有一条可复核的论断证据边。发布的实验观测及论断须有指向同一修订的最终接受审核摘要。引用闭包和原文可核验性分别判定。可定位但无有效权限时只可能通过结构检查。接受证据还需通过受众视角下的权限与可达性核验。K0 夹具覆盖受限 SI 有可用授权通道、元数据有权但原件不可达、修订指错、间接知识引用越界和派生缺输入等正反例。

### 验收与反馈

消费端导入前验证 manifest、逐文件哈希、行数、schema、引用闭包、来源过滤和访问条款，记录 `release_id` 与 manifest 哈希、输入成员、映射版本、排除原因及导入版本。K5 用合成包测试损坏与缺引用，再联合读取获准的小规模真实包。无联合读取证据时，将接口自测和联合验收分别记录。纠错/补数反馈记录 `feedback_id`、发布/修订 ID、问题字段与类型、来源或定位、建议及优先级，最小化携带原文和个人信息。CatalystKB 核验后回传处置状态和新修订引用。历史包按原 ID 留供重放。

## 使用边界与评价独立性

- 可消费字段以 `payload.field_availability` 记录生效的 JSON Pointer，例如计划工况的 `/planned_temperature` 与实际温度的 `/temperature` 可分别标记。嵌套量或数组用明确路径或为作为整体消费的复合字段登记，缺标默认 `unknown`，无对象级自动继承。设计前视图只放有证据表明可提前得到、且经许可的值。派生链取所有输入的最晚阶段及日期，未知或依赖不闭合时排除。外部知识另检查来源可用日、证据链和冻结语料政策。特征资格由 Cat_AI 定稿。
- 向消费方提供可复查的来源族、DOI、文本/附件版本、近重复和共同配方/批次/复测关系。相同配方的不同实验可以各自发布，以共同分组线索防止跨折。对互相衍生、重现或疑似近重复对象保留关联和未决状态。
- `scope_id` 对应消费侧批准并冻结的允许与排除清单，分别约束实验和知识分区。按独立 DOI、来源族、近重复链接、时间精度及派生/引用闭包检查。评估文献中的文句、事后表征、排序、结论和间接引用亦可能携带标签，限制同样覆盖提取、检索、编码、人工复核和派生输入。使用 `SourceDependency` 记录与条目实质相关的直接转引、数据转载、计算输入或外部检索依据，并沿关联项遍历来源闭包。来源、引用或日期未决而影响独立资格的记录隔离。
- 输出两个可审计视图用于严格盲测：训练/知识输入可见包与评价托管方持有的标签包。评价文献、SI 或结论在训练/知识输入包与运行上下文中均隔离。若协议允许仅提供评价配方或计划工况，由评价方单独提供最小输入视图，报告独立的使用场景。S5 已观察成员仅做历史衔接和探索，外部预训练污染风险由 Cat_AI 披露。
- 探索语料、提取质量盲评语料、Cat_AI 确认性评价分别登记用途，记录访问历史、冻结指纹和来源范围。允许的交集由协议依据用途和角色明确批准。Cat_AI 负责训练侧限定的编码、插补、调参与评价统计。发布审查与独立评价资格是两项检查。

据 [Cat_AI 第二阶段计划 §3–6](Cat_AI_implementaion_plan_stage2_1126.md) 和 [一区论文思路 §4、6](<一区论文科研总体思路 v0.1.md>)。


### K0 合成自测

K0 预览按类型映射出包并使用 `synthetic_only` 用途范围，固定合成 schema 和成员版本。内嵌派生输入、文本条件和模拟授权解析只供 K0。Cat_AI 交换版本须在后续联合评审及实测中确认。 [K0 冻结](../artifacts/K0/K0-02/freeze.md)
