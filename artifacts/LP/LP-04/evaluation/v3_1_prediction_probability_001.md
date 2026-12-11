# LP-04 V3.1 首批真实复跑

2026-12-09 · `probability-001` 原 10 个题录版本以 `lp-screening-3.1` 遮盲复跑。完成后在原库只读重放，复算结果为纳入 5、排除 5、待确认 0、技术失败 0。10 次启动均为首次尝试并通过校验，失败、重试、未完成及服务额度暂停均为 0。 [本轮授权](../../../../docs/decision_log.md#lp-04-v31-首批真实复跑授权) · [V3.1 冻结计划](v3_same_pool_execution.md#v31-d1-整改与重新冻结)

## 最终处置

序号按冻结清单 `allocation.sets.probability`。V3.0 r2 和 V3.1 的样本指纹、十个 DOI 及次序一致。全部 10 条的最终标签和 K2、K3 候选标签一致。第 6 条增加一个批级排除理由，其余 9 条批级理由一致。

| 序号 | DOI | V3.0 | V3.1 | V3.1 K2 | V3.1 批级理由 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `10.1016/j.crci.2015.01.001` | 纳入 | 纳入 | `potential` | `SAME_PART_SUPPLEMENTAL_DIMENSIONS` |
| 2 | `10.1016/s1381-1169(97)00034-4` | 排除 | 排除 | `not_allowed` | `CO2_METHANOL_TEST_NOT_LINKED`、`NON_COPPER` |
| 3 | `10.1021/jp906780a` | 排除 | 排除 | `not_allowed` | `NON_COPPER` |
| 4 | `10.1016/j.cep.2006.12.015` | 排除 | 排除 | `not_allowed` | `NON_THERMAL`、`NOT_TARGET_REACTION` |
| 5 | `10.6023/a19010012` | 排除 | 排除 | `not_allowed` | `CO2_METHANOL_TEST_NOT_LINKED` |
| 6 | `10.3390/chemistry5020095` | 排除 | 排除 | `not_allowed` | `NON_COPPER`、`NON_THERMAL`，新增 `METHANOL_GENERATION_NOT_REPORTED` |
| 7 | `10.1021/acscatal.5b02083` | 纳入 | 纳入 | `potential` | `SAME_PART_SUPPLEMENTAL_DIMENSIONS` |
| 8 | `10.3389/fchem.2024.1361930` | 纳入 | 纳入 | `potential` | `SAME_PART_SUPPLEMENTAL_DIMENSIONS` |
| 9 | `10.1021/acs.jpcc.6c01510` | 纳入 | 纳入 | `no_apparent_value` | `SAME_PART_SUPPLEMENTAL_DIMENSIONS` |
| 10 | `10.1016/j.ijhydene.2024.05.101` | 纳入 | 纳入 | `potential` | `SAME_PART_SUPPLEMENTAL_DIMENSIONS` |

原回件研究部分标签还有以下变化，其余研究部分的六个维度取值一致。

| 序号 | V3.0 → V3.1 研究部分字段 |
| ---: | --- |
| 3 | `mode` 由 `uncertain` 变为 `assumed_thermal` |
| 4 | K2、K3 均由 `potential` 变为 `no_apparent_value` |
| 5 | `mode` 由 `thermal` 变为 `uncertain` |
| 6 | `reaction` 由 `relevant` 变为 `methanol_not_reported`，K3 由 `no_apparent_value` 变为 `potential`，最终排除使批级 K3 为 `not_allowed` |
| 7、8 | `mode` 由 `assumed_thermal` 变为 `thermal` |

## 独立审核

第 6、7、9 条的实际处置与用户原确认一致。第 6 条复跑按 Au 单原子电催化、非 Cu 及甲醇目标转化未建立排除。第 7 条题名和摘要支持 Cu 台阶位 CO₂ 制甲醇机理，变温工况支持 `thermal`，IRRAS 支持 K2 潜在实验表征。第 9 条的 DFT 路径支撑 D1 和 K3，回件以独立字段登记 `measured_data=absent`、K2 `no_apparent_value`。审核范围为冻结题名及摘要。 [Terra High 独立审核](v3_1_probability_001_independent_review.md)

## 运行与重放证据

```powershell
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 verify
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 run --batch probability-001
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 replay --batch probability-001
```

三条命令依次退出 0，实测耗时 0.543、687.256、0.554 秒。运行快照为 `codex_cli`，请求 `gpt-6-luna` / `high`，上限每条 2 次、全批 20 次。`verify` 校验 45 批、450 个版本，真实执行 `probability-001`。预测前只读冻结规则和配置，运行期间仅查询启动和完成事件计数，完成并重放后读取回件及历史对照。实际解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。

| 证据 | SHA-256 或运行 ID |
| --- | --- |
| V3.1 执行计划 | `0d33b89c7b2764dbfece55b3bbc0fe4b6f011288ca94556f196e9e0b97d9a6c2` |
| V3.1 配置 | `9dc919f70aa4addec92371f235122ab753e575e36b877e6e6866da8f8f50ab62` |
| V3.1 首批清单 | `cf813bbb67c23df9631635a073bec2108548be6e08f9bd171b96ffe593032336` |
| 两版首批样本 | `9fdfee590477e8b6c1bbfc9e6081b7db30c4cc87e79fb0722ddcbd36ac4b370e` |
| V3.1 运行 ID | `623f0ca7c9fe1e8c37787352b144ecf44b45518c538878873d64c47dcf729a3e` |
| V3.1 封存库 | `8c96d856ab3e6ae1d03998f6a210814429ad6cab86cd2e98d37b38f823c6dba0` |
| V3.0 r2 运行 ID | `2ad79eb04f7084e14a83488da171030076fa0a240582314f739fdc77d5dc6878` |
| V3.0 r2 封存库 | `109ad2be7f184a562973013a2866a2b8f7d99718caf6b6c97ca5bbbfc0ef39a8` |
| 逐次回执与配对证据 `prediction-run-evidence.json` | `c6393d263ae83d89b229ac939518d0fc8a504355fa6c063f2117a8acbce6e985` |

V3.1 私有库和逐次回执位于 `.catalystkb/lp04/round-3d-supplemental-v3-1/probability-001/`。预测首次启动至末次回执为北京时间 21:49:26.089 至 22:00:51.971，跨度 685.882 秒，十次尝试累计 683.868 秒。 [V3.0 首批报告](v3_prediction_probability_001.md)

## 用量与耗时

缓存命中含在输入内，推理 Token 含在输出内。各席按其自身回执汇总，时间口径见表。费用无可核对账单。

| 执行席 | 模型 / 推理档位 | 输入 | 输出 | 缓存命中 | 缓存写入 | 推理 Token | 回执覆盖 | 耗时 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 主 Agent | `gpt-6.2-sol` / `high` | 2,787,633 | 16,594 | 2,720,128 | 0 | 1,626 | 48/48 个已登记响应五字段齐全 | 1,219.922 秒，任务开始至采集末份回执 |
| 审核子 Agent | `gpt-6.1-terra` / `high` | 416,432 | 2,701 | 364,672 | 0 | 126 | 9/9 个已登记响应五字段齐全，1 次新启、0 次续派 | 164.252 秒，任务起止 |
| 预测 CLI | `gpt-6-luna` / `high`，冻结请求 | 179,418 | 14,563 | 0 | 0 | 5,669 | 10/10 次启动五字段齐全 | `run` 687.256 秒，尝试累计 683.868 秒 |

主席窗口从北京时间 21:46:03.352 开始，回执统计截至 22:06:23.274，随后落盘与最终交付的响应用量未计入。审核席起止为 22:01:32.799 至 22:04:17.051。Agent 用量按本机 `response_id` 去重，模型来自响应回执，推理档位来自会话设置。预测 CLI 完成事件提供用量，模型及推理档位来自冻结运行快照，后端完成事件未回显这两个字段。原始回件保留于封存库，Agent 逐响应计数与任务起止记录于同批私有目录 `agent-usage.json`，SHA-256 `04abee1325d855abb455ef4e9c5d3fe45d8fd324aadeecf4246a5fdc60f18ee1`。
