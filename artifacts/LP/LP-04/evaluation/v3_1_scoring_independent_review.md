# LP-04 V3.1 独立评分复算

复算时间：2026-12-10。只读脱敏暂定输入 `.catalystkb/lp04/v3_1_scoring_input_provisional.json`，SHA-256 `296ae1343263351e5dd9fb1ea03dc8f724072a5ce1eaf469a310f0668d0e8a25`；使用项目 `.venv/Scripts/python.exe`，独立按原协议计数和 Wilson 公式计算，未调用评分适配器。450 行、450 个唯一 ID 和版本指纹；概率组 400、挑战组 50。此复算仅核对该输入的内部统计，未独立核对托管映射及原始回件。

矩阵列顺序为 include / exclude / uncertain / failed：

| 组 | 参考 | include | exclude | uncertain | failed |
|---|---|---:|---:|---:|---:|
| 概率 | relevant | 283 | 12 | 1 | 1 |
| 概率 | irrelevant | 16 | 85 | 2 | 0 |
| 概率 | unjudgeable | 0 | 0 | 0 | 0 |
| 挑战 | relevant | 32 | 2 | 0 | 0 |
| 挑战 | irrelevant | 5 | 11 | 0 | 0 |
| 挑战 | unjudgeable | 0 | 0 | 0 | 0 |

概率组相关召回 283/297 = 95.2862%，双侧 95% Wilson 区间 [92.2442%, 97.1716%]，分母达 100，但下限未达 95%，该项不通过。可判精确率 283/299 = 94.6488%，区间 [91.4853%, 96.6797%]，分母达 100 且下限达 90%，该项通过。两项联合的数值门槛未通过。保守精确率同为 283/299；保留召回 284/297 = 95.6229%，区间 [92.6562%, 97.4244%]。误排 12、误纳 16，最终未决 3/400、失败 1/400、参考不可判 0/400。

挑战组仅描述：相关召回 32/34 = 94.1176%，可判精确率及保守精确率均 32/37 = 86.4865%，保留召回 32/34；误排 2、误纳 5，最终未决和失败均为 0/50。

输入来源自报：概率组 344 条 `ab_agreement`（`a_ai_prefill_b_unverified`），33 + 23 条 `third_party`（`codex_ai_supplemental_criteria`）；挑战组分别 44、4、2 条。不得将其整体称为人工真值。输入不含边界字段，无法复算边界矩阵或覆盖率；输入为暂定版本，复算结论绑定上述哈希，后续输入变动必须重算。数值复算不构成质量门禁验收或正式执行授权。

对照主评分暂定输出 `.catalystkb/lp04/v3_1_score_provisional.json`：两组矩阵、主要指标分子分母及 Wilson 区间一致（浮点末位差异）。主入口的独立成员账绑定尚待完成，本次对照不验证该入口的绑定或交付完整性。

## 2026-12-11 正式脱敏输入复算

独立使用 `.venv/Scripts/python.exe` 和 Python 标准库逐行计数，不调用评分器。封存回执 SHA-256 `b74cefcb5a4a7c9f930f2bf172b1528a94a2dd6d3284b58e22c6524b7f10cb75`；成员、参考、预测字节哈希分别为 `6ebf829db72f20c85648b063fd3e2b664b9a1ff3f4e043ad977ae883be745d4c`、`3c0562a7d360bb15f9480173f1d5664d597d7f47e269c558188e6aadb238f76d`、`c122642476999e9edc6519880b0ab953db0d6277f0b99bdee45899fea5425468`，与回执一致。三文件各 450 个不重复 ID，ID、组别和版本指纹逐项一致。评分结果哈希 `af54671f4a22a2efe39c88725419d072911bf7d0ff2d01be57463e826c76ef42`。

正式两组 3×4 矩阵逐格与上方暂定复算及正式输出一致；两个主指标的分母、Wilson 区间和门槛结论同上。概率组召回门槛未达，精确率门槛达标；联合数值门槛未达。挑战组仅描述。

逐标签逐格独立计算并对照正式结果，16 类边界两组矩阵和覆盖数均一致。概率组覆盖数依次为 co_coproduction 30、co_pathway 21、target_rwgs 5、low_selectivity 4、theory 54、staged 25、mixed_feed 40、multi_system 49、copper_role 5、nonthermal 24、cu_promoter 5、non_copper 20、other_reaction 81、abstract_missing 0、registry_pending 0、review 25；挑战组依次为 8、3、0、2、8、4、11、5、0、1、0、3、11、0、0、5。各边界误排与误纳分母须分别达 10 才能报告相应比率，不能因总覆盖达 10 而推定两者均充足。

边界来源记录文件实算哈希 `876058a6b8a6d0fa66d8196164861b6ac0876250c99c33f5821d39bd08cf9aad`，与回执一致；450 个唯一 ID 均有证据记录、标签与参考文件一致，其中 registered 282、explicit_none 168。证据条目包含来源、回件文件名、哈希及行号；本次未读取原始回件或托管 DOI 映射，不能据此确认原回件内容或来源映射真实性。Correction: UTF-8 decoding of all 489 study_part strings finds zero U+FFFD characters; the file also contains zero EF BF BD byte sequences. The earlier observation was a terminal display artifact and is withdrawn. First ID 00367aa26d4f98f4f7dcd82ac8c21bf6 has code points U+9187 U+6EB6 U+5242 U+4F53 U+7CFB. 数值复算不构成正式验收。
