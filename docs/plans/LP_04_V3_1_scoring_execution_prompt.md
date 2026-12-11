# LP-04 V3.1 评分执行指令

在 `D:\work\CatalystKB` 执行。先读 [项目规范](../../AGENTS.md)、[任务台账](../tasks.yaml)、[项目管理](../project_management.md)、[本轮参考选用决定](../decision_log.md#lp-04-v31-沿用现有复核参考评分) 和 [已批准评分口径](../../artifacts/LP/LP-04/protocol/blind_evaluation_protocol.md#指标与获准判法)，检查 Git 状态。目标是用现有封存参考为 V3.1 原 450 条预测评分，交付可重放的评分证据。参考标签按原回件采用，准备和执行只核对文件、来源、盲 ID、版本及组别，不另制评阅包，不重判 V3.1 判据影响。全过程本地离线，真实预测、项目 API 调用和 LP-05 全量筛选的新增次数均为 0。

## 从暂定复算检查点续作

先读[评分检查点](../../artifacts/LP/LP-04/evaluation/v3_1_scoring_checkpoint.md)和[暂定独立复算](../../artifacts/LP/LP-04/evaluation/v3_1_scoring_independent_review.md)。沿用已校验的六份冻结输入、45 库重放回执和 450 条绑定。核对指纹后从以下未完成项继续。暂定输入 `.catalystkb/lp04/v3_1_scoring_input_provisional.json` 的 SHA-256 为 `296ae1343263351e5dd9fb1ea03dc8f724072a5ce1eaf469a310f0668d0e8a25`，保留为对账证据。正式输入和输出用独立路径。

1. **从已采用的回件绑定边界。** 388 条按最后一次封存的 13 批完整回件逐盲 ID 读取边界，包含标签保持的 354 条。另 37 条和 25 条各绑定原选用补评回件，技术解析可复用已有校验函数。核对回件、批次绑定及各研究部分标签，按批准枚举去重汇总。保留每条边界的来源、回件指纹及对应行或研究部分。区分回件明确登记 `none`、字段缺失、来源无法绑定及覆盖不足。以原回件的相关性标签计分，不从预测、抽样候选线索或事后科研判断补参考标签。
2. **补齐可重放的评分入口。** 托管侧直接从已封存托管映射和样本清单生成独立成员账，精确覆盖概率 400、挑战 50。参考与预测分别从各自冻结证据生成，以同一成员账实际字节 SHA-256、样本及运行配置摘要绑定。封存回执登记三份文件各自的实算 SHA-256 和上游指纹，评分入口按封存回执验算文件字节、逐条盲 ID、组别与版本指纹后，复用原三维评分逻辑。暂定脚本的占位摘要和由评分行反推的成员账仅用于对账。新入口独立放置，原 V2 入口和 V3.1 冻结源文件保持原字节。评分席接收脱敏数据，DOI 映射留在托管侧。
3. **通过回归后运行正式评分入口。** 用合成测试覆盖正确绑定、文件字节或摘要错绑、版本与组别错绑、重复成员及参考与预测同步漏行。复验原评分入口和 V3.1 只读重放。从正式入口输出两组 3×4 矩阵、主指标分子分母、Wilson 区间、各边界覆盖与误排误纳，以及未决和失败。将正式矩阵与暂定复算逐格对账。参考相关 297 条中，暂定有 283 纳入、12 排除、1 待确认、1 技术失败。边界入账只增加归因与覆盖证据，矩阵或主指标出现差异时先排查来源和绑定。
4. **独立复算并送验。** 复用原只读审核席，从最终脱敏文件及封存回执独立复算分组、矩阵、边界覆盖、两个主指标和门槛。将正式报告写入 `artifacts/LP/LP-04/evaluation/v3_1_scoring_report.md`，把最终独立结论单独保存并链接原暂定复算。记录实际命令、文件哈希、测试及参考来源，更新 `docs/tasks.yaml` 并将评分交付提交用户验收。若相关召回率的双侧 95% Wilson 下限复算仍低于 95%，登记「召回门槛未达」，质量门禁继续待通过。交付完整性、数值门槛和 LP-05 执行授权分别判断。可附只读归因表，按误排、待确认、技术失败分别列出相关漏纳及可定位的原因；配置整改和新一轮预测留待单独决定。

## 1. 核对冻结输入

临时把原封存 CLI 加入当前进程 `PATH`。若该路径失效，从执行报告所记的原扩展包恢复同一二进制并校验 SHA-256 `c6daa68b459c8065c5b44209be4cdf3863e4faafa9a82de95e9f46a9cc732b4c`。

```powershell
$pin = "$env:USERPROFILE/.vscode/extensions/openai.chatgpt-26.1201.41126-win32-x64/bin/windows-x86_64"
$env:Path = "$pin;$env:Path"
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 verify
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 replay --batch all
uv run --offline --locked --no-sync python .catalystkb/lp04/build_auxiliary_reference_450.py --verify
uv run --offline --locked --no-sync python .catalystkb/lp04/verify_rescreen_supplement_388.py --verify
```

| 输入 | 文件和 SHA-256 |
| --- | --- |
| 冻结抽样清单 | `.catalystkb/lp04/round-3d-v1/manifest.json` · `66c987867f2b5f00a588d8bdbd477b98ead423bd279394a024b9e3649837b897` |
| V3.1 执行计划 | `.catalystkb/lp04/round-3d-supplemental-v3-1/execution-plan.json` · `0d33b89c7b2764dbfece55b3bbc0fe4b6f011288ca94556f196e9e0b97d9a6c2` |
| V3.1 逐版本重放证据 | `.catalystkb/lp04/round-3d-supplemental-v3-1/full-pool-evidence-20261210.json` · `0f63a82e0c91d07c314b27f5c33063925fa11f7d3a732429cea3b4d72b34efaf` |
| 450 条已合并参考 | `.catalystkb/lp04/lp04-3d-auxiliary-reference-450-v1.csv` · `f9cd351fb2675f7ca3fb0bd3a2bbbca04caf2800a30b35bc12037a9ea150222f` |
| 388 条最后一版已封存复筛 | `.catalystkb/lp04/lp04-rescreen-388-v1-supplement/lp04-rescreen-388-v1-supplement.zip` · `cd7de54446209a61907dda49bfa143a219690e2307a89902c59a30b9deb19222` |
| 末版相对原 A/B 标签的变更记录 | `.catalystkb/lp04/lp04-rescreen-388-v1-supplement/changes.csv` · `c536510e59ff9cf5c58bee7be210b46b640f5ae94d808399d522056b8a12125f` |

预测复验应有 45 批、450 个版本，概率 400、挑战 50。逐批比对新重放回执与已封存证据中的运行 ID 和库指纹。预测全池处置应为纳入 336、排除 110、待确认 3、技术失败 1。源文件或版本绑定不一致时，先定位并记录具体差异，暂停评分。

## 2. 从已有回件生成评分输入

以 450 条 CSV 为基底。其中 `ab_agreement` 的 388 个盲 ID 采用最后一版已封存复筛标签。可在封存包验证通过后应用已经对账的 34 条 `changes.csv` 记录，其余 354 条标签沿用。对每条变更核对它属于该 388 条，且 `original_label` 与原 CSV 一致。 `third_party_37` 和 `third_party_25` 两批共 62 条沿用合并 CSV 中的标签。记录参考的原来源和采用版本，不把 AI 或来源待核实的回件改记为人工判读。应用既有变更后，概率组参考应为相关 297、不相关 103，挑战组为相关 34、不相关 16，共 450 条。

托管侧复用 `.catalystkb/lp04/prepare_independent_review_25.py` 的 `frozen_context()` 获取原盲 ID 绑定。用托管记录的 `snapshot.versions[0].identity.input_sha256` 对齐预测证据的 `versions[].fingerprint`，同时核对 DOI 和组别。450 个盲 ID 与 450 个版本指纹必须各自唯一且两侧覆盖完全。将文件指纹、合成规则和来源计数登记到私有评分回执。评分侧只接收盲 ID、组别、版本指纹、参考标签、已登记的参考边界和冻结预测处置。托管映射保留在原本地权限边界内。

## 3. 算分与独立复算

现有 `lp04_evaluation v2` 入口接收单一预测库和封存人工参考。为本次 45 库与获准的混合来源参考做一个独立的本地评分适配入口，复用 `catalystkb.lp04_evaluation._score` 的 `BOUNDARIES_V2` 和 `v2=True` 统计逻辑，沿用双侧 95% Wilson 区间。保留原评分入口和被 V3.1 计划绑定的源码字节。适配入口用评分输入文件的实算指纹绑定成员账、预测与参考，先校验 400/50 名额、重复、遗漏、组别和指纹错绑。用合成样例验证至少一个正确绑定和一个错绑拒收，再对获准的实际参考执行评分。

- 分概率组和挑战组输出三态参考 × 四态预测的矩阵。报告分子、分母和比例，包括相关召回、可判精确率、保守精确率下界、保留召回、误排、误纳、待确认与技术失败。保留原有未决及失败状态。
- 概率组主指标的最低分母各为 100，相关召回率和可判精确率的双侧 95% Wilson 下限分别须达到 95% 和 90%。报告两个指标各自的门槛结果。挑战组只作描述。
- 取相应参考回件里已登记、且可绑定到本次采用来源的边界标签。原合并 CSV 只含相关性标签及来源，边界统计需从对应已封存回件取证。缺失或无法绑定的边界单列、标明证据不足。只有实际覆盖且分母达到原约定的边界报告比率，不用预测反推参考边界。
- 主 Agent 汇总并保管输入。由独立只读审核席复算 3×4 矩阵、主指标分母、Wilson 区间及门槛结果。若使用独立 Agent，优先复用本轮 Terra High 审核线程。新启时显式指定 `gpt-6.1-terra`、`high`、`fork_turns=none`。审核席使用脱敏的评分输入和原判法。

## 4. 交付

在 `artifacts/LP/LP-04/evaluation/v3_1_scoring_report.md` 记录评分、分组和边界统计、已采用参考的实际来源、门槛计算及未决项。独立复算单独落盘。私有留存实际命令、解释器路径和 `uv.lock` 指纹、输入输出 SHA-256、适配器版本、测试及评分回执。评分指标结果、参考用途及 LP-04 和质量门禁验收分别登记，主 Agent 更新任务台账并提交用户验收。LP-05 继续按其独立授权执行。
