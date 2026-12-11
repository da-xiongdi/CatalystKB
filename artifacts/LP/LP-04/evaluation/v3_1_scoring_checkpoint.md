# LP-04 V3.1 评分执行检查点（未完成）

2026-12-10 本地离线核验：执行指令所列 6 个输入 SHA-256 均一致；`verify` 和 `replay --batch all` 完成 45 批、450 版本，逐批运行 ID 和数据库指纹与封存证据一致；450 合并参考及 388 最终复筛的 `--verify` 均通过。450 个盲 ID、版本指纹、DOI 和分组逐条对齐，34 条变更原标签一致；概率组参考相关 297、不相关 103，挑战组相关 34、不相关 16。使用来源仍为 388 条既有复筛及 62 条补评，不将其改称人工真值。

私有检查点 `.catalystkb/lp04/v3_1_prepare_provisional.py` 和 `v3_1_scoring_input_provisional.json`（SHA-256 `296ae1343263351e5dd9fb1ea03dc8f724072a5ce1eaf469a310f0668d0e8a25`）。解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。运行 `uv run --offline --locked --no-sync python .catalystkb/lp04/v3_1_prepare_provisional.py`；另运行执行指令中的 verify、全批 replay 和两个参考验证命令。新增真实预测、项目 API 和 LP-05 调用均为 0。

独立暂定复算见 [独立复算](v3_1_scoring_independent_review.md)。概率组召回 283/297，双侧 95% Wilson 下限 92.2442%，低于 95%；可判精确率 283/299，下限 91.4853%，高于 90%。这些仅是暂定输入的计算，不是质量门禁验收。

未完成：从各选用封存回件绑定并汇总边界标签；建立以独立成员账及评分输入文件实际哈希绑定的正式适配入口；合成正确绑定和错绑拒绝测试；完整分组及边界报告、最终独立复算和验收台账。私有 `v3_1_score_provisional.py` 用自身行作成员账，不符合正式绑定要求，仅作暂算，禁止作为最终评分证据。LP-04 和质量门禁未验收，LP-05 仍须独立授权。
