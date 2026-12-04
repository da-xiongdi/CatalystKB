# M2 验收材料

**2026-12-01 用户验收通过。** K2 与 K3 的当前修订均完成独立双向原文核验。K2 为 **7/7** 候选支持，K3 为 **13/13** 候选支持。两通道各对 **13/13** 冻结片段给出处置，最终模型核验未报告漏提。结论适用已冻结片段和科研原型。 [验收登记](../../docs/decision_log.md#m2-用户验收) · [运行清单与修订摘要](codex_run.json)

## 批次与边界

2026-12-01 · `0.2-codex-pilot`。本轮由用户批准改走 Codex 科研原型，两通道以同一正文和 SI 的 13 个冻结片段开展提取和独立核验。输入为 Document IR `0.2`、定位 `k1-source-1`、批次 `0782f674a8924f9ab965f64e58c5c085`，清单摘要 `1fdeb9caeb3daccad1b688ad800288b31778c98f6c65d6ad4d25f038f8c8692e`。许可、资产哈希、逐片段定位和计划页码差异随预检留存。 [执行授权](../../docs/decision_log.md#k2k3-codex-科研原型执行授权) · [冻结与许可](real_pilot_preflight.md#冻结与许可)

表 3 的冻结范围为 17 条数据行中的第 1、2、17 行，SI 首表为 6 条数据行中的第 1 行。补充范围是表头及相关表注、A04 p4 表征探针、p11–12 稳定性段、A02 装置图题和首表表题。整组遗漏的分母基于 13 个冻结片段。A04 物理 p10 图 9 图题和 p12 实测比较段、表中其他行及转引原件均在本次冻结范围之外。

## K2 实验候选与复验

原稿提取 7 条。首稿存在字面 Unicode 转码、大小写及稳定性片段锚点问题，本机对照冻结文本恢复了 11 处单一匹配引文及 2 处 `st` 锚点。修订校验保留 5/5 指定数据行、全部非空列及两条区分对象的稳定性候选。相同配方标签的 2、5 MPa 实验行保留不同来源身份。首次独立核验判定 6 条候选支持、1 条未决，原文方向覆盖 12 个片段，装置图题 1 个仅作上下文。

在 `t17` 修订中保留商业比较行对 `[46]` 的归属、原有区间、破折号和空速字面值，并明示缺失原因、指标基准、采样窗口与样品身份的未知。本机补足 4 个未知条目的表格列定位，复验绑定新修订。最终独立核验 **7/7 候选支持**，原文方向 **12 个覆盖、1 个上下文、0 个遗漏**，在冻结范围内未见回归。表格精确采样时点、跨表样品实例关系及小写空速字符语义仍缺证据，稳定性试验的 100 h 仅作陈述观察时段。 [K2 复验记录](../../.catalystkb/m2-codex/k2-reverify.notes.md)

## K3 条件化知识候选与复验

首稿 6 条混入 K2 记录类型。Luna 按 K3 契约重提得到 9 条，本机恢复 2 处转码后的引文。首次核验报告以相关表题候选充作 6 个片段的直接覆盖，确定性检查拦截。对齐引用后，首次有效核验得到 2 条支持、7 条有误，原文方向为 4 个覆盖、3 个上下文、6 个遗漏片段。6 个遗漏片段关联 4 条应补的表格观察及两套表头。

Luna 纠错会话生成空修订，本机保留该结果，按独立 Luna 核验报告逐条转录修订，补回正文 3 条与 SI 1 条有条件的表格观察。修订共 13 条。复验判定 10 条支持、3 条空速单位有疑，原文方向 10 个覆盖、3 个上下文、0 个遗漏。后续修订把 `t1`、`t2` 空速字面和单位判定分开，显式保留未归一的单位。`t17` 的单位字段在前修订已经为空，保留这一状态和审核分歧。表题的 G/W 定义保留为独立的文本上下文。 [首次有效核验](../../.catalystkb/m2-codex/k3-verify.notes.md) · [首轮复验](../../.catalystkb/m2-codex/k3-reverify.notes.md)

终轮由另一独立 Luna 会话审验新修订，**13/13 候选支持**，原文方向 **10 个覆盖、3 个上下文、0 个遗漏**。终轮逐列确认了 3 条比较观察的空速字面和未知单位，并分别核对压力和温度的表头单位。CZA 两个指标的下降、作者提出的失活解释，以及对另一催化剂的有保留稳定性论断各自记录。稳定性段缺失的其他工况保持未知。 [终轮核验](../../.catalystkb/m2-codex/k3-reverify2.notes.md)

## 可重放证据

真实材料、任务、候选和审验 JSON 存本机私有目录 `.catalystkb/m2-codex/`。每个派发任务固化版本、冻结摘要、明确的来源投影及前序修订摘要。验证任务输入只有冻结原文和当前待核候选的定位投影。重放重新核验源字面、各方向分母和修订依赖。两个方向同一份结果分别记录 `candidates` 和 `sources`，模型检查结论保留为模型证据。

```powershell
uv run --locked --offline python -m catalystkb.prototype_codex replay k2 align
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 align
uv run --locked --offline python -m catalystkb.prototype_codex replay k2 verify
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 verify
uv run --locked --offline python -m catalystkb.prototype_codex replay k2 correct
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 correct
uv run --locked --offline python -m catalystkb.prototype_codex replay k2 reverify
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 reverify
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 correct2
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 reverify2
uv run --locked --offline python .catalystkb/m2-codex/literal_alignment.py
uv run --locked --offline python .catalystkb/m2-codex/k3_integrate_review.py
uv run --locked --offline python .catalystkb/m2-codex/k3_bound_units.py
uv run --locked --offline pytest -q
uv lock --check --offline
git diff --check
```

Git 基线 `a621123cda80d1e73be5e27379aeb380ea4d5f16`，工作区含前轮 K1/K2/K3 实施改动。Python `3.12.13`，实际解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，uv `0.10.12`，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。 [本机入口](../../src/catalystkb/prototype_codex.py)

全量回归 **74 项通过**，记录用时 3.14 秒。锁核查解析 12 项。独立工程复验关闭了后置 `align` 可能改变冻结核验父修订的问题，历史失败与复验仍能分别回放。命令退出 2 的有效历史报告保留失败和未决处置，当前两份复验均退出 0。中间失败文件、重放脚本、任务和结果摘要都记录在运行清单。 [独立工程复验](../../docs/reviews/K2_K3_codex_independent_review.md) · [运行清单](codex_run.json)

Codex 科研席位请求 `gpt-6-luna` Medium，5 个独立线程、10 次续派。工程审核复用 1 个既有 Terra High 线程、续派 2 次。首份任务冻结至终轮结果落盘约 19 分 9 秒，含本机工程与整改等待。席位回执未提供可归因的后端 token、缓存、实际模型档位或费用。项目运行端 API 预留与请求均为 0，API 费用 US$0。 [执行记录](../../docs/reviews/K2_K3_agent_execution_log.md#2026-12-01-codex-科研原型)

## 人工回查

本轮新增人工抽检 **0 项、0 分钟**。沿用 M1 已核对的 A04 物理 p11 表 3 零基第 1、2 行和 2、5 MPa 对应关系，M1 的实际用时未提供。本轮人工未查项为其他行及字段、稳定性段、SI 首表与装置说明。验收时优先回查以下分歧或高影响证据，正文与 SI 合计约 10 分钟供估算。 [M1 人工抽检](../K1/M1_acceptance.md#必要人工抽检)

| 证据 | 回查重点 |
|---|---|
| A04 物理 p11，表 3 零基第 17 行 `#/tables/2` 与表题 `#/texts/552` | 转引 `[46]`、范围、空速大小写和转换率破折号。可用现有 `document evidence <IR 批次> A04 '#/tables/2' --cell 17 6` 回查缺失单元格。 |
| A04 物理 p11–12，`#/texts/554` | CZA 两个指标各自的变化、100 h 观察及作者对失活的解释。与 3% CuZnOZrO2 的有保留稳定性对照分开回查。 |
| A02 `w:p[8]`、`w:tbl[1]` 第 1 行及 `w:p[6]` | 首表的四个指标与工况、装置图题的证据范围，以及 SI 与正文之间是否具备可确认的样品实例关系。 |
