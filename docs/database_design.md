# CatalystKB 数据库逻辑设计

版本 0.2 · 2026-11-30 · 更新生产自动核验的逻辑设计。K0-02 的合成冻结及验收证据按原版本留存。

## 科研需求与数据粒度

| 需求 | 逻辑路径与验收条件 |
|---|---|
| S6 按相同测试取多性能 | `SampleState → ReactionTest → ConditionPoint → Observation → MetricDefinition`。对比同时核查取样窗口、单位和分母。 |
| S6 追踪合成与材料性质 | `Formulation → SynthesisBatch → Sample → SampleState`。步骤携带有序条件与前驱体。表征观测绑定测试事件、方法和状态。 |
| S7 计算条件化知识 | `Claim → ClaimParticipant/ApplicabilityCondition → Entity`，以 `ClaimEvidence` 解析立场、证据权重依据和适用条件。 |
| S8 冷切分及隐藏评价标签 | 发布提供配方签名版本、同族来源、重复/衍生映射和使用时点，支持限制知识语料与独立标签。 |
| S9/S10 设计和反馈 | 区分计划与实例，保留本地来源、批次、状态、真实重复及反对证据。计划对象和本地反馈工作流后移。 |

```mermaid
erDiagram
    SOURCE ||--|{ SOURCE_VERSION : versions
    SOURCE_VERSION ||--o{ ASSET : includes
    ASSET ||--o{ EVIDENCE : locates
    SOURCE_VERSION ||--o{ SAMPLE : names
    ENTITY ||--o{ FORMULATION_COMPONENT : identifies
    FORMULATION ||--o{ FORMULATION_COMPONENT : specifies
    FORMULATION o|--o{ SYNTHESIS_BATCH : targets
    FORMULATION o|--o{ SAMPLE : assigned_to
    SOURCE_VERSION ||--o{ SYNTHESIS_PROTOCOL : reports
    SYNTHESIS_PROTOCOL ||--o{ PROTOCOL_SAMPLE : scopes
    SAMPLE ||--o{ PROTOCOL_SAMPLE : references
    SYNTHESIS_BATCH o|--o{ SYNTHESIS_STEP : orders
    SYNTHESIS_PROTOCOL o|--o{ SYNTHESIS_STEP : orders
    SYNTHESIS_STEP ||--o{ STEP_INPUT : consumes
    ENTITY o|--o{ STEP_INPUT : identifies
    SYNTHESIS_BATCH o|--o{ SAMPLE : produces
    SAMPLE ||--o{ SAMPLE_STATE : has
    SAMPLE_STATE o|--o{ SAMPLE_STATE : precedes
    SAMPLE_STATE ||--o{ CHARACTERIZATION_RUN : characterized
    SAMPLE_STATE ||--o{ REACTION_TEST : tested
    REACTION_TEST ||--o{ CONDITION_POINT : contains
    CONDITION_POINT ||--o{ FEED_COMPONENT : feeds
    ENTITY o|--o{ FEED_COMPONENT : identifies
    CONDITION_POINT o|--o{ OBSERVATION : captures
    CHARACTERIZATION_RUN o|--o{ OBSERVATION : captures
    METRIC_DEFINITION ||--o{ OBSERVATION : qualifies
    OBSERVATION ||--o| DERIVATION : derived_by
    DERIVATION ||--|{ DERIVATION_INPUT : binds
    SOURCE_VERSION ||--o{ CLAIM : asserts
    CLAIM ||--o{ CLAIM_PARTICIPANT : includes
    ENTITY o|--o{ CLAIM_PARTICIPANT : identifies
    CLAIM ||--o{ APPLICABILITY_CONDITION : constrains
    CLAIM ||--o{ CLAIM_EVIDENCE : cites
    EVIDENCE ||--o{ CLAIM_EVIDENCE : supports_relation
    EVIDENCE ||--o{ FIELD_EVIDENCE : supports_field
```

观测在 `ConditionPoint` 与 `CharacterizationRun` 中精确归属其一。草稿可保留未决候选。发布的 `Observation` 和论断的当前修订须绑定独立原文核验与程序校验，并通过所用质量策略、来源闭包与用途许可检查。配方下的实测组成沿表征观测与样品状态记录，配方目标组成可绑定批次和样品。`IdentityLink` 表达来源内别名、跨来源匹配、重复类型及近重复，默认保留关系，不自动折叠实体。`ClaimRelation` 表达语义冲突或引用关系，关联理由可复核。

```mermaid
erDiagram
    RECORD ||--|{ RECORD_REVISION : has
    RECORD_REVISION o|--o{ RECORD_REVISION : supersedes
    RECORD_REVISION ||--o{ FIELD_EVIDENCE : justified_by
    RECORD_REVISION ||--o{ DERIVATION_INPUT : supplies_field
    RECORD_REVISION ||--o{ SOURCE_DEPENDENCY : depends_on_source
    SOURCE_VERSION o|--o{ SOURCE_DEPENDENCY : upstream_source
    RUN o|--o{ RECORD_REVISION : produces
    RECORD_REVISION ||--o{ REVIEW_DECISION : reviewed
    RELEASE ||--|{ RELEASE_MEMBER : includes
    RECORD_REVISION ||--o{ RELEASE_MEMBER : pins
```

