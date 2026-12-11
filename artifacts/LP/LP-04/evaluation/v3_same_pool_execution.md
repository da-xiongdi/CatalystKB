# LP-04 V3 同池预测扩跑复验

2026-12-09 · `probability-001` 的计划校验、版本绑定和只读重放通过。首批科学口径审核发现，冻结 V3 对甲醇生成的要求与用户对第 7、9 条确认的判据冲突。按本轮条件授权暂停扩跑。V3 共 10 条有最终处置，另 440 条未启动。 [授权与门禁](../../../../docs/decision_log.md#lp-04-v3-同池扩跑授权与暂停) · [独立审核](v3_same_pool_independent_review.md) · [资源汇总](v3_same_pool_resources.md)

## 重放和配对检查

```powershell
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 verify
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 replay --batch probability-001
uv run --offline --locked --no-sync pytest -q tests/LP/test_lp04_screening_v3.py
uv run --offline --locked --no-sync pytest -q
uv run --offline --locked --no-sync python .catalystkb/lp04/round-3d-evidence-full-450/report_full.py
```

两条 V3 CLI 命令退出码均为 0。`verify` 重建 45 批、450 个冻结 DOI 版本。`replay` 复算首批纳入 5、排除 5、待确认 0、失败 0，10 次尝试均通过校验并有用量回执。V3 定向测试 15 项通过，全量离线测试 227 项通过（39.59 秒）。现有合成用例覆盖固体催化剂的液相反应及 Cu 基和非 Cu 体系并列的综述，首批真实题录未覆盖这两个边界。 [首批历史报告](v3_prediction_probability_001.md)

V2 原池只读复算 450 条，纳入 176、排除 90、待确认 183、失败 1。另用 SQLite 只读核对 V2 `round-3d-evidence-preview-50/group-1/predictions.sqlite3` 与 V3 首批的最终事件，10 个输入版本指纹一一对应。V2 排除→V3 排除 5，纳入→纳入 2，待确认→纳入 3。全池 V2→V3 流向待 V3 其余 440 条完成后计算。 [V2 全池执行证据](three_dimension_prediction_full_450.md)

| 冻结证据 | SHA-256 或运行 ID |
| --- | --- |
| 原 450 条题录清单 | `66c987867f2b5f00a588d8bdbd477b98ead423bd279394a024b9e3649837b897` |
| r2 执行计划 | `85f8f79ee29b8f0f901a4df857bf2c31913c7180e108163c1127266a674c5d8c` |
| r2 运行配置 | `d4adf5c46268b1fa5a2591fb22249bdaa0d38f6c0e86935423745103da913aea` |
| V3 科学协议 | `2c4067c93ce6e110a63ec9530f97cd3998d36422c9ff086ab6a2ff663aebd6cb` |
| V3 Prompt | `0baa5da5a2dfbc456362908e8a35ea431065161c9c20cab0724756a3e6032963` |
| V3 规范化响应 Schema | `1d285fcca32682fd12d979c384b1d8c87fb36917a40e9a76ef2d24a6836808f2` |
| `probability-001` 批清单 | `e22c38432cbacc5c89ef327793ca353e9952b20b3ca50f341a8e40ecb07a5361` |
| `probability-001` 批输入 | `9fdfee590477e8b6c1bbfc9e6081b7db30c4cc87e79fb0722ddcbd36ac4b370e` |
| `probability-001` 运行 ID | `2ad79eb04f7084e14a83488da171030076fa0a240582314f739fdc77d5dc6878` |
| `probability-001` 数据库 | `109ad2be7f184a562973013a2866a2b8f7d99718caf6b6c97ca5bbbfc0ef39a8` |
| V2 配对首批数据库 | `0d41b359487602322ba825c3cade917e3c3e0f981c22051489372df4d588663b` |

私有 V3 证据位于 `.catalystkb/lp04/round-3d-supplemental-v3-r2/`。重放前后 V3 首批库指纹一致。解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，uv 0.10.12，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。Git 基线 `01e888c978e5d106008aca1069556bc001aea5f3`，启动前工作树已有未提交改动。

## 影响和最小整改方案

冻结 Prompt 一方面允许明确描述所研究转化的题名提供证据，另一方面要求报告甲醇生成，并明确要求对只研究机理或中间体且没有明确生成证据的研究部分返回 `methanol_not_reported`。冻结协议也要求报告生成甲醇。用户确认明确研究同一 CO₂→甲醇转化的机理或路径可支持 D1，产物实测和 K2 按证据另判。首批第 7、9 条的模型回件采用了用户确认的口径，后续预测可能依照冻结 Prompt 的排除条款处理同类题录。 [冻结 Prompt](../protocol/screening_v3_prompt.txt) · [冻结协议](../../../../docs/literature_screening_protocol_v3.md#按同一研究部分判断) · [用户确认](v3_prediction_probability_001.md#第-679-条用户确认)

主 Agent 在内存中复制三条封存原始回件，仅替换对应研究部分的 `reaction.value` 为 `methanol_not_reported`，并以原版本输入调用 `lp04_screening_v3.judge`。第 7、9 条都由 `include` 变为 `exclude`，原因为 `METHANOL_GENERATION_NOT_REPORTED`。第 6 条仍因 `NON_THERMAL`、`NON_COPPER` 排除。此反例验证判定对取值的依赖，封存回件和原处置均保留。

1. 对齐 D1 协议表、重复说明及实际 Prompt。明确同一项研究以 CO₂ 为反应原料并以甲醇为所研究转化的目标时，报告生成甲醇及明确研究该转化的机理或路径均可支持 D1。仅提用途、未关联目标转化的中间体或产物可能性仍需依现有规则判定。计算、实测表征、实测生成及 K2 分别依据原文。
2. 保留当前 r2 协议、回件及重放证据，用独立修订标识重新绑定协议、Prompt、配置、计划及批清单。现有响应字段可表达这些结果。增加机理实验、DFT 目标路径、仅用途、仅中间体、Au 电催化对照的合成回归，复验液相和混合催化体系综述，并由原独立审核席再次检查实际 Prompt 和正常入口。
3. 如需交付统一修订配置下完整的 450 条预测，首批 10 条也须在修订配置下重新试跑。首批重跑和修订配置的真实执行按新指纹明确授权，原 r2 首批作为历史证据保留。当前 880 次新增启动上限对应冻结 r2 的余下 440 条。

按 r2 执行计划顺序核对了后续分组。A 为 `challenge-001` 至 `challenge-041` 加 `probability-011` 至 `probability-171`，B 为 `probability-181` 至 `probability-391`，各序列按计划以 10 为步长。两组各 22 批、220 条，批名互斥，合计覆盖全体剩余记录。两名调度席待门禁通过后创建。全部完成后须逐批只读重放、复算完整转移及独立审核。正式评分仍待同口径、具备资格的独立参考封存。 [任务台账](../../../../docs/tasks.yaml)

## V3.1 D1 整改与重新冻结

2026-12-09 · 协议和实际 Prompt 改为同一研究部分明确研究 CO₂→甲醇的机理或路径即可支持 D1，实验表征和 DFT 按各自来源登记。仅述用途、未建立目标关联的中间体或一般 CO₂ 还原的候选产物仍不支持 D1。D2 起的 Prompt 字节、响应 Schema 和判定实现均复用 V3.0。 [V3.1 判据](../../../../docs/literature_screening_protocol_v3_1.md) · [V3.1 实际 Prompt](../protocol/screening_v3_1_prompt.txt)

`lp-screening-3.1` 在私有 `.catalystkb/lp04/round-3d-supplemental-v3-1/` 按 V3.0 的原组别和批次绑定 45 批、450 个冻结题录版本。V3.1 新库为 0。以下摘要均为 SHA-256。

| 冻结对象 | 指纹 |
| --- | --- |
| 科研协议 | `d7ed2041265fb21a1f5be7b314c902f67c5f761286b2b9a14b0949e1614fee93` |
| 实际 Prompt | `090006ac4c4d1a8adb2c1a816fb5b20fc2b58a02f31f99a8876ec408cd4c999a` |
| 规范化响应 Schema | `1d285fcca32682fd12d979c384b1d8c87fb36917a40e9a76ef2d24a6836808f2` |
| 新运行配置 | `9dc919f70aa4addec92371f235122ab753e575e36b877e6e6866da8f8f50ab62` |
| 新执行计划 | `0d33b89c7b2764dbfece55b3bbc0fe4b6f011288ca94556f196e9e0b97d9a6c2` |
| 新首批清单 | `cf813bbb67c23df9631635a073bec2108548be6e08f9bd171b96ffe593032336` |

```powershell
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 prepare
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 verify
uv run --offline --locked --no-sync pytest -q tests/LP/test_lp04_screening_v3.py tests/LP/test_lp04_screening_v3_1.py
uv run --offline --locked --no-sync pytest -q
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 replay --batch probability-001
```

准备与只读重建得到同一计划指纹。定向 **22 项通过**，含机理表征、DFT 路径、仅用途、未关联中间体、电催化及实际入口的合成回件。全量 **234 项通过**（38.61 秒）。uv 锁和环境检查通过，使用本阶段原解释器和依赖锁。V3.0 r2 首批的数据库指纹与处置复算一致，仍为纳入 5、排除 5、失败 0。独立审核完成。模型对科学原文的实际识别待真实复跑验证。本轮新增模型预测和项目 API 均为 0。 [整改复核](v3_same_pool_independent_review.md#v31-d1-整改复核)

V3.1 实际运行按新配置授权。先复跑 `probability-001`，核对第 6、7、9 条及用量，然后按已验证的配置推进剩余批次。运行入口为 `uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 run --batch probability-001`。后续用对应 `replay` 命令只读复算。正式评分仍待同一口径的独立参考封存。
