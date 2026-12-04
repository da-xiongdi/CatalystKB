# K4-02 独立评分记录

2026-12-01 · 评分代码由 `/root/score_engine`（请求 GPT-6.1 Terra High）编写，使用合成账检查重复附加误差、隔离造成漏提、整组遗漏和误拒分母。托管集成补充了拒绝态召回与显式配对反例。合成检查退出 0。 [评分与反例](score.py) · [反例执行入口](check_score.py)

独立复算由 `/root/score_replay`（请求 GPT-6.1 Terra High）执行。该席位只读取两个脱敏判定账和评分程序，未获分派人工参考、原文和方案映射。两个评分命令退出 0，人审账结果 SHA-256 为 `39c39dae6bc8c13f7649ad6387ee034329c85c216abc26af47dab30c211d25bf`，模型诊断账为 `1f1f69520acdaa6b8a9e3cba1f548d0244930d66558fd65bcde1bc9860e6d017`。托管复算与两份结果逐字节一致，随后按方案映射汇总。 [输入与输出指纹](run_record.json) · [揭盲后摘要](scoring_summary.json)

评分可重放性覆盖固定判定账和计数。B1 的源侧语义覆盖、部分 IR 地址、A01 来源修订摘要误绑，以及没有完整人工主锚点的限制随报告保留。 [评价报告](quality_assessment.md)
