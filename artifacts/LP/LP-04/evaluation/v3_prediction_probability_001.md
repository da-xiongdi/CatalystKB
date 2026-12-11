# LP-04 V3 首批真实题录预测

2026-12-09 · `probability-001` 已完成。Codex CLI 按冻结配置显式请求 `gpt-6-luna` / `high`。每次独立会话的判读载荷为一条冻结题录和 V3 Prompt，回件由冻结 Schema 约束。逐条复验使用本批题名、摘要、回件和尝试事件。 [运行授权](../../../../docs/decision_log.md#lp-04-v3-首批真实预测授权) · [冻结配置](v3_prediction_preparation.md)

| 冻结题录 | 纳入 | 排除 | 待确认 | 技术失败 | 未处置 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 5 | 5 | 0 | 0 | 0 |

## 三步执行与版本绑定

```powershell
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 verify
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 run --batch probability-001
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3 replay --batch probability-001
```

三条命令均以退出码 0 结束。验证重建 45 批共 450 份准备版本，实际运行限首批 10 条。10 个输入指纹、DOI 和来源行身份均与冻结清单及回件相符。题录沿用 `lp-screening-2.0` 输入契约，判读、Prompt、响应 Schema 与批清单绑定 `lp-screening-3.0`。只读重放从原始回件和尝试事件重判，最终处置及用量复算一致，库指纹在重放前后相同。

| 证据 | 标识 |
| --- | --- |
| 运行 ID | `2ad79eb04f7084e14a83488da171030076fa0a240582314f739fdc77d5dc6878` |
| 运行库 SHA-256 | `109ad2be7f184a562973013a2866a2b8f7d99718caf6b6c97ca5bbbfc0ef39a8` |
| 批清单 SHA-256 | `e22c38432cbacc5c89ef327793ca353e9952b20b3ca50f341a8e40ecb07a5361` |
| 批输入指纹 | `9fdfee590477e8b6c1bbfc9e6081b7db30c4cc87e79fb0722ddcbd36ac4b370e` |
| 执行计划 SHA-256 | `85f8f79ee29b8f0f901a4df857bf2c31913c7180e108163c1127266a674c5d8c` |

私有原始证据 `.catalystkb/lp04/round-3d-supplemental-v3-r2/probability-001/predictions.sqlite3` 保存冻结快照、原始回件、逐次回执和最终事件。同目录的 `manifest.json` 保存批次绑定。

## 逐条题录复验

下表按清单顺序列出输入版本指纹前 12 位、来源行和封存的 V3 预测。完整指纹和引文位置可在原始证据中回查。

| 序号 | 输入版本前缀 / 来源行 | 处置 | 冻结题名与摘要依据 |
| ---: | --- | --- | --- |
| 1 | `55cb62ed532b` / 1929 | 纳入 | 摘要明确 “tested for CO2 hydrogenation into methanol”，催化剂含 30 wt% Cu，同一摘要报告甲醇选择性及反应温度、压力和 GHSV。溶胶凝胶与共沉淀属于制备。 |
| 2 | `5489db9a15f4` / 2090 | 排除 | “The CO/H2 reaction over ZnAl2O4 (support) and Cu-ZnAl2O4 (catalyst)” 标明两部分进料。CO₂ 是载体上的初始主要产物。 |
| 3 | `b89a8f1fa29d` / 2303 | 排除 | “methanol synthesis from CO2 and H2 on a Mo6S8 cluster” 是 DFT 研究范围，Cu 纳米粒用于比较能垒。含铜排除理由可定位，部分 D1 和 K3 引文有字面差异。 |
| 4 | `7602741398bd` / 2107 | 排除 | “partial oxidation of methane into methanol using dielectric barrier discharge (DBD)” 明确为甲烷部分氧化和等离子体驱动。Cu-Zn-Al 用于该反应。 |
| 5 | `88e45dde4733` / 1957 | 排除 | “the hydrogenation of diethyl carbonate (DEC) as a probe reaction system” 是实测反应。CO₂ 出现在碳酸酯间接利用背景。摘要报告 LHSV，反应介质相态未明确。 |
| 6 | `fa15399cf8af` / 900 | 排除 | “electrochemical carbon dioxide reduction reaction (CO2RR)” 采用 Au 单原子体系进行 DFT 比较，Cu 电极用于比较。甲醇属于计算讨论的候选产物，D1 的 `relevant` 缺少明确生成依据，D2 与 D3 支持排除。 |
| 7 | `7e4369f7658b` / 1756 | 纳入 | “CO2/H2 gas mixture at 1 Torr at various temperatures” 明确 CO₂ 进料和气相。题名指明 Cu 台阶位上 CO₂ 转为甲醇的机理，摘要报道表面中间体及机理推断，未明确报告实际获得甲醇。登记 D1 生成依据疑点。 |
| 8 | `5379c8b188b0` / 659 | 纳入 | CuMgAl-x 摘要明确 CO₂ 加氢制甲醇，报告 “methanol selectivity (94.5%)” 及温压。题录未列进料比例。 |
| 9 | `a4498a07daf0` / 373 | 纳入 | 逆向 Cu–ZnO–ZrO₂ 等催化体系研究 CO₂ 加氢制甲醇。摘要的 “using density functional theory calculations” 限定证据性质，产率表述来自计算讨论。登记 D1 生成依据疑点，K2 为 `no_apparent_value`。 |
| 10 | `3c05ebd7934c` / 538 | 纳入 | 题名明确 CO₂ 加氢，摘要把 H₂/CO₂ 活化及甲醇合成联系到同一含 Cu 钙钛矿体系，并以 “a moderate ratio is suitable for methanol synthesis” 概括性能测试。摘要未给出测试的进料配方或甲醇量。 |

## 边界覆盖与引文

- **D1 原料及产物。** 第 1 和 8 条明确以 CO₂ 加氢并报告甲醇形成，两条均未列进料比例。第 2 条覆盖 CO/H₂ 进料同时生成 CO₂，第 5 条覆盖碳酸酯制甲醇与 CO₂ 间接利用背景。第 6、7、9 条的甲醇生成依据疑点随原预测登记。
- **D2 反应相态。** 第 7 条明确为气相，第 1 条将湿法制备和反应测试分别描述。第 5 条的 LHSV 单独不足以判定液相。5 个纳入均标为 `assumed_thermal`，其中第 1、7、8 条摘要载有温度或变温工况。未覆盖明确的液相制甲醇，包括固体催化剂参与的液相反应。
- **D3 综述 Cu 覆盖。** 10 条均登记为 Article，题名和摘要未见综述自述。相关综述覆盖 Cu 基、以及 Cu 基与其他体系并列的边界均未覆盖。第 3、6 条的含 Cu 体系用于比较。
- **引文。** 3 条题录共 6 项 `source_text_unmatched`，分别是第 1 条的实测和 K2、第 3 条的 D1 和 K3、第 7 条的 K3。原文可查到相关段落，字面差异包括连写、断空格、重音和词形。另有 6 项分段匹配、5 项空白规范化匹配和 61 项位置提示记录。缺摘要边界未覆盖。

## 第 6、7、9 条用户确认

2026-12-09 · 用户确认第 6 条排除、第 7 和第 9 条纳入。此前复核将 D1 的目标反应证据与实测产物证据混在一起。这里的同一研究部分要求 CO₂ 原料与甲醇目标产物对应到同一项被研究的转化，题名或摘要明确研究该转化的机理或反应路径即可作为 D1 依据。实测证据和 K2 数据价值另按原文记录。

- 第 6 条研究 Au 单原子体系的电催化 CO₂ 还原，维持排除。
- 第 7 条研究 Cu(111) 台阶位上 CO₂ 转化为甲醇的表面机理，维持纳入。
- 第 9 条研究含 Cu 逆向催化剂上 CO₂ 加氢制甲醇的反应路径，维持纳入。DFT 结果仍按计算证据登记。

这三条的首批处置已确认。冻存预测和统计按原批次回放。 [决策记录](../../../../docs/decision_log.md#lp-04-v3-首批三条处置确认)

## 用量、失败和执行环境

10 次启动、10 次完成、10 次通过响应校验、10 份用量回执。失败、重试、未完成、额度暂停均为 0。北京时首个启动至末个回执为 20:31:12–20:42:51，约 11 分 39 秒，尝试耗时累计 697.42 秒。

| 输入 Token | 其中缓存命中 | 缓存写入 | 输出 Token | 其中推理输出 |
| ---: | ---: | ---: | ---: | ---: |
| 179,124 | 14,336 | 0 | 16,028 | 6,267 |

CLI `0.174.0-alpha.17`。回执给出用量，模型及档位按 CLI 请求记录。项目运行端 API 调用 0。主 Agent 依项目配置为 Sol High，负责运行与只读复验。子 Agent 调用 0，主 Agent Token 和缓存遥测未提供。解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，uv 0.10.12，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。Git 基线 `01e888c`，开始时已有未提交改动。

首批开发复验已交付，LP-04 为 `doing`，质量门禁为 `pending`。余下批次待执行授权，V3 正式评分待同口径独立参考。 [任务台账](../../../../docs/tasks.yaml)
