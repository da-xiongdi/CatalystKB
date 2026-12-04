# CatalystKB 实验数据与科学知识数据字典

版本 0.2 · 逻辑字段候选，更新生产自动核验与修订。K0 的合成 schema 与夹具按原版本冻结。带 `*` 为该记录存在时的必填项。P0 指底座首期覆盖，字段值可因证据缺失而缺省，前提是带相应原因。P1+ 随科研需求扩展。

## 通用类型与取值

| 类型/字段 | 定义及约束 |
|---|---|
| `id`, `revision_id` | UUID。稳定逻辑身份与不可变修订分开。外部引用带记录类型、稳定 ID、修订 ID，包内唯一解析。 |
| `source_at` / `date_precision` | ISO 8601 日期或时间（有时区）。精度 `year/month/day/instant/unknown`。日期不足以判定截止时不可直接判入训练可见范围。 |
| `quantity` | `raw_literal*`、`raw_unit`、`value_kind*`、`value`、`lower`、`upper`、`uncertainty`、`canonical_unit`、`basis`、`conversion_rule_id`、`normalization_status*`。原始文字保留，未标准化量标出原因。数值采用十进制表达，比较和换算保留可核验精度。 |
| `value_kind` | `exact/approx/range/lt/le/gt/ge/below_detection/missing`。证据中的测量点值用 `exact` 表示其报告形式，误差另记。范围记录端点与开闭。检测限保留阈值，无法识别阈值时保留原文和原因。 |
| `missing_reason` | `not_reported/unparseable/identity_unresolved/not_applicable/not_measured/withheld/unknown`。原文存在而定义不明由基准或定义状态表达。空值不能表示零。原文有证据的 `0` 保持数值零。 |
| `normalization_status` | `normalized/as_reported/incompatible_basis/insufficient_context/unknown_unit`。获准图数字化和推导有独立获取方式及不确定度。 |
| `available_stage` / `field_availability` | `design_time/post_synthesis/in_reaction/post_reaction/external_knowledge/unknown`。交换记录的 `payload.field_availability` 按 payload 内 JSON Pointer 指定消费字段条目，各条含 `stage`、`value_origin=planned/reported/measured/derived`、溯源依据和可得日期（可选）。每个候选输入字段或作为整体消费的复合量单独标记。未标记取 `unknown`，禁止依对象标签默认提升。 |
| `record_status` | `candidate/accepted/rejected/deferred/superseded/withdrawn`。接受表示特定修订在相应策略下通过质量门禁。发布还取决于策略适用范围、快照成员及用途许可。 |
| `basis` | 注册表中的版本化语义键，至少注明适用对象、分子分母、质量或摩尔/碳口径、物料状态和必要参考条件。多个口径只在科学上相容时转换。 |

## 来源、材料与身份

| 实体 | P0 字段与约束 |
|---|---|
| `Source` | `source_id*`、`source_kind*`（文献、数据集、本地报告）、`doi`、`title`、`source_family_id`、`family_status*`、`publication_date` 与精度。无 DOI 用稳定来源键。 |
| `SourceVersion` / `Asset` | `source_id*`、`source_version_id*`、版本角色、日期及 `supersedes`。资产含 `asset_id*`、`source_version_id*`、`media_type*`、`role*`（主文、SI、数据、勘误等）、`sha256*`、`byte_count*`、本地引用、来源 URI、`rights_scope*` 及许可依据。 |
| `Entity` | `entity_id*`、`entity_kind*`（元素、化合物、材料、相、结构特征、功能、过程、物种等）、`canonical_label*`、`namespace_id`、`vocab_version*`。词表保持可审计别名与同名歧义。 |
| `Formulation` / `FormulationComponent` | `formulation_id*`、组分 `entity_id*`、`quantity`、`basis`、名义角色（来源报告）、名义/配方声明类型、`signature`、`signature_rule_version`。状态下的实测组成用观测和方法表达。 |
| `SynthesisBatch` / `SynthesisStep` / `StepInput` | `batch_id*`、`source_version_id*`、`formulation_id`、来源内批次标记。步骤有 `step_id*`、`sequence*`、`method*`、`temperature`、`duration`、`pH`、`pressure`、`atmosphere`、`solvent`，以 `batch_ref` 或 `protocol_ref` 指向实际批次或共用方案（恰一）。`StepInput` 引用步骤，带前驱体标签、实体解析、用量/浓度/纯度/用途与次序。 |
| `SynthesisProtocol` / `ProtocolSample` | 来源内有证据的共用制备方案。方案携带来源版本与步骤范围，关联表固定方案和适用样品的修订，并记录归属证据。适用样品可缺批次。 |
| `Sample` / `SampleState` | `sample_id*`、`source_version_id*`、来源原名、上下文锚点（来源未标号时为身份依据）、`formulation_id`、`batch_id` 及未知原因。状态有 `state_id*`、`sample_id*`、`stage*`、`prior_state_id`、处理事件及工况上下文、`available_stage*`。 |
| `IdentityLink` | `link_id*`、对象双方修订引用、关系（别名、同配方、独立/技术重复、同来源族、近重复、派生转载等）、证据、匹配依据/规则、`review_status*`。建议关联和已批准映射分开。 |

## 实验运行、指标与观测

