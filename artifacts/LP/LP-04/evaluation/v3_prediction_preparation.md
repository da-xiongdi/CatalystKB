# LP-04 V3 预测准备

2026-12-09 · 用户要求按补充判据修改筛选协议并准备重跑。`lp-screening-3.0` 已完成本地准备与独立审核，可供安排单独的实际预测。 [V3 筛选协议](../../../../docs/literature_screening_protocol_v3.md) · [实际 Prompt](../protocol/screening_v3_prompt.txt) · [只读审核](../archive/three_dimension/v3_prediction_preparation_review.md)

启动前按用户澄清更新准备配置。D1 以 CO₂ 在同一制甲醇反应中明确作为原料为准，进料比例可缺省。D2 增加 `liquid_phase` 排除固体催化剂的液相反应，湿法制备及液相表征依实际反应方式判读。D3 允许综述在相关范围内同时覆盖 Cu 基及其他催化剂。修订前的执行计划 SHA-256 为 `89b1f091b44cb02338c40a6ea6a374b98ab4ea6b72b83e672e90bbe5723a9903`，原目录保留准备清单，预测 SQLite 为 0。

## 输入和配置

- 复用原冻结概率组 400 条、挑战组 50 条，按原分组和顺序分成 45 批，每批 10 条。逐条核对原题录版本及身份。45 批全部准备新预测；计划读取冻结输入快照的原题录列，模型载荷以题名、摘要和冻结题录元数据为限。
- 同池运行用途为 V2/V3 配对开发诊断。比较纳入、排除、待确认、失败和边界流向，并保留按各自口径生成的辅助判读。正式评价需单独冻结一致的 V3 参考、范围、评分版本和独立审核材料。
- 实际运行预置 `gpt-6-luna` / `high`。本地计划每版本最多两次尝试，450 条最多 900 次启动，作为技术上限供审批。采用与 V2 相同的 Codex CLI 传输、尝试日志、服务额度暂停和续跑机制。计划按批执行，可先启动单批。项目运行端 API 独立管理。
- V3 使用原版本题录的输入身份格式，科学协议、响应枚举、批清单和输出库均独立绑定。V3 批清单要求 V3 协议及其哈希，V2 正式评分要求原 V2 轮次清单和同哈希的人工参考。V3 的临时策略注册仅覆盖运行或只读重放，默认入口继续使用已验收 V2。

| 冻结项 | SHA-256 |
| --- | --- |
| 原 450 条题录清单 | `66c987867f2b5f00a588d8bdbd477b98ead423bd279394a024b9e3649837b897` |
| V3 科学协议 | `2c4067c93ce6e110a63ec9530f97cd3998d36422c9ff086ab6a2ff663aebd6cb` |
| V3 Prompt | `0baa5da5a2dfbc456362908e8a35ea431065161c9c20cab0724756a3e6032963` |
| V3 规范化响应 Schema | `1d285fcca32682fd12d979c384b1d8c87fb36917a40e9a76ef2d24a6836808f2` |
| V3 运行配置 | `d4adf5c46268b1fa5a2591fb22249bdaa0d38f6c0e86935423745103da913aea` |
| V3 执行计划 | `85f8f79ee29b8f0f901a4df857bf2c31913c7180e108163c1127266a674c5d8c` |

修订版清单与计划存于 `.catalystkb/lp04/round-3d-supplemental-v3-r2/`。工程复验时有 45 份批清单和一份执行计划，预测 SQLite 为 0。

