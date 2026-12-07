# K2/K3 双通道离线原型

2026-11-30 · 从获准的 A04 正文与 A02 SI 的同一来源修订开始。主 Agent 集成 Document IR 读取、样品与来源行关联、文本范围与证据、模拟 provider、校验及复验。独立 Agent 对集成代码及合成数据做只读审核。 [执行授权](../decision_log.md#k2k3-本地离线原型执行授权) · [执行与审核记录](../reviews/K2_K3_agent_execution_log.md)

## 文献池候选的后续接入

后续获准的 LP 文献池批次按候选视图派发。K2 限定相关 Article 的目标研究部分和原始实测来源，K3 可使用相关 Article 和 Review 的获准部分并保留作者与转引归属。候选沿 K1 的资产、IR 和来源修订进入现有双通道。筛选证据面向文献相关性，科研提取和核验继续绑定正文/SI。 [LP 处理协议](../literature_pool_protocol.md) · [LP 实施计划](LP_implementation_plan.md)

## 离线切片

| 通道 | 本轮入口与检查 | 真实运行中续做 |
|---|---|---|
| K2-01 / K2-02 | A04 表 3 零基第 1、2、17 行中的样品列、工况、性能、方法及归属列。保留压力和性能的原字面、原单位及范围。A04 p4 表格脚注与 A02 SI 首表另作表征探针。采样时点和指标基准未决，合成夹具核对有明示时点的情形。 | 优先覆盖作者自有实测。双向核对样品、工况、指标定义、测量窗口及整组遗漏。来源比较行继续保留引文，不直接当作本文实验。 |
| K3-01 / K3-02 | A04 表 3 表题、p11–12 稳定性段落和 A02 SI 装置说明各保留作者文本与来源定位。正文时长保留为描述性条件。合成相反论断保留各自表述、立场和未决适用条件。 | 选出确切论断及其主体，核验适用条件、作者与转述归属、证据立场及遗漏。复验同一受审修订。 |

CLI `prototype-run` 读取完成的 K1 批次并校验两份 IR 的哈希及主文/SI 绑定。证据复用 `DocumentReader.evidence` 的标识和 PDF/OOXML 片段。来源记录 ID 由来源 ID 和带资产修订的证据锚点生成。共享 ID 用于表题与来源行上下文关联。配方名称相同的来源行仍独立，批次与样品实例保持未决。

原型版本 `0.1-offline`。固定 mock 从预设证据切片投影响应，确定性校验比对行、字段和遗漏。候选与逐行处置留在 Git 忽略的本地目录。修正以新 attempt 绑定前次失败，使用当前固定规则重算其报告及指纹后再执行。指纹用于一致性检查。离线通过只计工程覆盖，科研核验由另行获准的真实运行提供。 [实际运行](../../artifacts/K2/K2-01/experimental_candidates.md) · [独立审核](../reviews/K2_K3_independent_review.md)

## 待审批的真实调用

本节为原拟议范围。现行执行与页码差异见下节。 [用户授权](../decision_log.md#k2k3-首轮真实-api-执行授权)

| 项目 | 拟议配置 |
|---|---|
| 供应商和接口 | OpenAI 直属 API，`POST /v1/responses`，Standard，文本输入、结构化输出。请确认项目账户及获准的数据保留、处理区域。 |
| 模型 | `gpt-6-luna`，拟用 `reasoning.effort=medium`。留存请求及实际返回的模型标识、档位配置、用量和耗时。独立核验采用分别发起的请求，输入原文证据及候选，排除提取器判断和自评。 |
| 请求与费用 | 拟议最多 **6 请求**。两通道各 1 次提取、各 1 次独立核验，余 2 次用于一轮定向纠正及重验。每请求规划至多 8,000 输入 token、3,000 输出 token（含推理），按拟议标准纯文本单价估算用满约 US$0.0138。按实际用量记录费用。用户于 2026-12-01 取消拟议的 US$0.05 总费用上限。达到获准请求数或载荷限额时停止发送。 |
| A04 最小素材 | 仅文本。物理 p9 图 9 图题及其必要工况句，p11 的实测比较段、表 3 表头/表题及零基第 1、2、17 行完整列与归属，p11–12 稳定性相关句及必要相邻句。p4 只含对应表头、目标表征行和脚注 a。若比较行归属必须解析，可纳入对应引文字段；被引文献仍未纳入本轮。 |
| A02 最小素材 | 首表表题、表头与目标行，装置说明段 `w:p[6]` 及消歧所需的邻接文字。正文和 SI 均随载荷携带脱离本机路径的资产别名、修订、局部字段/块定位。 |
| 载荷记录 | 拟议首轮只用上述文本和定位元数据。提交前在本机冻结逐片段清单、字节哈希及 token 估计，确认许可和范围。需要图或表格裁剪时追加记录及授权。联系人脚注、本机路径、完整 PDF/DOCX、A05 与原始图像均不在本次拟议载荷中。 |

费用估算采用输入 US$0.10、输出 US$0.50 每百万 token 的标准文本费率，实际部署及账户资格待批准与核对。离线原型的模型 API 调用量及账面支出均为零。 [OpenAI GPT-6 Luna 模型及定价](https://developers.openai.com/api/docs/models/gpt-6-luna)

M2 待获准的真实双通道运行、原文到候选及候选到原文双向核验、定向纠错重验与失败范围齐备后再提交。抽检工时采用现行建议估算，实际抽检按证据复杂度记下范围、用时和未查项。 [路线门禁](../roadmap.md#数据与评价门禁)

## 获准真实入口和运行顺序

首轮用 `prototype-responses`，冻结在 `.catalystkb/m2-responses/manifest.json`。复用 M1 Document IR 0.2、证据定位 `k1-source-1`、表 3 行身份与脚注探针。A04 的 IR 定位显示图 9 图题在物理 p10，计划所指的实测比较段在物理 p12。这两段未冻结。p11–12 的稳定性文字独立在批准范围内。 [当前预检、冻结清单及待确认项](../../artifacts/M2/real_pilot_preflight.md)

真实执行前，用已核实的项目证据在私有目录填入 `project.json`。字段为 `manifest_sha256`、`project`、`region`、`retention`、`account_evidence`、`retention_evidence` 和 `region_evidence`。保留模式用 `standard`、`mamm` 或 `zdr`，区域须对应已批准且模型和接口可用的官方端点。证据字段记录可回查的配置依据，核对实际生效的项目、组织继承项以及提示缓存。`OPENAI_PROJECT_ID` 与已核实项目一致，`OPENAI_API_KEY` 由本机秘密管理或进程环境提供。 [数据处理](https://developers.openai.com/api/docs/guides/your-data) · [区域端点](https://developers.openai.com/api/docs/guides/data-residency)

```powershell
uv run --locked --offline catalystkb prototype-responses freeze 0782f674a8924f9ab965f64e58c5c085
uv run --locked --offline catalystkb prototype-responses report
# 以下步骤使用真实 API，须先完成项目预检。逐步执行并查看回执。
uv run --locked --offline catalystkb prototype-responses send k2-extract
uv run --locked --offline catalystkb prototype-responses send k3-extract
uv run --locked --offline catalystkb prototype-responses send k2-verify
uv run --locked --offline catalystkb prototype-responses send k3-verify
# 若 K2 为本轮需纠正的通道。K3 需纠正时用 --target k3。
uv run --locked --offline catalystkb prototype-responses send correct --target k2
uv run --locked --offline catalystkb prototype-responses send reverify
uv run --locked --offline catalystkb prototype-responses report
```

`uv --offline` 约束环境依赖。子命令 `send` 才发送 API 请求。每步先独占预留，再只发送一次；预留后的超时或退出消耗该槽位。`report` 重放请求、响应与修订链接。退出 0 时查看 `channels` 区分待执行、待核验及已核验。当前修订失去核验资格或保留未决结果时返回 2，状态文件或摘要不一致时返回 1。纠错后报告同时保留历史失败与当前结论。纠错和复验槽位共用，按首轮发现选一个受影响通道。如两通道均需整改或响应无法在限制内完成，保留剩余失败范围和原始证据，追加请求需另有授权。

K2 确定性核查覆盖五条指定数据行及各行的非空单元格，原文整组遗漏还由独立核验比较。K3 核对论断、主体、条件、作者或转引归属和证据立场，支持独立记录冲突或未决。两通道都要求原文片段及候选的完整核验分母。实际科研质量和抽检待真实运行后记录。响应的核验结果供原型评审。 [Responses 契约](https://developers.openai.com/api/reference/resources/responses/methods/create)

## Codex 科研原型执行

2026-12-01 · 本轮按用户新增授权运行冻结的 13 个片段。`python -m catalystkb.prototype_codex stage <k2|k3> <extract|align|verify|correct|reverify>` 从已验收 IR 和冻结清单重建任务，记录任务及前序修订摘要。首稿无法通过确定性校验时保留其字节和摘要，用 `align` 登记技术修订。Luna 席位仅处理对应任务文件。两通道提取、独立核验分席位，核验只给原文和候选修订。`replay` 复用现有本机校验，保留候选和源片段分母。退出码 0 表示本阶段校验通过，2 表示结构有效且有保留失败或未决，1 表示结构、引用或重放错误。候选、核验和任务文件存 `.catalystkb/m2-codex/`。 [Codex 授权](../decision_log.md#k2k3-codex-科研原型执行授权)

## K3 原文反查漏提

Codex 新 K3 运行使用 `0.4-codex-pilot`。独立席位先完成只有原文的 `census`，由托管人用 `seal` 固定字节和证据 ID，再开放 `verify` 的候选指针。同一段可同时有覆盖项、漏项和未决项。Luna 判断论断、主体、条件、立场和归属。程序核对一对一链接、冻结位置、必要条件证据、候选引用、来源归属及受审修订。引用转述需要对应原文归属引文。漏项、未决项、未复查的清单条目和盲清点未查边界返回退出码 2。

同一 Codex 工作区保留历史任务。新任务在以下常规入口使用新的运行名，产物保存在 `.catalystkb/m2-codex/runs/k3-coverage/`。每个 `stage` 后由获准席位写入对应结果 JSON，再 `replay`。独立核验席位按调度规定分派。

```powershell
uv run --locked --offline python -m catalystkb.prototype_codex stage k3 census --run k3-coverage
uv run --locked --offline python -m catalystkb.prototype_codex seal k3 census --run k3-coverage
uv run --locked --offline python -m catalystkb.prototype_codex stage k3 extract --run k3-coverage
uv run --locked --offline python -m catalystkb.prototype_codex stage k3 verify --run k3-coverage
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 verify --run k3-coverage
uv run --locked --offline python -m catalystkb.prototype_codex stage k3 correct --run k3-coverage
uv run --locked --offline python -m catalystkb.prototype_codex stage k3 reverify --run k3-coverage
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 reverify --run k3-coverage
```

等源侧席位写入 `k3-census.result.json` 后执行 `seal`。提取席位只接收自己的源任务，可与盲清点并行。纠错任务收到漏项、未决及冲突的原文位置，已支持候选原样保留。复验任务收到稳定证据 ID、原始位置、条件指针和当前候选。程序识别唯一落在原位置的标点或小幅边界修订，历史核验保留原引文和实际受审位置。复验漏审的原条目以 `unchecked` 进入后续处理。

经批准的 A01/A03 定向复验可在上述命令加 `--k4-source A01` 或 `--k4-source A03`，并使用独立运行名。入口核对 K4-02 私有载荷的固定 SHA-256，投影已冻原文文字、图题、脚注和定位元数据。Responses 的新 K3 预留复用范围和证据校验，首次核验沿用请求内原文清点。旧 Codex `0.2`/`0.3` 与旧 Responses 回执按原契约重放。六次请求槽位、保守输入上限和真实项目调用授权继续适用。 [接入与回归记录](../../artifacts/K4/K4-03/k3_coverage_integration.md)
