# LP-04 V3.1 评分交付审核

2026-12-11 · 建议验收本地评分交付。概率组两项主指标分母均达到 100。相关召回率 283/297，双侧 95% Wilson 区间为 [92.2442%, 97.1716%]，下限低于 95%。可判精确率 283/299，区间为 [91.4853%, 96.6797%]，下限达到 90%。联合门槛未达，`LP_SCREENING_QUALITY` 和 LP-05 执行授权均为 `pending`。评分交付仍为 `in_review`，待用户验收。 [批准判法](../protocol/blind_evaluation_protocol.md#指标与获准判法) · [任务台账](../../../../docs/tasks.yaml)

## 复验结果

- 从冻结的托管映射核对盲 ID、DOI、组别及题录版本指纹。450 个盲 ID 和 450 个版本均一一对应，概率组 400、挑战组 50。冻结预测处置逐条匹配正式评分输入。
- 从 13 批复筛回件和两批原补评回件读取 489 个研究部分，逐行核对回件哈希、来源、行号、相关性标签及边界。388 条复筛样本相对原 A/B 标签有 34 条变更，其余 354 条标签一致。37 条和 25 条补评样本沿用各自封存标签。282 条有边界，168 条明确为 `none`。评分参考按用户批准用于对照，保留封存 AI 复筛及 Codex AI 补评来源。用户已免去对 V3.1 判据变化的额外复核。 [参考选用决定](../../../../docs/decision_log.md#lp-04-v31-沿用现有复核参考评分)
- 从回件和冻结预测重新逐格计数。两组矩阵与暂定输入和正式结果一致。两组各 16 类边界的覆盖数、矩阵以及误排和误纳的分子、分母与最低分母判断均一致。正式评分入口的重放结果与封存 JSON 内容一致。 [正式评分报告](v3_1_scoring_report.md) · [原独立复算](v3_1_scoring_independent_review.md)

## 审核发现与修复

送审报告多处中文在文件字节中已被 ASCII 问号替代，台账两处说明有同样问题，并有正式评分仍待完成的旧状态。依据原封存结果、回件声明和评分判法修复报告与台账，恢复两组矩阵的独立表头，并逐项标注边界分母不足。原报告副本保存在私有 `.catalystkb/lp04/v3_1_scoring_report_as_submitted.md`，SHA-256 为 `086307e221170bf14455f23999835d4a25a416e89c959839a9070bb0674db833`。评分代码、参考与预测封存件保持送审字节。

## 复验入口及环境

Git 基线为 `01e888c978e5d106008aca1069556bc001aea5f3`，审核开始时工作树已有未提交变更。实际解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。适配器版本为 `lp04-v3.1-local-adapter-1.0`，源码 SHA-256 为 `4033c69ef13cb2180cc689b8d2290a4a7c89a84555c7eec86c9ea0026f40bd81`。托管复验脚本 SHA-256 为 `34f846ef8788ad09a22a041b02c134c70e58ba653a6bd9333e40d0fa063c02f1`。

```powershell
uv run --offline --locked --no-sync python -m pytest tests/LP/test_lp04_score_v3_1.py tests/LP/test_lp04_evaluation_v2.py -q
uv run --offline --locked --no-sync python .catalystkb/lp04/build_auxiliary_reference_450.py --verify
uv run --offline --locked --no-sync python .catalystkb/lp04/verify_rescreen_supplement_388.py --verify
uv run --offline --locked --no-sync python .catalystkb/lp04/v3_1_acceptance_recount.py
uv run --offline --locked --no-sync python -m catalystkb.lp04_score_v3_1 .catalystkb/lp04 b74cefcb5a4a7c9f930f2bf172b1528a94a2dd6d3284b58e22c6524b7f10cb75
$pin = "$env:USERPROFILE/.vscode/extensions/openai.chatgpt-26.1201.41126-win32-x64/bin/windows-x86_64"
$env:Path = "$pin;$env:Path"
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 verify
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 replay --batch all
```

定向评分用例 13 项通过，两个参考验证入口及托管复验均通过。已核对冻结 CLI 的 SHA-256，计划验证覆盖 45 批 450 个版本，重放输出与原封存 JSONL 的 46 行逐行一致。本次审核新增真实预测、项目 API 调用、LP-05 全量筛选及子 Agent 调用均为 0。
