# CatalystKB 首轮规划综合评审报告

日期 2026-11-29 · 交付用户评审 · 当前阶段为 K0 前准备。

## 1. 实际协作及输入

Sol High 主会话负责任务编排、取舍、编写集成文件与验收检查。使用工具的模型标识 `gpt-6.1-terra` 和 `high` 实际派发四个工作包，A/B/C 并行、D 随后完成，随后由新建的同配置独立 Agent 审查集成结果。各工作包输出与派发配置见 [实际执行记录](agent_execution_log.md)。

完整读取三份输入，按实际文件名与正文版本确认匹配。输入文件内容及路径保留，SHA-256 与启动时一致。

| 输入 | SHA-256 |
|---|---|
| [CatalystKB_Codex_开发总体设计_V1.3.md](../references/CatalystKB_Codex_开发总体设计_V1.3.md) | `0f7d2ed8b1c90f79b3c15dea7bfd97e41d14d56893dbb34a797bd6744a88e20a` |
| [一区论文科研总体思路 v0.1.md](<../references/一区论文科研总体思路 v0.1.md>) | `b8213d9eae6ec8475d16cb7dff419ed04c12ccbb0d6c41710766c777e4ca6dc5` |
| [Cat_AI_implementaion_plan_stage2_1126.md](../references/Cat_AI_implementaion_plan_stage2_1126.md) | `e51b11e3f27bb40eca8b6edd294eb2f3c8404b13155d0efa88e5b62a1fa4a1a2` |

## 2. 架构与科研模型

以 CLI 驱动本地文献登记和可替换解析，经版本化 Document IR 进入实验、知识两条提取路径。候选按样品、单位、论断条件和证据核验后写入 SQLite 正式版本，再向 Cat_AI 交付只读关系化发布包。配方、合成批次、样品、状态、反应/表征事件、条件点及观测分别建模。有证据的论断保留适用范围、参与者、作者措辞和支持/反对证据。Cat_AI 自行冻结目标资格、特征、分组和科学评价。 [项目设计](../project_design.md) · [数据库设计](../database_design.md) · [交换契约](../exchange_contract.md)

## 3. 相对 V1.3 的细化与调整

| 调整 | 理由与后续验证 |
|---|---|
| 优先 Python 3.12，保留单独解析环境，并把环境安装延至获准 K0 | 本机 PATH 指向 Anaconda 3.8.8，uv 当前仅有 3.14.3。3.12 满足所核发行声明，实际补丁、传递依赖与平台 smoke test 待 K0，解析质量待 K1。 |
| 观测统一长表模型，定义及证据按修订固定，保持表征/工况观测各自归属 | 支持多性能与成熟度不同的科学指标，避免跨工况和混基准比较，旧发布可回读。 |
| JSONL + manifest 为首期交换默认，SQLite + 文件资产、可替换 CLI 接口 | 控制初期部署与依赖，保留关系、证据和兼容范围。有下游需要时再增加其他研究视图。 |
| 分层设置双通道原型、提取质量盲评和 Cat_AI 确认性评价 | 冻结前隔离近重复、来源及血缘。原型篇数用于估算，审批以可复核的质量和覆盖证据为准。 |
| K5 明示联合消费与接口自测的证据范围 | 防止将离线自测作为真实 Cat_AI 对接验收。 |

## 4. 开发路线与 K0

K0 完成独立环境、P0 契约和离线闭环。K1 以获准样本验证解析。K2/K3 并行检验实验数据与科学知识。K4 冻结标准、盲评和审核。K5 发布、对接和旧版重放。K6 根据质量成本和科研价值扩展。K0-01 初始化隔离环境，之后 K0-02 模型契约与 K0-04 样本/质量准备可并行。K0-03 依赖 K0-02 冻结后实施离线骨架。M0 查验 K0 四项真实证据，后续阶段按各自授权启动。 [路线](../roadmap.md) · [实施计划](../plans/K0_implementation_plan.md) · [任务台账](../tasks.yaml)

## 5. 独立审核及整改

独立 Terra High Agent 审阅集成草案并记录四项问题。主 Agent 修订，原审核 Agent 再次检查，同意以下问题均在规划层面处理。 [独立审核与复验](independent_review.md)

| 审核发现 | 处理及后续验收 |
|---|---|
| IR-01 高 · M4 可能因仅接口自测而放行 | K5-02 的联合读取作为完成条件单列。M4 明确需要实际 Cat_AI 消费记录，K6 依赖完整 M4。 |
| IR-02 高 · 修订、证据与派生的交换闭包不完整 | 补齐类型到文件映射、字段级引用、词表文件与版本、固定修订及历史依赖用途，K0 以可执行 schema 和正负夹具复核。 |
| IR-03 中 · 受限证据资产难以复核 | 规定同指纹资产元数据与授权复核通道，结构闭包和权利可达分别检查，无法授权核验的依赖隔离。K0 用合成 SI 验证规则，K5 查实际权限。 |
| IR-04 中 · 字段级可用时点和派生传播未定义 | 以 `field_availability` 标注单个可消费字段，未标记归为未知，派生沿依赖链取最晚可用时点。K0 以混合时点和间接派生反例验证。 |

主 Agent 使用本机只读工具确认三份输入哈希一致、18 条计划任务及 6 个未通过门禁的依赖无环。检查了新文件的内部链接、图块文本结构、阶段授权和 K0 预期证据路径。Mermaid 未图形化渲染，机器契约、真实业务和环境的运行验收随正式实施执行。

## 6. 文件索引

- [长期开发规范](../../AGENTS.md)、[项目管理](../project_management.md)、[决策记录](../decision_log.md)。
- [总体设计](../project_design.md)、[数据库设计及 ER](../database_design.md)、[数据字典](../data_dictionary.md)、[交换契约](../exchange_contract.md)、[环境核查](../environment_assessment.md)。
- [开发路线](../roadmap.md)、[K0 详细计划](../plans/K0_implementation_plan.md)、[任务台账](../tasks.yaml)。
- [Agent 实际执行记录](agent_execution_log.md)、[A 科研](workstreams/A_research_requirements.md)、[B 数据](workstreams/B_database_knowledge.md)、[C 架构](workstreams/C_software_architecture.md)、[D 路线](workstreams/D_roadmap_management.md)、[独立审核](independent_review.md)、本综合评审报告。

## 7. 待确认与剩余风险

- 当前需确认总体设计和 Python 3.12 方向，授权 K0-01～04。项目处于 `pre_k0`，正式任务均为 `planned`，授权和验收证据待生成。
- K0 按科研优先级细化首批材料、指标、合法文献/SI 与审核/对接角色。对实际数据覆盖、独立批次数、指标口径或知识准确率的判断须依据实测。复杂表格与原文权限会影响可验证覆盖率。
- 运行端供应商及模型由用户决定，接口、预算及许可载荷在启用前确认。实际解析后端兼容、文献外传范围、独立语料和联合对接条件在相应阶段核验。
- 本轮完成规划文件与只读核查，未初始化 Git、创建虚拟环境、安装依赖、编写业务功能、访问旧项目、上传文献或调用运行端真实 API。 [待决事项](../decision_log.md)