## 命令与验证

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 prepare
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 verify
uv run --offline --locked --no-sync pytest -q
uv run --offline --locked --no-sync python .catalystkb/lp04/round-3d-evidence-full-450/report_full.py
```

两项 uv 检查通过；`prepare` 和 `verify` 重建相同计划，验证 45 批和 450 个原题录版本。V3 定向合成测试 11 项通过，覆盖 D1 和 D3 的未报告排除、Cu 参比、均相、光照辅助和默认热催化、混合研究部分、缺摘要、版本隔离及实际入口的模拟执行、续跑和重放。全量离线 **223 项通过**（38.77 秒）。旧 V2 的 450 条原运行只读重放一致，纳入 176、排除 90、待确认 183、技术失败 1。

三项澄清后，按同一 `prepare`、`verify` 入口完成修订计划的准备与重建。新增无进料配比但明确 CO₂ 原料、固体 Cu 催化剂在液相反应、湿法制备或液相表征后的气相反应，以及 Cu 基和其他体系并列综述的合成回件。定向 **15 项通过**，全量离线 **227 项通过**（38.64 秒）。原独立审核席复核一次。修订阶段真实题录预测和项目 API 调用均为 0。

项目解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13，uv 0.10.12，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`，Git 基线 `01e888c`。主 Agent 按项目配置为 Sol High，只读审核 `gpt-6.1-terra` / `high` 启动一次、同席复验一次。本轮 Agent Token、缓存命中及完整执行时间未提供，真实题录预测和项目 API 调用均为 0。

实际启动范围、可用额度及执行批准登记后，首批可用 `uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 run --batch probability-001`。经批准启动全轮可传 `--batch all`。`replay --batch <批次>` 只读核对已完成批次的预测与回执。

## 首批真实预测进度

2026-12-09 · 按用户授权执行 `probability-001` 的 10 条冻结题录，Codex 预置 `gpt-6-luna` / `high`。运行于北京时间 20:31:12 启动。通过 SQLite `mode=ro` 核对运行快照摘要、批次清单和尝试身份。截至北京时间 20:42:28，10 次启动、9 次完成，9 条响应通过结构和身份校验，暂无已完成失败。已回执输入 161,085、缓存命中 14,336、输出 14,281 Token。首批尚无完成事件，等待封存后只读重放及引文、科学边界核查。 [启动授权](../../../../docs/decision_log.md#lp-04-v3-首批真实预测授权)

私有事件库 `.catalystkb/lp04/round-3d-supplemental-v3-r2/probability-001/predictions.sqlite3`，运行 ID `2ad79eb04f7084e14a83488da171030076fa0a240582314f739fdc77d5dc6878`，批清单 SHA-256 `e22c38432cbacc5c89ef327793ca353e9952b20b3ca50f341a8e40ecb07a5361`。`uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 verify` 核对准备计划通过。

北京时间 20:42:51 收到最终回执，首批 10 条全部完成。只读重放一致，纳入 5、排除 5、待确认 0、技术失败 0。余下 440 条待执行授权。 [首批逐条原文、边界与用量复验](v3_prediction_probability_001.md)

## V3 参考准备

沿用已生成并重放的 450 条合并标签，私有底稿 `.catalystkb/lp04/lp04-3d-auxiliary-reference-450-v1.csv`，SHA-256 `f9cd351fb2675f7ca3fb0bd3a2bbbca04caf2800a30b35bc12037a9ea150222f`。该版由 388 条原 A/B 一致和两批共 62 条第三方补评组成，相关 345、不相关 98、不可判 7。`uv run --offline --locked --no-sync python .catalystkb/lp04/build_auxiliary_reference_450.py --verify` 复算通过。 [合并证据](three_dimension_quality_evaluation.md#25-条回件校验与辅助基准合并)

以该版为底稿，对齐后来复筛的 388 条和其余 62 条补评，按最终 V3 复核受影响的判断，重点核对 CO₂ 原料、液相反应和综述的 Cu 覆盖。复核时保持预测遮盲，逐条保留原标签、改判依据和实际评阅来源。正式评分待完成同口径参考复核、独立来源资格确认和版本封存。 [最新 388 条复筛](three_dimension_quality_evaluation.md#ab-一致条目追加排除判据复筛) · [最终 V3 判据](../../../../docs/literature_screening_protocol_v3.md#按同一研究部分判断)
