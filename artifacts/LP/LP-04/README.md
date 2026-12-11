# LP-04 独立筛选评价

截至 2026-12-09，原冻结池的 450 条 V2 预测和 V3.0 首批 10 条均已重放。V3.0 扩跑暂停，V3.1 原首批 10 条已完成遮盲复跑、只读重放和独立复核。已有 450 条合并标签可作参考复核底稿，正式参考封存与质量验收待完成。 [任务台账](../../../docs/tasks.yaml) · [V3.1 首批复跑](evaluation/v3_1_prediction_probability_001.md) · [参考准备](evaluation/v3_prediction_preparation.md#v3-参考准备)

## 当前评价

| 要查什么 | 文档 |
| --- | --- |
| 冻结样本、盲评来源、回件校验与辅助基准 | [三维评价记录](evaluation/three_dimension_quality_evaluation.md) |
| 450 条预测的配置、分组处置、用量与重放 | [全池预测报告](evaluation/three_dimension_prediction_full_450.md) |
| 补充判据版 V3 的下一轮预测准备 | [V3 筛选协议](../../../docs/literature_screening_protocol_v3.md) · [配置、批次和验证](evaluation/v3_prediction_preparation.md) |
| D1 整改后的 V3.1 | [修订筛选协议](../../../docs/literature_screening_protocol_v3_1.md) · [重新冻结与复验](evaluation/v3_same_pool_execution.md#v31-d1-整改与重新冻结) |
| 三维科学判据及评价流程 | [冻结 V2 筛选协议](../../../docs/literature_screening_protocol_v2.md) · [变更与评价计划](../../../docs/plans/LP_screening_v2_change_plan.md) |
| 获批的指标、分母、门槛和置信区间 | [盲评与评分协议](protocol/blind_evaluation_protocol.md#指标与获准判法) |
| A/B 一致条目的补充判据复筛 | [第三方补充判据](protocol/third_party_supplemental_rules.md) · [首次复筛对照](evaluation/three_dimension_quality_evaluation.md#ab-一致条目复筛结果对照) · [追加排除判据及结果](evaluation/three_dimension_quality_evaluation.md#ab-一致条目追加排除判据复筛) |

## 冻结文件

三维执行器按原路径加载 [引文复核配置 1.2](three_dimension_evidence_review_configuration.json)、[实际预测 Prompt](three_dimension_evidence_review_prompt.txt) 和 [位置提示配置 1.1](three_dimension_location_review_configuration.json)。[离线整改配置 1.0](three_dimension_offline_configuration.json) 保留用于版本追溯。四维重放使用原路径的 [抽样预登记](sampling_preregistration.md) 和 [评阅填写说明](reviewer_instructions.md)。

## 历史证据

- **四维评价。** [准备、回件和模型盲裁记录](archive/four_dimension/quality_evaluation.md) · [托管与回收命令](archive/four_dimension/blind_return_instructions.md) · [抽样独立审核](archive/four_dimension/independent_review.md) · [人工回收审核](archive/four_dimension/blind_custody_independent_review.md) · [模型封存审核](archive/four_dimension/model_custody_independent_review.md)
- **三维整改与试跑。** [早期失败对账](archive/three_dimension/three_dimension_prediction_failure_audit.md) · [离线整改审核](archive/three_dimension/three_dimension_offline_independent_review.md) · [十篇位置提示版试跑](archive/three_dimension/three_dimension_prediction_preview_10.md) · [五十篇引文复核版试跑](archive/three_dimension/three_dimension_prediction_preview_50.md)
