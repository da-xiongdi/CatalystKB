# LP-04 V3.1 首批独立只读审核

2026-12-09 · 审核席 `gpt-6.1-terra` / `high`，任务 `/root/lp04_v31_review`，本机线程 `01a25b1c-04b1-7d92-98a8-1da157e535f0`。范围为已封存的 `probability-001` 第 6、7、9 条。审核席先依据冻结题录、V3.1 协议和真实回件形成判断，再对照首批确认。结论为第 6 条排除、第 7 和第 9 条纳入，三条均与首批确认一致。 [首批用户确认](v3_prediction_probability_001.md#第-679-条用户确认) · [V3.1 复跑](v3_1_prediction_probability_001.md)

## 审核回件

- **第 6 条 `10.3390/chemistry5020095`**，冻结源第 900 行，`events.seq=18`。摘要研究 Au 单原子体系电催化 CO₂ 还原，Cu 电极仅作比较。甲烷是主要预测产物，甲醇作为较不利的候选产物被提及。V3.1 回件将甲醇目标转化未建立记为 `reaction=methanol_not_reported`，最终排除理由加入 `METHANOL_GENERATION_NOT_REPORTED`，并保留独立的 `NON_COPPER` 和 `NON_THERMAL`。计算证据在研究部分记为 `measured_data=absent`、K2 `no_apparent_value`。最终处置排除，批级 K2/K3 均为 `not_allowed`。
- **第 7 条 `10.1021/acscatal.5b02083`**，冻结源第 1756 行，`events.seq=12`。题名明确研究 Cu 台阶位 CO₂ 转化为甲醇的机理，摘要记录 CO₂/H₂ 气体、变温工况和 IRRAS 表征，并联系甲酸盐中间体与目标转化。回件的 `reaction=relevant`、`mode=thermal` 和 K2/K3 `potential` 有题录依据。K2 潜在依据是原始实验表征，题录未明确给出实测甲醇产量。V3.0 `assumed_thermal` 变为 V3.1 `thermal`，最终处置均为纳入。回件的引文位置提示保留。
- **第 9 条 `10.1021/acs.jpcc.6c01510`**，冻结源第 373 行，`events.seq=10`。题名和摘要明确研究含 Cu 逆向催化体系的 CO₂ 加氢制甲醇 DFT 路径。回件以 `reaction=relevant` 和 K3 `potential` 登记路径证据，另外以 `measured_data=absent` 和 K2 `no_apparent_value` 登记题录实测资格。`assumed_thermal` 是协议允许的推定，题录无实测温度依据。V3.1 对 D1 的目标路径规则支持纳入，实测资格与首批确认一致。

## 取证范围

审核席按 `manifest.json` 的 `allocation.sets.probability` 定序，读取同批库的 `run.snapshot.inputs[].versions[].fields`、`events.data.outcome.raw`、`events.data.outcome.result` 和最终处置。SQLite 以 `mode=ro&immutable=1` 打开。`Get-FileHash -Algorithm SHA256` 复核为 `8c96d856ab3e6ae1d03998f6a210814429ad6cab86cd2e98d37b38f823c6dba0`。主 Agent 用库里的数字序号补齐第 6 条回件定位。

审核依据限于冻结题名和摘要。全文是否另有实测仍需按后续准入流程核实。审核席仅进行本地只读检查，额外预测启动 0。线程与用量来自主 Agent 对当前回合本机遥测的补充取证。 [用量与耗时](v3_1_prediction_probability_001.md#用量与耗时)
