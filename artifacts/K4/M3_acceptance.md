# M3 独立质量审查送审

2026-12-03 · **用户已验收限定范围**，覆盖两张表的 32 项量值、四段正文的 19 项论断及七项本地只读查询用例。M3 结构化科研查询使用跨模型原文核对和确定性核验。 [验收决定](../../docs/decision_log.md#m3-限定验收) · [验收协议](M3_model_crosscheck_protocol.md)

## 独立评价及整改

| 证据 | 实测与分母 | 审议边界 |
|---|---|---|
| K4-02 定向人工抽检 | 两条见过建议值的抽检记录，共五个字段。原基线字段完整 2/5，可作值和归属判断 4/5。盲人审主评价分母 0。 | 人工主评价仍为证据不足。 |
| K4-02 独立模型审计 | 42 个模型源目标，97 个不同内容候选，对应 147 个历史候选实例。A 的 K2 已审误放 14/22，K3 为 12/14。B 和 C 的 K2 源召回均 8/32，K3 均 0/10。 | 用于错误诊断、流程比较和定向回归。 |
| K4-03 A01/A03 定向 K2 | A01 表 1 量值 0/24→24/24，A03 比值 8/8→8/8。A01 保留 12 个实测、12 个模型预测及实测平均窗口。 | 可重放作者原表及条件，性能类型与外部实验身份限制随记录保存。 |
| K4-03 A01/A03 定向 K3 | 历史批次 0/10→2/10，原 A 已判错的候选仍阻断 12/12。新版正常入口的固定清单 2/27→24/27，八项已知缺口 0/8→8/8。最终拟放行 24 条、隔离 22 条。 | 24 条已审当前修订可提交本地探索用途审议。余项为 1 漏提、1 未决、1 冲突。 |
| K4-03 A05 留出 K3 | p3 的一段正文片段和一个图题，固定清单 0/2→2/2，漏提 2/2→0/2，未决 0/2。初次两条语境隔离，最终两条拟放行、两条语境隔离。初次误放和误隔离分母均为 0，最终均为 0/2。 | 可审议作者报告的测试准备和图题限定的表征解读。正文与图中样品处理的对应性仍未决。 |

原始盲评、模型审计以及整改复验各自使用已登记分母。 [K4-02 盲评](K4-02/quality_assessment.md) · [独立模型审计](K4-02/model_audit_assessment.md) · [K4-03 整改](K4-03/review_and_regression.md)

## 可审议的本地用途

按 `k4-local-exploration-0.1` 对当前受审修订执行本地原文导航、作者报告解读和带条件的科研探索。拟提交 A01/A03 的 24 条已核验论断和 A05 的 2 条留出描述性论断，各以其本身的证据和残余限制判定。隔离与拒绝复验包含历史已判错候选 12/12 阻断、定向纠错期间的 1/1 条件错绑阻断，以及五项物理表格负例。A05 两条语境记录保持隔离，其未获证实的样品处理关联保留为用途边界。 [处置与证据位置](K4-03/review_and_regression.md) · [A05 独立复核](K4-03/a05_independent_review.md)

## 证据缺口与成本

研究探索的处置限定在当前受审修订、原文指针和已审用途。跨来源的正确率、源召回和错误放行率须由合格的来源族及可判定交集支持。生产自动放行和发布用途还需各自的质量与使用许可证据，定量特征和独立实验标签还需同实验身份、指标及测量范围闭合。 [验收协议](M3_model_crosscheck_protocol.md) · [研发路线](../../docs/roadmap.md)

A05 贡献一个留出来源、两项作者描述，已判错候选分母为 0。批量量化质量门槛还需分通道核对合格源族、目标数及可判定性。项目 API 在 A05 和历史已记录复验中的调用与费用均为 0。A05 首个任务到最终本地处置锁定约 13 分 34 秒，含技术对齐、回执修正与重放。实际席位 Token、缓存、费用和人工盲审用时未提供。 [运行与资源记录](K4-03/run_record.json) · [K4-02 质量与成本](K4-02/quality_assessment.md)

## 结构化科研查询补验方案

2026-12-03 · 用户批准结构化科研查询扩展目标、限定来源及跨模型验收方法。第一轮工作簿和接触记录已归档。本轮按跨模型原文核对、纠错复验和查询验证出具 M3 证据。 [决策记录](../../docs/decision_log.md#m3-跨模型验收方法)

| 查询用途 | 可用于筛选和匹配的记录 | 必查失效场景 |
|---|---|---|
| K2 按条件查询作者报告的量值 | 来源内实验和样品状态可定位。原文量值、单位、指标定义、基准和测量窗口按用途齐备。实测与预测带类型及各自证据。条件过滤采用验证过的可比单位和基准。 | 同配方混作同实验、实测与预测错分、转换基准不明、跨列或错脚注、缺失变零。关键字段未决时降级为带限定的原文导航或隔离。 |
| K3 按主体和条件检索作者报告的论断 | 主体、关系、适用条件、立场、作者或转引归属与证据位置齐备。查询结果附当前受审修订及限制。 | 同段条件串绑、转引归到作者、描述升级为因果、图题推断图中数值、限制或负结果丢失。条件或身份未决时保留待核状态，适用范围外的候选进入隔离。 |

1. 先核对两类用途需要的字段、已登记来源许可和来源族闭包。优先在 A01 物理 p9–11 和 A03 物理 p3–8 的登记范围内预选具备闭合证据的锚点，只冻结入选锚点必要片段。A01 性能指标和 A03 表征比值按各自定义和基准核验，跨来源筛选资格取决于指标口径是否可比。若可判定目标不足或既有接触影响原文清点的独立性，再提交最小新增窗口和理由。历史 A01/A03 和 A05 分数沿用各自分母，用于整改回归。 [既有来源准入](K4-02/admission.md)
2. 在候选匹配前锁定原文锚点、源修订、字段判定口径及两路模型各自的清单。按原文逐条对照证据并反查漏提。差异按原文裁定，修订后独立复验。
3. K2 和 K3 分别执行既定先导门槛。每通道至少 2 个合格独立来源族、10 个可判定正目标、10 个可判定候选，源目标与候选各至少 80% 可判定，且有已审的拟放行记录。跨模型原文可判定交集的候选正确率须 ≥95%、源召回须 ≥90%、关键误放须为 0。报告误放、误隔离、漏提、未决、失败及配对纠错的分子和分母。
4. 重放真实查询的命中、排除及版本切换。逐记录校验独立原文支持、确定性检查、当前修订、引用闭包和用途许可绑定，验证旧核验、错误身份和缺失关键字段均无法取得结构化查询资格。达到门槛的字段和用途提交 M3 审议，正式版本包与消费联调依 K5 台账执行。 [现行验收协议](M3_model_crosscheck_protocol.md) · [任务台账](../../docs/tasks.yaml)

### 第一轮盲人工清点

K2 每族沿用一处已验证的原表裁片。K3 从 K4-02 已冻结来源框中，在各族物理页范围内选取尚未进入其模型载荷的单页正文，按既有抽样哈希次序取首项。锚点在收集人审标签前固定。

| 文章 | K2 原表 | K3 正文 |
|---|---|---|
| A01 `10.1016/j.jcat.2024.115344` | 物理 p11 Table 1，`#/tables/0`，含表题及脚注 | 物理 p11 `#/texts/134 [0,823)` |
| A03 `10.1021/jacs.4c01077` | 物理 p3 Table 1，`#/tables/0`，含表题 | 物理 p4 `#/texts/70 [0,646)` |

冻结源包 `m3-query-source-first-0.1` 绑定 Document IR 运行 `0782f674a8924f9ab965f64e58c5c085`，SHA-256 为 `7c66fb64f625df40a2b50de2fd8d80402e59853f9e9cd9c1448634e6612e8d96`。人工工作簿位于私有目录 `.catalystkb/m3-structured-query/source-first-20261202/outputs/m3-source-first/M3_blind_reference_round1.xlsx`，交付版 SHA-256 为 `6639227de2d04feb598c8d0c2dc0f9c554ac2c428493152ea743743f4d7198cc`。验证工作簿中两处原表裁片哈希、两段原文、五个工作表、可填区域和空白候选字段。用户回传后托管人锁定提交版本及接触情况，再开放匿名候选。第一轮准备使用本机 Python 和 artifact-tool，项目 API 调用 0，尚无本轮人审结果。

本机冻结和工作簿生成命令如下。

```powershell
uv run --locked --offline python -X utf8 .catalystkb/m3-structured-query/source-first-20261202/freeze.py
& "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe" .catalystkb/m3-structured-query/source-first-20261202/build.mjs
```

第一轮回传原件已按 SHA-256 `e4623f5d3ad15e64afade40cf475fb3642b5005cacb0cd9e7fb8418a0b529aca` 留存。原文页和表裁片与下发版一致。四处锚点均标为全查，提交条目为 K2 32 项、K3 9 项。核验人栏标为 AI 辅助核验，四处既往接触状态均为不确定。接收时所填条目留待核定，当时盲人工参考可计分母为 0，匿名候选评分尚未开放。当时 K3 的提交条目数少于协议的 10 个可判定正目标门槛。

用户随后确认先看 AI 条目再逐项核对。按当时的 `k4-quality-0.1`，整份回传保留为已见建议的定向人工核查，K2／K3 盲人工参考可计分母均为 0。原始回传、接收检查及确认后的处置各自锁定。 [历史评价协议](K4-01/frozen_quality_protocol.md#盲法参考与人工抽检)

2026-12-03 · 收到第二份第一轮填写版，原件 SHA-256 为 `52d84c3949153edb9697ec4b77a7ce7757779a2c023df76f4ad526c04a9bdd2a`。原文页及裁片与下发版一致，填报 K2 32 项、K3 8 条，四处均标为已查完，工作簿登记用时合计 34 分钟。用户确认该批次由未接触前次条目的 AI 辅助生成。按用户提供的模型辅助原文清点留存，K2、K3 盲人工参考分母均为 0。 [决策记录](../../docs/decision_log.md#m3-结构化科研查询补验目标)

Zou Table 1 的 T、P、H₂/CO₂ 和 GHSV 随对应条件列绑定到性能量值。按当前字典，温度、压力和空速归 `ConditionPoint`，进料比归进料条件，性能值按 `MetricDefinition` 和 `Observation` 登记。程序对照已锁定的表布局，核对 24 个唯一的条件、指标及类型组合，以及每项的四个工况值和单位。K2 的 A01 提交计数为 24 项性能量值，其中实测与预测各 12 项。四个工况字段随量值核查，不计入观测项数。 [数据字典](../../docs/data_dictionary.md#实验运行指标与观测)

### 用户指定的原文对照清单

2026-12-03 · 用户指定第二份填写版用于后续候选比对。已锁定 `m3-query-source-reference-0.1`。每项附工作簿原行、稳定编号、源修订和证据锚点。K2 32 项由 A01 24 项与 A03 8 项组成，K3 8 条由两族各 4 条组成。清单保留用户确认的 AI 辅助生成来源，并作为新验收协议的对照输入。 [决策记录](../../docs/decision_log.md#m3-结构化科研查询补验目标)

私有清单 `.catalystkb/m3-structured-query/source-first-20261202/selected-source-reference.json` 的 SHA-256 为 `c28190e195ec19cddc4b78391cae14cc05f8061827e3cee23c2a60310d68c050`。使用下列命令验证工作簿、源包与来源处置的绑定，并按原行重建清单。两次执行的字节结果一致，项目 API 调用 0。

```powershell
uv run --locked --offline python -X utf8 .catalystkb/m3-structured-query/source-first-20261202/lock_reference.py
```

用户补充该清单由 DeepSeek Pro High 生成。现有原表和正文窗口上的双模型对照用于核查清单内容及覆盖。人工定向复核改用已填好的陈述和原文线索，每项只需选择一致、有出入或看不清，有出入时可补一句原因。 [本轮决策](../../docs/decision_log.md#m3-结构化科研查询补验目标)

### DeepSeek 与 Codex 原文对照

2026-12-03 · DeepSeek Pro High 为用户报告的模型配置。K2 用已锁定的 K4 原文复验重放和填写版逐行对照。K3 先由 Codex GPT-6 Luna Medium 仅看两段已批准原文独立清点，封存后由另一 GPT-6 Luna Medium 席位对照两份清单及原文。两席复用既有线程各续派一次，项目 API 调用 0。 [A01/A03 原表复验](K4-03/review_and_regression.md)

| 范围 | 结果 | 对照口径 |
|---|---|---|
| A01 K2，PDF p11 Table 1 | 24/24 一致 | 指标、原值及单位、工况、原表对应列、实测与预测类型、实测脚注窗口。 |
| A03 K2，PDF p3 Table 1 | 8/8 一致 | 原报 Cu/Zn 比值、来源样品行、ICP-MS 体相列与 XPS 表面列、制备态及表中单位未标明。 |
| K3，A01 p11 与 A03 p4 两段正文 | DeepSeek 8 条中 5 条一致，3 条范围需收窄 | 两份清单覆盖三条的原文核心陈述，DeepSeek 条目带有额外限定。Codex 另记 1 条 A01 设计建议总述，属于拆条粒度差异。 |

三处范围差异均已在精简复核表首屏给出原文短句。A01 的锌物种建议保留对所选载体及调锌含量的限定，浸渍法适用性没有在该句交代。A03 的高、低锌负载样品用原句所给称谓，未明身份保留待判。A03 的壳层按该句写作 Zn 壳层，氧化态待判。跨模型对照给出本窗口的逐项核对结果。 [验收协议](M3_model_crosscheck_protocol.md)

私有运行目录为 `.catalystkb/m3-structured-query/source-first-20261202/deepseek-comparison/`。K2 对照摘要为 `9d69eff92491f84a2f605552f92894bb5a5351165aa0b7a93eee5ac1ff6d9772`，Luna K3 清单锁为 `e4fd3db5f78a9f30758c97c01246652eecf14751cb836a2dea6976bca6ab81cb`，匹配回执为 `98c62c40eeb018af0301d8b06a188b388d7452a555db18f3f7c8e598ec94f665`。保留两席原始回执并从冻结原文恢复少量软连字符，最终引用按连续字符区间核验。复核表 `outputs/m3-model-comparison/M3_原文核对.xlsx` 的 SHA-256 为 `ffdd6392f293b886ffe9eb8588b35aeab1b76b27237e4c444ce0f6510d55b3f3`。已检查可填下拉范围、三个工作表及 32 行 K2 展示，并检查首屏渲染。

```powershell
$comparison = '.catalystkb/m3-structured-query/source-first-20261202/deepseek-comparison'
uv run --locked --offline python -X utf8 "$comparison/compare_k2.py"
uv run --locked --offline python -X utf8 "$comparison/prepare_k3_match.py"
uv run --locked --offline python -X utf8 "$comparison/assemble_review.py"
& "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe" "$comparison/build_review.mjs"
```

### 按跨模型协议完成本轮原文复验

2026-12-03 · 用户批准以跨模型核对替代 M3 的盲人工验收环节。按 `m3-model-crosscheck-0.1`，K2 两表的 32 项核心字段已经对照一致。K3 的 8 条实质论断由 5 条初次一致和 3 条收窄后复验支持组成。三条修订保留原编号、原记录哈希及新修订哈希。独立 Luna Medium 席位按冻结引文与新修订重新核验，三条均支持。A01 设计建议前的引导总述经复核作为上下文保存。

| 受影响记录 | 当前证据支持的范围 |
|---|---|
| A01 `A01-P1-001` | 调节锌含量以优化选定氧化锆载体上的锌物种，作为作者的设计建议。 |
| A03 `A03-P1-002` | 文段限定 XRD 表征对象为最低和最高锌负载量的样品，材料身份细化保留未决。 |
| A03 `A03-P1-003` | 为避免载体峰重叠，文段记载仅测量无载体、带 Zn 壳层的立方体，壳层氧化态保留未决。 |

这些计数是四个已冻结锚点内的内容核对。K3 有 8 个实质论断，批量量化门槛仍缺至少 2 个可判定正目标及对应候选。结构化查询的命中、排除和修订切换按实际入口另作验证。 [验收协议](M3_model_crosscheck_protocol.md)

私有复验账 `m3-crosscheck-verification.json` 的 SHA-256 为 `cd2aadd3bc0e0ba7593f29dfc755e4f72c0d709743322fb605d5e1bb4e60ff1a`。独立工程复核明确了源侧与候选侧分母、K2 既有证据的形成时序、逐项支持与查询验证的范围。项目锁校验通过，88 项回归通过。项目 API 调用 0。

```powershell
uv run --locked --offline python -X utf8 .catalystkb/m3-structured-query/source-first-20261202/deepseek-comparison/verify_m3_correction.py
```

本轮补样在清点前按既有抽样次序冻结 A01 物理 p11 `#/texts/132 [0,1207)` 和 A03 物理 p3 `#/texts/49 [0,441)`。私有 `deepseek-comparison/k3-extension-source-only.json` 的 SHA-256 为 `592bc6ac5c09cd5584ff73ced7cfc3c81c5f5205e7c64927f3b08c076f56000a`。

### K3 补样与本地查询实测

2026-12-03 · GPT-6 Luna Medium 先只读两段冻结原文，清点 A01 六项和 A03 五项。程序校验逐条引文后封存 Luna 清单，封存 SHA-256 为 `5ac3afa78f49eecff3285597e5510d9d4b4922fad967f6216fc62d0a31a0ecba`。随后读取用户交付的 DeepSeek 文档并按原始字节归档，SHA-256 为 `4597a30f6b08777389b4bf4032340312c84896bbfddd4d37fdbb86de7d48960d`。本轮 DeepSeek 的具体配置和运行遥测未随提交提供。 [独立复核](K4-03/m3_supplement_independent_review.md)

| 范围 | 初次对照 | 修订复验 | 按来源粒度计入 |
|---|---|---|---|
| A01 p11 `#/texts/132` | DeepSeek 9 条中 5 条支持、4 条需收窄，完整覆盖 3/6 项 | 4/4 新修订获支持 | 6 个新增目标、6 个去重核验候选 |
| A03 p3 `#/texts/49` | DeepSeek 5 条全部支持，完整覆盖 5/5 项 | 沿用本轮初次支持 | 5 个新增目标、5 个去重核验候选 |
| 两族合计 | 10/14 条支持，完整覆盖 8/11 个目标 | 14/14 条支持，完整覆盖 11/11 个目标 | 合并原有 8 条后，两侧均为 **19 项**，达到每侧至少 10 项的门槛 |

A01 的分散与孔网络、覆盖度与放大解释、反应后观测与物种推断三个组合分别按同一来源目标对齐，拆分项均获支持才算完整覆盖。四条修订为 `A01-2`、`A01-3`、`A01-6`、`A01-8`，保留原文的推断和解释强度。四个原申报偏移经唯一原文字面恢复为可重放位置，原申报值留存。A01 半句中未写出的表征手段、前文内部引用的具体位置，以及 A03 粉末样品的具体身份和 Si 校准峰来源保留未决。对照账逐项记录范围、引文、原始候选和修订指纹。

使用已核验的 K4 记录装载独立内存 SQLite 快照，启用 `PRAGMA query_only=ON` 后执行下列查询。投影前用现有本地探索门禁重算存档处置。查询按记录、当前修订、来源修订和用途同时连接核验。

| 输入场景 | 实际结果 |
|---|---|
| A01 K2 实测 XCO₂，593 K、5 MPa、H₂/CO₂ 为 4、GHSV 为 24,000 cm³ h⁻¹ gcat⁻¹ | 命中 1 条 `A01-r6-c1` |
| 同一查询仅将温度改为 594 K | 0 条 |
| A01 K3 已支持条目的主体和条件原文字面 | 命中 1 条 `A01-K3-row14` |
| A01 K3 实际未决条目的主体和条件原文字面 | 0 条，`A01-K3-row0` 仍隔离 |
| `A01-r6-c1` 在旧快照有旧核验，切换到当前修订后只给旧核验，随后补入当前核验 | 依次为旧修订 1 条、0 条、当前修订 1 条 |

**七个本地查询用例通过。** 支持范围为核验记录的完整工况精确匹配，以及 K3 主体和条件字面的精确往返。单位换算、别名和条件子集匹配待对应入口验证。用户验收此限定范围，并另行授权 K5-01 的本地实现。 [本地执行授权](../../docs/decision_log.md#k5-01-本地执行授权)

K3 逐项结果在私有比较目录的 `m3-k3-extension-verification.json`，SHA-256 为 `b492b96bf551449bb4b162d8dc8dfab5d48e568c6290aa8cd53bac10259cfd22`。查询完整输入和输出在 `.catalystkb/k4-03/m3-local-query-probe-v2.json`，SHA-256 为 `a54c24affae892e65a1f88642b68ddf6b4ae2ca1ee9785b304c142e2cc63cdf5`。项目 Python 3.12.13，`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。88 项项目回归和离线锁校验通过，项目 API 调用 0。

本地文件时间显示 13:32:45 封存 Luna 清单，13:32:46 生成含 DeepSeek 的对照任务，时区为 Asia/Shanghai。复用四个 Codex 子席位，共续派十次。GPT-6 Luna Medium 承担清点、对照与复验，GPT-6.1 Terra High 承担只读工程审核。整批对照和 A03 的首个分派均未出具结果，随后按来源分别完成。可用模型 Token、缓存命中和席位计费遥测未提供。K4 历史重放及五类物理表格反例复验通过。

```powershell
uv run --locked --offline python -X utf8 artifacts/K4/K4-03/m3_k3_extension.py seal
uv run --locked --offline python -X utf8 artifacts/K4/K4-03/m3_k3_extension.py stage
uv run --locked --offline python -X utf8 artifacts/K4/K4-03/m3_k3_extension.py split
uv run --locked --offline python -X utf8 artifacts/K4/K4-03/m3_k3_extension.py prepare-reverification
uv run --locked --offline python -X utf8 artifacts/K4/K4-03/m3_k3_extension.py score
uv run --locked --offline python -X utf8 artifacts/K4/K4-03/m3_query_probe.py
uv run --locked --offline pytest -q
uv lock --check --offline
```
