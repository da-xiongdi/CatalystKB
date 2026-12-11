# LP-04 原冻结全池独立预测

2026-12-08 · 以 `lp04-3d-offline-remediation-1.2` 处理原冻结 450 个题录版本。概率组 400 篇、挑战组 50 篇，包含早期预测触达的 11 篇。复用同版概率组前 50 篇，按原顺序把剩余概率组 350 篇、挑战组 50 篇分为 40 个互斥批次，每批 10 篇，调度上限 10 批并发。预测输入经冻结入口逐篇绑定。A/B/C 盲评回件、托管映射及参考结论留在人工评价侧。 [授权记录](../../../../docs/decision_log.md#lp-04-原冻结全池独立预测授权)

| 冻结对象 | SHA-256 |
|---|---|
| 原 450 篇清单 | `66c987867f2b5f00a588d8bdbd477b98ead423bd279394a024b9e3649837b897` |
| 引文复核版配置 | `4fe229a070eb8b324c548bcfc09642df9bbd1e0b0cbb8aa6d0220547bb00fed6` |
| 实际模型 Prompt | `33a36b0dccf5fa1ea4226f7ffcb0bc8a9af663a5475c5e548fd566efdbb4f898` |
| 响应 Schema（规范 JSON） | `bb13fbc3f2714ff65695943b8ca9d86cf2b8ba35a930b93c326c9f64900456d9` |
| 新批次执行清单 | `19f8e9183f007a4e5597ce7888d5d255285c83f0a27435151dd5c09a7d0eef28` |
| 原同版 50 篇清单 | `28333b16dafb140e0601a2efd9b3cdec5ddd20a0befbadf084c8adee55ed2e42` |
| 早期暂停库 | `cae24bb6aaadea72cc32701694090eae4f8f590766f9d7c6e5174c8d3e720cd0` |
| 旧十篇位置提示版运行库 | `14fd4066cd3a1acb050eff3fad5abbc7776c30d334bda5f36c2432a177ddae5c` |

同版五份试跑库按原指纹只读重放。每个版本的原题录快照、分组、响应重放及 53 次尝试均对齐。50 篇分别为纳入 18、排除 10、待确认 22。旧试跑 52 次有用量回执，1 次用量未知。早期暂停库与旧十篇库各自保留为历史版本。 [五十篇逐库证据](../archive/three_dimension/three_dimension_prediction_preview_50.md) · [实际 Prompt](../three_dimension_evidence_review_prompt.txt)

## 运行和复验命令

从 `D:\work\CatalystKB` 执行。Git 基线 `01e888c978e5d106008aca1069556bc001aea5f3`，基线工作树已有未提交改动。项目解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13、uv 0.10.12。`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。CLI 为 `0.174.0-alpha.17`，显式请求 `gpt-6-luna` / `high`。从既有入口逐篇使用临时 CLI 会话、冻结 Schema 和 Prompt，每版本最多两次启动，新增部分合计上限 800 次。项目运行端 API 调用为 0。

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync python .catalystkb/lp04/round-3d-evidence-full-450/run_full.py prepare
uv run --offline --locked --no-sync python .catalystkb/lp04/round-3d-evidence-full-450/run_full.py run --workers 10
uv run --offline --locked --no-sync python .catalystkb/lp04/round-3d-evidence-full-450/report_full.py
```

私有目录 `.catalystkb/lp04/round-3d-evidence-full-450` 的 `execution-plan.json` 绑定 40 份清单和样本快照指纹。各批 SQLite 保存运行快照和追加式尝试，`dispatch.jsonl` 记录调度结果。额度失败由冻结运行器在写入本次完成事件后暂停该批，调度器停止投递新批并收集已启动批次的结果。额度恢复后以原命令加 `--resume-evidence` 记录可核实的条件，批次指纹和已启动次数由冻结入口核验。各批无活动写入时用 `report_full.py --seal` 只读重放并导出私有合并证据。

`uv run --offline --locked --no-sync pytest -q tests/LP/test_lp04_predict_v2.py tests/LP/test_lp04_evaluation_v2.py tests/LP/test_lp04_round_v2.py` 通过 29 项，耗时 9.93 秒。`uv run --offline --locked --no-sync pytest -q` 通过 212 项，耗时 39.19 秒。另以合成调度回执验证遇额度限制后停止投递、缺恢复证据时拒绝恢复、提供恢复证据后继续原批次。锁和环境预检均通过。

## 全池只读重放结果

2026-12-08 北京时间 15:21:57 开始新增执行，16:10:32 得到最后一次预测回执。40 份新库与 5 份试跑库分别以 SQLite `mode=ro&immutable=1` 重放。原 450 个输入指纹各出现一次，分组、完整题录快照、原始响应重判结果和批次最终事件一致。早期 11 个有预测尝试的版本均进入合并结果。私有复验证据 `replay-20261208T161051968119.json` SHA-256 `5dce15166fc6c99dda614b0813e66537760c5f5837600360d72aea3207495943`，含 45 份清单及库指纹、运行 ID、逐次事件用量和逐版本最终处置。

| 样本组 | 版本 | 纳入 | 排除 | 待确认 | 技术失败 |
|---|---:|---:|---:|---:|---:|
| 概率 | 400 | 158 | 77 | 164 | 1 |
| 挑战 | 50 | 18 | 13 | 19 | 0 |
| 合计 | 450 | 176 | 90 | 183 | 1 |

新增执行共 405 次尝试，含 5 次重试。6 次失败包括 4 次响应身份与冻结版本不符、2 次 CLI 失败事件。4 篇重试后通过，1 篇两次响应身份校验失败，按原规则保留技术失败。全池共 458 次尝试、8 次重试、9 次尝试失败，未完成尝试及未处置版本均为 0。全程未触发额度暂停。

概率组 103 篇、挑战组 16 篇保留证据复核标记。全池包括原文未匹配 193 项和缺少支持 33 项。448 篇带位置复核提示，包括范围提示未覆盖 3,384 项、位置不符 127 项、提示无法核查 68 项、引文匹配歧义 86 项、范围原文未找到 42 项及来源字段不符 5 项。另有 560 条分段引文和 46 条存在空白差异的引文成功定位。单篇可计入多项。正式质量评分待独立人工参考对照。LP-04 为 `doing`，`LP_SCREENING_QUALITY` 为 `pending`。

## 资源与遥测

| 执行范围 | 模型与档位 | 启动或响应回执数 | 输入 | 缓存命中 | 输出 | 推理输出 | 经过时间 |
|---|---|---:|---:|---:|---:|---:|---:|
| 旧 50 篇 | `gpt-6-luna` / `high` | 53 | 905,727 | 299,520 | 78,862 | 24,362 | 14 分 24 秒 |
| 新增 400 篇 | `gpt-6-luna` / `high` | 405 | 7,086,105 | 4,881,280 | 566,002 | 178,240 | 48 分 35 秒 |
| 全池 CLI 累计 | `gpt-6-luna` / `high` | 458 | 7,991,832 | 5,180,800 | 644,864 | 202,602 | 两段合计 62 分 59 秒 |
| 主 Agent 至交付复验取证 | `gpt-6.2-sol` / `high` | 76 | 7,293,963 | 7,183,744 | 29,377 | 5,364 | 58 分 56 秒 |

CLI 数为尝试启动次数。旧 50 篇有 52 份用量回执，本轮新增有 403 份，全池累计 455 份。其余 1、2、3 次用量分别记为未知。全部已回执缓存写入为 0，缓存命中包含在输入中，推理输出包含在输出中。全池可核对输入与输出合计 8,636,696 Token。CLI 运行配置提供请求模型与档位，可用预测回执无独立的后端模型标识或底层请求重试计数。新增各次尝试累计经过时间 28,180.61 秒，含并行重叠。主 Agent 按当前轮次去重后的用量响应回执计数，私有 `agent-usage-delivery.json` 记录从本轮开始至北京时间 16:14:51 的取证，后续文档落盘和最终回复的用量暂未入账。子 Agent 调用 0 次。

交付复验逐项核对合并件 SHA-256、450 个输入指纹与原分组、45 个唯一运行 ID、458 次启动和完成配对、逐版本两次上限、任务状态及 Prompt 正文指纹，结果一致。`git diff --check` 通过。
