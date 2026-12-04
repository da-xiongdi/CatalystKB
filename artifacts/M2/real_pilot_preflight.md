# M2 首轮真实双通道预检

2026-12-01 · `0.2-responses-pilot` 的历史预检。K2-01、K2-02、K3-01、K3-02 的本机入口、载荷冻结和合成回归已完成。项目账户与数据处理配置待核实，记录 **0/6 次项目 API 请求、0 token、US$0**。用户同日另批 Codex 科研原型，当前证据按新路径归档。 [API 预检授权](../../docs/decision_log.md#k2k3-首轮真实-api-执行授权) · [Codex 验收材料](M2_acceptance.md) · [任务台账](../../docs/tasks.yaml)

## 冻结与许可

输入批次 `0782f674a8924f9ab965f64e58c5c085`，Document IR `0.2`，定位 `k1-source-1`，来源修订 `11daf541-e70c-5e71-912d-650c6472e96c`。本机清单 `.catalystkb/m2-responses/manifest.json` 的 SHA-256 为 `1fdeb9caeb3daccad1b688ad800288b31778c98f6c65d6ad4d25f038f8c8692e`。每次使用前从获准 IR 重建并比对，清单保留完整定位、证据 ID，以及片段文本或逐格文本数组的标准 UTF-8 JSON 字节数和 SHA-256。发送请求仅投影冻结片段、资产别名、修订和文档内定位。已用 `git check-ignore` 验证私有目录。 [载荷实现](../../src/catalystkb/prototype_payload.py)

| 资产 | 登记修订 | 原件 SHA-256 | 证据 |
|---|---|---|---|
| A04 正文 | `b2d99c2b-8943-571b-b63a-30bb0660a0de` | `be41e17868ddae3f7b3af8bbb74be8da2bd970a084261375346fc6a2ac61d396` | DOI `10.1098/rsos.221213`。K1 实件内嵌 CC BY 4.0 核对，重放本机原件修订与冻结哈希相符。比较行使用正文事实字段与引文编号。 [K1 原件登记](../K1/K1-01/acceptance.md) |
| A02 SI | `34ba853d-05a6-5b15-a76d-7e4cf1338be9` | `8cb2d93282eea9a847d67f445e638a199b540dabc12c264e783f535f089dbb2b` | Royal Society Figshare 版本 1 接口返回 CC BY 4.0、701956 字节与 MD5 `84627734836239989baad245608acd08`，与 K1 登记匹配。重放本机原件修订与冻结哈希相符。 [版本元数据](https://api.figshare.com/v2/articles/23504911/versions/1) |

| 片段 | 原文位置 | 片段字节数 |
|---|---|---:|
| `c0`, `c1`, `ca` | A04 物理 p4 表征表 `#/tables/0` 表头、第 1 行及脚注 a `#/texts/91` | 128、47、43 |
| `tc`, `t0`, `t1`, `t2`, `t17` | A04 物理 p11 表 3 表题 `#/texts/552`、表 `#/tables/2` 表头及三条指定数据行 | 180、123、105、105、112 |
| `st` | A04 物理 p11–12 稳定性段 `#/texts/554` | 626 |
| `sp`, `sc`, `s0`, `s1` | A02 `word/document.xml` 正文装置说明 `w:p[6]`、首表表题 `w:p[8]`、`w:tbl[1]` 表头及第 1 行 | 93、134、73、37 |

行号均为零基。IR 将图 9 图题 `#/texts/445` 定位在物理 p10，将出现表 3 实测比较的 `#/texts/559` 定位在物理 p12。按计划写明的物理页限缩，两段均未冻结。表 3 的覆盖分母为 17 条数据行，本轮授权行数为 3；SI 首表共 6 条数据行，本轮为 1。整组遗漏检查针对冻结分母。 [批准范围](../../docs/plans/K2_K3_offline_plan.md#获准真实入口和运行顺序)

## 运行与复验

- 工作区起点为 `a621123cda80d1e73be5e27379aeb380ea4d5f16` 及已有 K1、K2、K3 未提交改动。使用 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python `3.12.13`，uv `0.10.12`。`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`，`uv lock --check --offline` 退出 0，解析 12 项。
- `uv run --locked --offline catalystkb literature inputs --revision <Asset 修订>` 对两条资产修订重放，哈希与冻结一致。`prototype-responses freeze <IR 批次>` 连续重建同一清单。`prototype-responses report` 重放预检状态，两通道均为 `awaiting_extraction`，预留数为 0。`prototype-responses send k2-extract` 在项目记录缺失处返回 1，传输入口未触发。可重放命令见执行计划。 [正常入口](../../docs/plans/K2_K3_offline_plan.md#获准真实入口和运行顺序)
- OpenAI Standard 使用 `service_tier=default`、`gpt-6-luna`、`reasoning.effort=medium`、`store=false` 与严格 JSON Schema。每次将序列化请求的 UTF-8 字节数加 512 作为保守的本机预算代理，包括指令、结构化 schema 和输入，超限时先拒绝。规划提取代理值为 K2 **5,557**、K3 **5,335**。以 5 条指定数据行逐列构造的非模型样本，K2 独立核验为 **7,218**、纠错为 **7,439**。代理值不是服务端 token 实测，动态请求逐次检查，回执记录实际 input/output/reasoning/cache token 并核查上限。`max_output_tokens=3000` 含推理。费用按回执用量、Standard 单价及已确认区域估算，实际账单结算待有请求后对照。 [Responses 字段](https://developers.openai.com/api/reference/resources/responses/methods/create) · [模型与单价](https://developers.openai.com/api/docs/models/gpt-6-luna)
- `uv run --locked --offline pytest -q` 共 **73 项通过，用时 3.22 秒**，`git diff --check` 退出 0。新增 4 项覆盖六步 CLI、K2 整行漏提、跨行数值错配、重复身份、结构化失败、独立核验分母、纠错后重放、篡改、用量超限、预检、超时和中断后的槽位消耗及兄弟通道隔离。独立复跑当时的 3 项定向用例，初审发现的报告退出状态问题已修复。 [主 Agent 运行记录](../../docs/reviews/K2_K3_agent_execution_log.md#2026-12-01-首轮-responses-接入) · [独立初审与复验](../../docs/reviews/K2_K3_responses_independent_review.md)

## 真实发送前待确认

1. 核实 OpenAI 组织和项目、该项目可使用 Standard Responses 与 `gpt-6-luna` 的依据，并在本机运行环境提供与项目对应的 `OPENAI_PROJECT_ID`、`OPENAI_API_KEY`。Windows 进程、用户和机器三级环境均未发现这两个变量。仓库根目录无 `.env*` 文件，当前 PowerShell 无 `Get-SecretVault` 入口。私有运行目录也缺少有效项目记录。
2. 核实该项目生效且获准的数据保留设置和处理区域，包含组织继承项和提示缓存。由获准依据写入私有项目记录并绑定本页冻结摘要。`store=false` 控制 Responses 应用状态，项目的滥用监控、缓存和区域设置需另查。 [OpenAI 数据控制](https://developers.openai.com/api/docs/guides/your-data) · [区域支持](https://developers.openai.com/api/docs/guides/data-residency)
3. 计划的页码冲突可按当前窄切片处理。若 M2 需要图 9 图题或实测比较段，请明确确认将 A04 物理 p10 的 `#/texts/445` 或 p12 的 `#/texts/559` 所需片段纳入范围，届时在发送前重新冻结。

真实调用后应附每步实际请求回执、用量、耗时、费用、双向核验结果、失败与未决范围及修订复验。当前只完成工程复验。两条通道的科研准确性、模型发现遗漏的能力、输出上限适配和实际计费均待运行观察。M2 送审仍需真实证据。 [阶段门禁](../../docs/roadmap.md#数据与评价门禁)

## 人工回查定位

建议以真实结果中出现的分歧为优先，只回查下列少量锚点。M1 用户已核对 A04 表 3 零基第 1、2 行及压力对应关系，当时用时未提供。本轮新抽检为 0 项，未发生新增抽检用时。以下其余内容及真实候选字段仍待查。

| 锚点 | 回查内容 |
|---|---|
| A04 物理 p11，表 3 `#/tables/2` 零基第 1、2、17 行 | 作者自有实测与转引比较的归属，同名行的工况和性能分别绑定，原始数值、区间及缺失符号。用 `catalystkb document evidence <IR 批次> A04 '#/tables/2' --cell <行> <列>` 定位单元格。 |
| A04 物理 p11–12，`#/texts/554` | 稳定性论断的比较主体、观察窗口、负结果，以及适用条件是否在获准片段内给出。 |
| A02，`word/document.xml` 正文 `w:p[6]`、`w:p[8]` 和首表 `w:tbl[1]` 第 1 行 | 区分装置图题、首表工况和样品归属，核对哪些条件能由 SI 支持。 |
