# B：数据库与科学知识设计评审

状态：K0 逻辑设计建议，待评审，非已冻结 DDL。依据三份输入：总体设计 V1.3、一区科研思路 v0.1、Cat_AI 第二阶段计划。独立从零建设；不依赖历史库结构。首域 CO₂ 加氢制甲醇，领域字典可扩展。MVP 指最低表达能力而非要求每篇文献完整。以下不含真实科研数据。

## 科研需求映射与边界

| 需求 | MVP 提供 | 后移 |
|---|---|---|
| S6 多性能 | 同一工况点多指标、定义、证据和缺失；配方、合成、状态 | 复杂动力学、细粒度流场 |
| S7 知识 | 条件化论断、多参与者、支持/反对证据与冲突 | 图数据库、知识权重、向量及推理引擎 |
| S8 独立性 | 来源、配方、样品、批次、重复与关联、时间、可用时点 | 自动生成训练划分或泄漏判决 |
| S9/S10 | 设计前字段标识及本地实验来源类别 | 实验执行、优化与自动反馈闭环 |

## 逻辑实体及关系

ID 为不可变、不含科学含义的字符串；每个记录有创建及修订版本。图中 0..1 是允许未知关联，不凭空创建未知批次。使用关联表表达多对多，候选身份与确定身份分开。

```mermaid
erDiagram
 Source ||--o{ Asset : contains
 Source ||--o{ Sample : identifies
 Formulation ||--o{ FormulationComponent : contains
 Formulation o|--o{ Sample : describes
 Batch o|--o{ Sample : produces
 Batch ||--o{ Step : has
 Sample ||--o{ SampleState : has
 SampleState ||--o{ CharacterizationRun : measured
 CharacterizationRun ||--o{ PropertyObservation : yields
 SampleState ||--o{ ReactionTest : tested
 ReactionTest ||--o{ ConditionPoint : contains
 ConditionPoint ||--o{ PerformanceObservation : yields
 Evidence }o--|| Asset : located_in
 KnowledgeClaim ||--o{ ClaimParticipant : has
 KnowledgeClaim ||--o{ ApplicabilityCondition : constrained_by
 KnowledgeClaim ||--o{ ClaimEvidenceLink : linked
 Evidence ||--o{ ClaimEvidenceLink : supports_or_limits
 Evidence ||--o{ ObservationEvidenceLink : substantiates
```

| 实体 | MVP 核心字段（除 ID、版本外） | 约束 |
|---|---|---|
| Source / Asset | source_type、DOI/题录、日期；asset_type、主文/SI 关系、文件指纹、许可 | DOI 可缺失；文件版本独立；本地实验来源与文献区分 |
| Formulation / FormulationComponent | 配方标识；组分实体、数值、单位、质量/摩尔等基准、名义/实测 | 角色如载体、助剂带来源及条件；不从配方自动断定批次相同 |
| Sample / Batch / Step | 来源内样品名、配方 ID、可空批次 ID；批次来源、步骤序号、方法、试剂、温度、时间、pH、气氛 | 来源内名称不等于全局唯一材料；步骤有序，可缺失 |
| SampleState / CharacterizationRun | 样品、处理历史、fresh/reduced/spent/in_situ/unknown、方法、测量条件 | 测后状态不得当作新鲜或设计前可知性质 |
| ReactionTest / ConditionPoint | 状态、反应器、预处理；温压、进料组成、流量/空速及基准、质量、运行时间、稳态 | 每项允许缺失并标原因；同一测试可多工况/时间点 |
| PropertyObservation / PerformanceObservation | 对象、指标定义、原文值/单位、标准值/单位、范围、误差、基准、取得方式、可用时点 | 每条关键观测有证据；性能关联工况点，性质关联表征 |
| MetricDefinition / Derivation | 指标、分子分母、单位、质量/碳/时间基准；公式、输入 ID、假设、版本 | 派生值可追踪且非独立测量；定义不同不强合并 |
| KnowledgeClaim / Participant / Condition | 原文、类型、关系方向、断言性质、参与者及角色、条件及未知原因 | 多主体、多条件；来源约束不能缺省为普遍适用 |
| Evidence / links | 资产、页码、段落或表格单元格/图号、上下文及坐标；关系、审核 | 一证据可关联多观测/论断，一记录可有多个证据 |
| ExtractionRun / ReviewRecord / Release | 输入指纹、解析器/模型/提示词/schema 版本；审核人、动作、时间、前后值；发布成员和哈希 | 不存密钥，重跑不能覆盖人工审核；快照不可变 |