| 实体 | P0 字段与约束 |
|---|---|
| `ReactionTest` | `test_id*`、`state_id*`、`reaction_key*`、反应器、操作方式、进料和用量初始说明、催化剂质量与状态基准、预处理参考、重复分类与原名。 |
| `ConditionPoint` / `FeedComponent` | `point_id*`、`test_id*`、`sequence`、运行时点/窗口与单位、稳态状态、温度、压力与绝压/表压、催化剂质量、实况或标准态流量及其参考温压、空速与质量/体积基准。进料给出已解析实体或原始名称及分数/流量与基准。支持局部未报告。 |
| `CharacterizationRun` | `characterization_id*`、`state_id*`、`method*`、测量温度/压力/气氛等条件、表征时点、仪器口径及相关过程引用。 |
| `MetricDefinition` | `metric_key*`、`definition_version*`、`domain*`（性能/材料性质）、名称、定义、分子、分母、归一基准、可接受单位及量纲、时间口径、分析方法条件、原义冲突处理。相同名称冲突保留单独键。 |
| `Observation` | `observation_id*`、`metric_definition*`、`point_id` 或 `characterization_id`（恰一）、`quantity*`、取样或统计窗口、`acquisition*`（`reported/digitized/derived`）、重测序号或平行观测引用、`available_stage*`、证据、状态。未报告值可用字段缺失或明确缺失记录表达，不计为观测覆盖。 |
| `Derivation` / `DerivationInput` | 派生定义固定输出观测修订、公式 ID/版本、换算规则、假设和相容性核查；每个输入关联派生定义、输入修订和字段路径，记录输入角色及量纲。沿依赖链向上收集合成后、反应中、反应后等可用时点，派生值取最晚可得的阶段及日期。遇未知输入、缺证据或外部知识的来源可用截止未能确认时，阻断设计前视图。 |

| 指标族 | 标准单位示例及不可省略的比较口径 |
|---|---|
| CO₂ 转化率、CH₃OH/CO 选择性、甲醇收率、碳平衡 | 无量纲分数作规范候选，保留报告百分比原文、含碳与总产物范围、进出与碳或产物分母、数据窗口。不同分母独立注册。 |
| 甲醇 STY 与总速率 | 例如 `g_MeOH/(kg_cat·h)` 与 `mol_MeOH/h` 分开定义，质量/摩尔量、样品状态与催化剂质量分母明确。缺 STY 必要参数即停止推导。 |
| 比表面积、粒径、分散度、组成 | 例如 `m²/g`、`nm`、无量纲分数。保留 BET 等方法、统计口径、测量样品状态与名义/实测区别。 |
| 温度、压力、流量、空速 | 例 `K`、`Pa`、`mol/s`、`h⁻¹`，按字段注册语义。无气体参考状态或气体信息时不擅自统一标准体积与实际体积，绝压/表压缺参照时不换算。 |
| 稳定性及误差 | 工况与时间轴先存取样点。误差标注指标、统计量类型、样本数和区间含义。缺失时保留原表述。拟合失活率、TOF 等作为 P1+ 专用定义。 |

## 科学知识、证据、审核与发布

| 实体 | P0 字段与约束 |
|---|---|
| `Claim` | `claim_id*`、`source_version_id*`、`claim_kind*`（组分功能、组分相互作用、合成—结构、结构—性能、反应/失活机理、假设或反例）、`predicate*`、`direction`、`assertion_type*`（观测、解释、假设、转述）、原文/证据引用、范围状态、效应量可选、`available_stage*`。 |
| `ClaimParticipant` / `ApplicabilityCondition` | `claim_revision_id*`、参与者角色和实体修订或明确未解析原名。条件有 `group_id*`、`axis*`、比较运算、量/实体约束、`condition_status*`（明确、仅描述、未知、不适用）和来源证据。未知条件不可在自动匹配时默认为成立。 |
| `ClaimEvidence` / `ClaimRelation` | 论断证据边带 `stance*`（支持、反对、限定、不确定）、证据类型（实验、表征、计算、作者文字、转引等）、是否一手及关联理由。冲突或转述边带关系类型与相关论断/来源。 |
| `Evidence` / `FieldEvidence` | `evidence_id*`、`asset_id*`、`asset_sha256*`、`physical_page`、`anchor_type*`、正文块/行列/表头脚注/图号/子图或可验证的非 PDF 定位线索，`locator_version*`、原生位置别名、可选边界框及坐标系、受许可摘录或其哈希。字段级关系指定记录修订、`field_path*`（JSON Pointer）、证据修订和证据作用。受限资产可仅导出可授权解析的同指纹元数据。 |
| `SourceDependency` | 受影响记录修订、源版本修订或待核引用、证据、关系类型（转引、转载、计算输入、检索依据等）与解析状态。记录条目实际使用的旁源，供严格来源过滤沿链核查。 |
| `Run` / `ReviewDecision` | `run_id*`、阶段、父运行、版本化输入/产物指纹、schema/工具/模型/提示词/配置标识、耗时、错误和使用量。保留对象修订、时间、角色、决定、理由、证据及修订关系。自动质量决定还绑定方式、质量策略版本、独立核验和确定性校验运行、允许用途和限制范围。开发人工抽检记录实际核验范围、用时和未查项。生产决定与人工抽检证据可区分，已有决定保留原出处。 |
| `Release` / `ReleaseMember` | `release_id*`、版本、快照时间、契约及词表版本、前序发布、manifest 及哈希、批准记录、`scope_id`、来源/许可和变更。成员固定记录类型、稳定 ID、修订和用途 `current/dependency_only`。 |

扩展属性随领域词表登记 `owner_type`、键、类型、量纲/单位、基准、可用时点与证据需求。梯度程序、位点定量、详细谱图和多尺度机理可先作为有来源扩展。高覆盖、高使用率字段经回归验证后再提升为结构化字段，保留迁移映射。


### K0 合成字段验证

冻结子集包含固定修订引用、字段时点、证据和合成数值限定符。适用范围与保留的完整逻辑字段见 [K0 冻结](../artifacts/K0/K0-02/freeze.md)。