`Record`/`RecordRevision` 是稳定身份和版本的逻辑索引。随 K0 样例比较每类带修订的实体表与共享索引的实现成本，保持有外键约束的可解析引用。证据共享表按 `revision_id` 与 `field_path` 绑定观测、样品、工况等具体字段。论断证据绑定论断修订，额外记录立场和来源性质。来源资产与证据锚点均不可变。合成步骤恰属一个实际批次或来源版本下的共用制备方案。方案与样品用 `ProtocolSample` 关联。派生观测恰有一个派生定义及至少一项输入，输入可绑定其他观测或任意记录修订中的具体量字段。相关主键、外键、索引及精度见 [数据字典](data_dictionary.md)。

## 身份、条件与科学门禁

1. 分配稳定 UUID 给来源、配方、合成批次、样品、状态、实验与观测。文件使用 SHA-256。优先用 DOI 聚合同一作品的来源记录，版本、勘误、预印本及附件按证据关联和归入来源族。无 DOI 可按本地命名空间建档。相同配方的两批、不同处理状态、重复测试或路线不同的样品均独立存在。配方签名基于有版本的组分、基准和精度。只作候选归组，未知比例和基准采用未决处理。
2. 样品身份用来源版本、原名及上下文区分同名异物。已知批次才关联 `batch_id`，未知批次以空引用与原因保存。已确认适用于样品集合的共用制备步骤可登记样品范围和协议引用，批次仍待识别。审阅者可确认同一实验别名，修订和映射保留旧 ID 可追踪。
3. 状态保留新鲜、活化/预处理、原位、测后和未知及前序关系。连续工况点属于原测试，条件点包含序号、时间或区间、稳态及变化信息。平行、连续、独立合成/测试复验和数据转载采用不同的身份关联类型。需要置信判断时保留证据和审核状态。
4. 科学论断记录支持对象、作用方向、原文语义、证据类别和条件分组。组内条件用 AND，组间用 OR。上下文和单位基准明确时可进行数值匹配，缺项返回未知。有证据的无效、反对及不适用分别表达。对同上下文的相冲突论断保留独立身份和证据，作者推测作为可核验的陈述记录。作者措辞、许可范围、来源日期、知识可用时点及证据缺失会影响消费用途。
5. 数值原文不可覆写。只有定义和基准兼容时才换算。显式区间、不等式、检测限、近似及误差保留。可推导收率或 STY 需要真实、同时点、相容的输入，完整公式及单位链。派生图无环，保留输入修订、假设和匹配依据。出现冲突先标记，等待复核。

## 修订、快照与演进

来源资产、IR、候选及正式修订都可按各自指纹追踪。解析、提取、核验、修正和确定性校验各记录运行 ID、输入与输出哈希、工具/schema/提示词和规则版本。复用 `ReviewDecision` 记录自动质量决定及所依据的独立核验和程序校验。修正生成新修订并重验，保留前修订和决定。开发人工抽检只标记明确查过的范围，保留单独的质量评价证据。发布快照按稳定 ID 固定当前修订及所依赖成员（包括证据、指标定义、来源、派生输入）。需要旧修订作为依赖时标为 `dependency_only`，且遵守当前包的权限和来源范围。当前成员和历史依赖都能按固定修订解析。回滚通过显式撤回并重新指向已经验证的快照。在新版本中更正、排除或撤回记录，同时保存历史影响。后续按版本迁移逻辑 schema，回归查询、已发布包和重放。收回许可时按约束限制访问，记录撤回及受影响发布。

## 查询与最小夹具用例

以下均为合成设计验收数据，无实际科研结论。K0-02 逐例落成正负夹具并给出期望实体、许可和出包结果。

| 查询或校验 | 合成输入及期望结果 |
|---|---|
| 同一工况目标联查 | 样品 `S1` 的 `T1/P1` 上 CO₂ 转化率 `20%` 和甲醇碳选择性 `50%` 有同一时窗和口径，可记录派生 `10%` 碳收率及两输入。`T1/P2` 的选择性独立。时窗不兼容或选择性分母不明时保留原记录，阻止推导。 |
| 审计独立配方与批次 | `F1` 的 `B1/S1`、`B2/S2` 同配方不同批次。`S3` 批次未报告。计数分别给出三样品、两可辨批次和一未知。配方分组为 `F1`，未知批次不会计为新批次。 |
| 按信息可用期过滤 | `S1/activated` 的计划条件和 `S1/spent` 的 BET 实测值进入各自查询类型。候选设计视图排除测后 BET。 |
| 限定知识与保留相反证据 | 两条测试论断对同一相态范围内的功能给出相反的定性判断，都有证据。中性查询返回两条和条件，范围未知者匹配结果为未知。证据空的候选不得进入正式知识包。 |
| 未决身份、有证据的零与检测限 | 表名无法对回样品的原文值进入暂缓。`0` 按证据保存，`<0.1` 保存上界和限定符，空白格只据原文标记原因。 |
| 跨版本证据复核与知识过滤 | 同一来源版本系列的 SI 读数修正后创建新观测修订。旧包保留旧值和来源位置，正式 K5 重放时校验闭包。严格盲测排除目标来源族及引用其目标结论的旁源知识。 |

依据 [总体设计 §3、7](references/CatalystKB_Codex_开发总体设计_V1.3.md) 与 [第二阶段科研计划 §3–6](references/Cat_AI_implementaion_plan_stage2_1126.md)。


### K0 合成关系子集

离线冻结已实证来源内样品、状态、反应、工况与观测修订，以及局部证据、科学派生和来源检查。逻辑模型中的其余实体、完整字段和生产迁移按后续实证评审。 [K0 冻结](../artifacts/K0/K0-02/freeze.md)