## 类型、单位及身份规则

数值存十进制及原始文本；时间、压力、温度、流量和组成采用明确单位字典及量纲。温度区分 °C/K，压力区分绝压/表压，体积流量区分标准/实际，空速区分质量/体积基准，组成区分质量/摩尔及名义/实测。无法可靠换算时标准值为空并记录原因。值形态为 exact、approximate、range、less_than、greater_than、detection_limit；缺失为 not_reported、unparseable、identity_unresolved、not_applicable，数字零须有证据。取得方式为 reported、digitized、derived；可用时点为 pre_design、post_synthesis、post_reaction、external_knowledge、unknown。扩展属性须注册名称、类型、单位、含义、适用对象和版本；常用属性按覆盖提升为核心列。

来源内 `(source_id, sample_label)` 仅作为别名线索；重名与改名均可能发生。标准化配方匹配不意味着同一批次，同批次不同状态与不同实验不得合并。跨来源匹配记录候选对象、方法、依据、状态及审核；缺失批次置空并标身份未决。重复实验、平行样、时间序列和派生关系使用有方向关联及类型，未知独立性明确标 unknown。相同组成签名不是统计独立样本数。

推导收率或 STY 必须满足所需输入、定义、碳和质量基准、测试身份及单位一致；记录公式、输入和假设，否则不计算。保留原文、不自动纠正异常；范围和检测限不得变成精确标签。

## 知识、证据和发布

知识类型包括组分功能、组分相互作用、合成—结构、结构—性能、反应机理、失活机理、假设/反例。关系可标关联、促进、抑制、可能因果或未知；断言性质为观测、解释、假设、转述或未知。条件包含材料、物相、状态、工况和处理历史，分别保留具体值与未知。证据关系为 supports、contradicts、qualifies、indeterminate，并记录证据类型如实验、原位表征、动力学、计算或作者推测。对立论断并存，不投票合成真值；人工审核是对记录及来源忠实性的判断，不证明科学因果。

Evidence 定位需资产指纹及物理页/SI 位置，表格包含行列、表头脚注，段落或图有定位与必要上下文；不可定位或身份不明记录留候选，不能进入核验发布。提取、标准化、审核的版本链可重放；审核采取接受、拒绝、修改、暂缓，保留旧值和理由。正式发布包含不可变成员清单、schema/词表版本、来源范围、许可、内容哈希、变更及限制；修正生成新版本和撤回/替代关系。schema 演化通过版本化迁移、兼容说明和验证样例，保留历史可读与旧发布复现。

## 交换及验收样例

只读版本化长表、按指标定义构造的宽表、步骤/性质、知识及证据、来源/身份映射和时间序列可按用途导出；manifest 固定成员、字段字典、许可及哈希。Cat_AI 自主冻结目标资格、划分、描述符及模型；不得把测后表征、评价样品性能/排序或事后知识当作设计前特征，知识语料亦须按来源与时间边界控制。允许使用评价来源的非标签信息须由 Cat_AI 事前单独定义场景；预训练知识不可完全隔离须披露。底座不承诺独立样本数、知识正确性或预测增益。

真实查询验收应覆盖：① 某来源样品各工况点各指标和定义及证据；② 同配方不同批次及其合成差异；③ fresh 与 spent 同一性质对照；④ 某材料及条件下相反论断与证据；⑤ 设计前可用字段和来源过滤；⑥ 派生值追溯到输入并排除独立计数。

最小有效示意：样品 A（来源 S、批次未知）、状态 fresh、测试 T、工况点 Q，观测 CO₂ 转化率原文 `10%`，指标定义及 Q 的证据定位完整，取得方式 reported；未报告温度保留 not_reported。最小无效示意：把 A 同配方样品 B 自动视为同批次；将 spent 表征放进设计前输入；把无来源机理假设标为已核验；或在缺分母定义时由转化率和选择性生成收率。以上均须拒绝发布或留待审核。
