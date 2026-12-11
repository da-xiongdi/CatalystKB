# LP-04 三维正式评价记录

2026-12-09 · 原冻结样本池的 450 条预测及辅助参考均已就绪。正式评分待按冻结 V2 核对补充判据差异并落实独立人工参考要求。下文按时间保留抽样、暂停、恢复及回件记录。 [文档入口](../README.md) · [批准记录](../../../../docs/decision_log.md#lp-04-三维正式评价批准) · [辅助基准合并](#25-条回件校验与辅助基准合并)

## 抽样框预核对

使用冻结的 `lp04-sampling-1.0` 清单 `.catalystkb/lp04/manifest-v2.json`，SHA-256 为 `3fc25a1833dbecdda57d0f80ca904ae26f643cfd51902c936dd1302a6bba113e`。用 `uv run --offline --locked --no-sync python -` 在内存中对三个 `sets` 的规范化 DOI 取并集，再按 `groups[doi].screening_input.k1_doi_matches` 非空的 DOI 做保守排除。原框 2,175 个，旧三组共 483 个且无重复，已关联 K1 的 3 个均在旧三组之外，余 1,689 个是候选上限。仍需核对其它可能已曝光的开发、试运行和人工判读来源，按 DOI 排除其全部题录版本。

候选上限中，旧抽样规则的缺摘要和登记待确认线索均为 0，工艺分段线索 9 个。这些是按 `groups[doi].cues` 统计的历史题录线索，三维科学边界以新人工参考为准。抽样预登记需记真实挑战样本短缺和相应分母。旧样本可覆盖诊断回归。当前尚未抽取或揭示正式样本。

### 排除账落盘

2026-12-07 · 用户要求先排除旧样本，推进新一轮。按已有计划，将旧开发 50、概率 400、挑战 33 个 DOI 及旧三组以外的 3 个 K1 关联 DOI 登记为初步排除。项目私有文件 `.catalystkb/lp04/exposure-exclusions-v2-preliminary.json` 的 SHA-256 为 `d37bed45fe5561ba5c0839672506730d5126cee89cce9c40d8c88c381d7dfa21`。该账绑定上述旧清单指纹，逐组保存规范化 DOI，以 DOI 排除所有版本。旧三组互斥，候选上限 1,689。用项目环境的 Python 校验清单 SHA-256、分组 50/400/33、并集 483、额外 K1 关联 3 及原框 2,175，并以独占创建写入，已有不同内容时拒绝覆盖。

这是初步排除账，其他曝光来源仍需核对，正式抽样框、样本规模和种子尚未冻结。三维评价尚需 LP-03-R1 用户验收、最终运行配置和人工参考安排，真实模型运行条件需落实。此操作未生成正式样本、未调用模型或运行端 API。

## 环境与验证

Git 基点 `01e888c978e5d106008aca1069556bc001aea5f3`。使用 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。`uv lock --offline --check`、`uv sync --offline --locked --check` 和 `uv run --offline --locked --no-sync pytest tests/LP/test_lp04_sampling.py tests/LP/test_lp04_evaluation.py -q` 均通过，现有定向测试 16 项。新一轮真实模型和运行端 API 请求均为 0。三维预测、评分和质量验收待完成。

## 新轮用户授权与抽样预登记

2026-12-07 · 用户批准新轮 400 个概率样本、约 40–60 个挑战候选及 `gpt-6-luna` / `high` 真实题录筛选。本轮按范围中点预登记挑战目标 50 个。概率组按规范化 DOI 去重并排除曝光身份后，以 SHA-256 对 `[seed, 'probability', DOI]` 的规范 JSON 排序取前 400 个。种子 `80d795aa0efbb01796f49f414a6b414802cee1650873407ef48c7825fcd8ddc7` 在生成样本前随机产生。样本不追加或按结果替换。

在排除概率组的剩余框中，按 `co_coproduction`、`co_pathway`、`target_rwgs`、`low_selectivity`、`theory`、`staged`、`mixed_feed`、`multi_system`、`copper_role`、`nonthermal` 的顺序，每类最多取 5 个，按 `[seed, 'challenge/' + 类名, DOI]` 的规范 JSON 摘要排序，已抽中 DOI 不重复分配。指示词由 `src/catalystkb/lp04_sampling_v2.py` 的 `cues_for_text` 冻结实现，逐个合格题录版本各自匹配，按 DOI 合并线索。线索不等于科学标签。每类不足记录缺口，不用其他类别或随机样本补足。若总挑战数不足 40，报告缺口后停下复核。对新挑战集的概率推断不作主张。

抽样前须完成曝光来源核对、冻结排除账和代码指纹，并复验规则。新一轮实测尚未运行。已核对原 A/B 托管账 433 条与原 400/33 组完全对应，K1 登记的 3 个身份已被初步排除。初查曾因 DOI 子串误匹配报出 1 个额外身份，完整 DOI 字段复核后撤回该项。其他项目内可能的曝光来源尚待检查。

扩展核查项目私有目录的可解析 JSON/CSV 结构化 DOI，精确匹配后，旧排除账之外新增 0 个框内身份。K1 索引的 3 个框内 DOI 和 K4-02、M2、M3、M4 相关文件命中的各 1 个均已在排除账。核对覆盖原 433 条 DPAPI 托管账及其来源清单指纹。3 个不能解析的文件为依赖配置。无 DOI 字段的间接键、其他加密文件、自由文本及图像仍未穷尽，已按可得来源保守核对，不能声称不存在其他曝光。

三维抽样核心 `src/catalystkb/lp04_sampling_v2.py` 当前 SHA-256 `8c34de1053118ccfdd2b02bfeec467de177cad521e5ff15cf21da9d053a4cbcf`，合成测试 `tests/LP/test_lp04_sampling_v2.py` 为 `521ce5558430d45c66077281035583ed278c069d79e4aef3b986f391856c08ef`。独立审核发现 cue 迭代器在校验时被耗尽导致遗漏，整改后同席复验 5 项通过。`uv run --offline --locked --no-sync pytest -q tests/LP/test_lp04_sampling_v2.py` 5 项通过，0.48 秒。实际项目主会话 `gpt-6.1-terra`，推理档位未提供；执行和只读审核席显式 `gpt-6.1-terra` / `high`。真实模型执行工具仍在合成验证，实际题录筛选暂未执行。

样本生成前登记构建器 `src/catalystkb/lp04_round_v2.py` SHA-256 `92137175299cef3fb9dad2c883addef8cee331999b52a14b0ca78ae18b9a0b08`，判定代码 `src/catalystkb/screening.py` SHA-256 `2a9e3c955e81e7081a361e896ac2bc2950be6e8e5283f652e05fff27823d39f6`，排除账 SHA-256 `d37bed45fe5561ba5c0839672506730d5126cee89cce9c40d8c88c381d7dfa21`。构建器以 SQLite backup 在独立临时目录创建一致性快照，核对旧清单来源指纹及 K1，再构建三维版本身份。独立审核与合成数据库复验完成。模型预测的运行实现单独冻结。

### 新轮样本冻结

按上述预登记调用 `lp04_round_v2.freeze` 并由 `verify` 全量重建，私有目录 `.catalystkb/lp04/round-3d-v1/manifest.json` SHA-256 `66c987867f2b5f00a588d8bdbd477b98ead423bd279394a024b9e3649837b897`，重放逐字节一致。资格框 1,689，概率组 400、挑战组 50，十类配额各 5 且缺口均为 0，组间互斥且不含排除账 DOI。450 个 DOI 绑定 450 个题录版本。资格框按预登记随机算法每 DOI 抽取概率为 400/1,689，推断范围为此排除账下的资格框。挑战组为关键词候选，科学标签由独立参考评阅确认。抽样框线索指纹 `4fed99f65a67a4ae0f1192a94e13e8e71ae1556bb392ff1706cce1204df06f76`，规范化排除集指纹 `f36dfd8e266ebc888094737f162d3eee8f48ad908fb9bbb6d2e0101289f79aad`。未将题录原文复制到此清单。

预测运行器独立审核发现冻结样本身份绑定、总调用上限、异常事件与工具事件处理缺口，整改及合成复验后通过。Windows 本机 `codex-cli 0.174.0-alpha.17` 以合成题录请求 `gpt-6-luna` / `high` 三次。首次 120 秒超时，无计量回执；补上用户代理后第二次返回但未通过响应验证，计量输入 17,190、输出 1,596 token；第三次诊断为 `measured_data` 强结论无引文，输入 34,783、缓存命中 17,024、输出 1,680 token。真实后端模型身份未由回执独立提供。预测配置正在补充强结论引文说明并复验。这三次尝试均未使用真实题录，尚无三维模型预测、人工参考或质量评分。

已按用户批准的独立人工参考安排，在 `.catalystkb/lp04/blind-3d-v1` 生成 450 条 A/B 空白盲评材料并验证。两组题录材料一致且返回模板分别绑定评阅角色，身份映射由本机 DPAPI 封存。各来源逐行指纹和 V2 题录身份与冻结清单核对。A/B 题录 HTML SHA-256 均为 `2c2d33ec46d678ea64e9fe316075bdc8a5a4cd0f9bb36a2b652719065dee39fa`，A 返回模板为 `06631aeffa5d6a4559d280a95e3ea838a88a5f46aec937dd74ab39369d512e57`，B 返回模板为 `f82ece41eee15e1d0cb15778acbb1f0f723ec71376eea8d65a9f4e55aef35f29`。尚未生成或接收人工判读结果。

第四次合成题录 CLI 预检追加强结论引文说明后通过 V2 判定，返回 `include`，计量输入 17,261、输出 1,591 token。此次真实 CLI 使用 `gpt-6-luna` / `high` 请求配置，实际服务端模型身份未由回执独立证明。项目运行端 API 调用 0。真实轮次预登记逐版本最多 2 次、450 个版本合计最多 900 次 Codex CLI 启动，超限时保留未完成状态。实际 prompt 为冻结 V2 Prompt 加已审核的引文说明，运行快照绑定 prompt、schema、样本、代码、模型请求与上限。当前运行器 SHA-256 `17aca612a7641c1f7ac4f5390ad8e7c9c7c0ada01ecce1a96716282cc6a8be44`，预测器测试 SHA-256 `69f023a72b2708c391f722d8503b7f1e1b238be395e42b368f51df51e79d539b`。复验后构建器 SHA-256 `3107f91411bc341562723a5e011717e76902dd4ac381decea770beb54e6e76d1`，显式保留原生成器指纹重放原样本成功。独立审核的兼容和恢复问题均已整改并复验。

真实题录预测已启动，运行 ID `e8fec72475b39bf8a528e5f4edf59d43b8758e56c792f7869e6acf370a3af46a`，本地私有日志 `.catalystkb/lp04/round-3d-v1/predictions.sqlite3`。运行库事件逐尝试先记录开始，再记录响应、校验及用量，错误定位由有限重试处理。该库含真实题录与模型输出，作为私有资料管理。完整数量和结果待运行结束登记。模型操作员不读取人工参考回件。当前人工参考包为空白模板，尚无人工质量标签。

2026-12-08 · 用户要求先停止。已中断预测进程并核对写锁释放。运行库累计 19 次 started、17 次 finished，涉及 11 个题录版本；已完成尝试中 4 次通过校验、13 次因响应校验失败，另有 2 次启动未记录完成，均保留原事件并计入尝试上限。上述次数为尝试而非文献最终处置。人工盲评回收工具的整改同时中断，当前合成测试有 2 项失败，尚待修复和独立审核。任务保持 `doing`，质量门禁保持 `pending`。

## 2026-12-08 离线整改送验

只读复核原运行 19 次启动、17 次完成、4 次通过。上段所称 13 次响应校验失败按因果对账为 9 次引文校验失败和 4 次 CLI 额度失败。2 次未完成原样保留，单次停止原因未得到输出佐证。原 400/50 样本、冻结快照、旧空白评阅包和尝试均保留。旧包实测为 `lp04-human-reference-2.0`，托管目录中仅有清单封存件。原运行器字节已另存到私有的 `round-3d-v1/frozen-runner.py`，SHA-256 与冻结快照一致。 [逐次失败及原库指纹](../archive/three_dimension/three_dimension_prediction_failure_audit.md)

预测运行器在明确的 CLI 额度失败后保留完成事件并暂停批次。合成复验包括非结构化前置消息、坏响应、断点、总额度和逐版本额度。另用归档的原运行器对合成库重放第 1 次启动后中断的状态，确认改版因运行指纹被拒，同指纹可以从第 2 次启动并完成。原实测库仍处在暂停时的状态。引文提示补充字段内 Unicode 字符区间与同研究部分范围检查，确定性判定与 Schema 沿用已冻结 `lp-screening-2.0`。提示调整的真实效果待未曝光样本复验。

人工参考回收版本为 `lp04-human-reference-2.4`。原两项失败来自合成夹具仍按单行索引和缺少冻结 `snapshot`。经 A/B 独立回收，存在分歧的条目由人工 C 回收，按原回件、版本、角色声明和材料封存重放，保留 `unjudgeable`。A/B 任一记录字段存在差异即送 C。评阅来源为托管流程和评阅者本人声明，席位身份由托管边界管理。新说明需另制评阅包。评分入口 `python -m catalystkb.lp04_evaluation v2` 使用指定指纹的题录清单、托管参考和独立封存预测库。它核对冻结配置、题录版本和尝试事件，拒绝不完整预测、换绑和模型裁定。V1 评分依旧可重放历史人工参考，并拒绝显式带模型来源的封存。

合成入口覆盖 3×4 矩阵、边界覆盖、误排和误纳、未判纳入、失败计入召回分母、可判精确率及双侧 95% Wilson 区间。合成概率组示例的召回率为 1/4、可判精确率为 1/2、覆盖 `mixed_feed` 的条目为 6，其中误排分母 4、误纳分母 1。挑战集单列描述。分母为 100 时复算 99/100 未达召回下限、100/100 达到，95/100 未达精确率下限、96/100 达到。真实人工回件及正式质量结果仍待取得。

Terra High 独立审核复现题录年份可被当作维度证据的 P2。原盲评执行席限制证据字段并补上缺摘要检查。原审核席复跑反例和 9 项集成测试后关闭 P2，耗时 22.63 秒。 [独立审核记录](../archive/three_dimension/three_dimension_offline_independent_review.md)

### 冻结、命令与资源

Git `HEAD` 与开始时本地 `origin/main` 引用均为 `01e888c978e5d106008aca1069556bc001aea5f3`。项目解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13、uv 0.10.12。`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。

冻结配置 `lp04-3d-offline-remediation-1.0` 文件 SHA-256 为 `8da6e1c7873c01859f9d4339da83f4c57de9254cbfe6a7ffee34754f909dd0a9`。有效 Prompt SHA-256 为 `8a0842d1f05b6a3c67d3a296ba853f35ffbb2a2ce3829097b2c5032bab8f06a0`，响应 Schema 规范 JSON SHA-256 为 `de80ce64bccd9fb0a23b56a29b179d72285de6b7bbe87bb1b38a3e845a19568f`。改版的代码、评阅说明和边界枚举指纹见冻结文件。新样本及真实执行配置尚待用户确定。 [整改配置](../three_dimension_offline_configuration.json)

| 命令 | 结果 |
|---|---|
| `uv run --offline --locked --no-sync pytest -q tests/LP` | 119 项通过，35.07 秒。 |
| `uv run --offline --locked --no-sync pytest -q` | 209 项通过，39.48 秒。 |
| `uv lock --offline --check`、`uv sync --offline --locked --check` | 依赖锁与现用环境通过，12 个包，无同步改动。 |
| `git diff --check`，未跟踪文件用 `git diff --no-index --check -- NUL <path>` | 已跟踪差异和本轮交付文件通过。已有未跟踪 `lp04_sampling_v2.py` 第 105 行报告文件末尾空行，保留冻结文件原字节及指纹。 |
| `uv run --offline --locked --no-sync python -` | 执行只读运行快照及事件回查、原冻结运行器的合成中断重放、配置冻结和指纹核验。真实库保持原 SHA-256。 |

主 Agent 按项目配置为 Sol High，当前工具未提供主会话模型和推理档位的后端回执。会话启动时没有可复用子线程。新建 `/root/predict`、`/root/blind`、`/root/audit` 共 3 席，均显式 `gpt-6.1-terra` / `high`、`fork_turns=none`。对原盲评席与原审核席各续派一次。预测席定向合成 17 项通过（pytest 0.77 秒），盲评席最终定向 4 项通过（14.22 秒）。审核席的两轮定向耗时单独登记。上述耗时为测试用时，Agent 总耗时、开发端输入输出 Token 与缓存遥测未提供。

原运行已有回执的累计输入 470,457 Token，其中 233,088 为缓存命中，输出 45,285 Token，其中 12,740 为推理输出。无回执的尝试没有实际用量值。本轮新增真实题录预测及运行端 API 调用均为 0。

### 暂停后的待决事项

1. 是否按原指纹恢复历史批次用于诊断。逐版本原样继续时，19 次启动均已占用额度。总余额 881 次，439 个未触达版本最多还能启动 878 次。原运行器、原确定性判定源码、CLI 可执行文件、Prompt、Schema 和完整题录快照均与原指纹匹配。恢复还需实际席位额度可用及用户解除暂停。
2. 是否批准按整改配置开展未曝光的正式复验。先按 DOI 冻结全版本曝光排除账、规模、种子、角色与执行额度，再开新轮次。配置基于本地代码、Prompt、Schema、包和评分版本冻结。新轮次的样本、运行 ID 及实测预算须在正式执行前单独冻结。 [重新评价计划](../../../../docs/plans/LP_screening_v2_change_plan.md#2026-12-08-暂停后的重新冻结) · [离线配置](../three_dimension_offline_configuration.json)

## 位置提示整改复验

2026-12-08 · LP-04 新预测默认使用 `lp04-location-review-1.0`。模型给出原文引文、来源字段和可空的行句提示。Python 在冻结题录中寻找原文。行句不匹配、找不到范围锚、引文与范围提示不一致或引文重复出现时保留预测及复核标记。评分报告各组有位置复核标记的题录版本数，沿用原指标分母和阈值。无法从题名或可用摘要找到引文、强结论缺少引文、题录版本错绑各自按原文证据或身份错误处理。

句界按标点近似划分。未识别的位置表述保留原文并标记需复核。没有可定位的范围锚时，程序无法检查引文与所标范围的位置关系。引文的研究部分归属和论证语义由模型判断并在正式评价中独立核对。

新配置 `lp04-3d-offline-remediation-1.1` SHA-256 `906f2771c34f35f7b52d85ed56f08ea9abf84b0a66492ad385fbc6b3193b5044`。有效 Prompt SHA-256 `13617cccfce5e914fbbb3a01f8bf296dfdc39177a9adc8ac6aca43c05c72d347`，响应 Schema SHA-256 `bb13fbc3f2714ff65695943b8ca9d86cf2b8ba35a930b93c326c9f64900456d9`。上一版配置继续保留，改动的原运行器和评分源码按上一版配置指纹另存于私有目录 `lp04/offline-config-1.0`。原实测运行库、原冻结抽样清单和原运行器的指纹复核一致。 [新版配置](../three_dimension_location_review_configuration.json)

| 执行命令 | 结果 |
|---|---|
| `uv run --offline --locked --no-sync pytest -q tests/LP` | 120 项通过，35.17 秒。 |
| `uv run --offline --locked --no-sync pytest -q` | 210 项通过，39.02 秒。 |
| `uv lock --offline --check`、`uv sync --offline --locked --check`、`git diff --check` | 锁和环境通过，已跟踪差异空白检查通过。 |

复用独立 Terra High 审核席 `/root/audit` 一次，分别复现省略位置被拒收与错句未触发提示，整改后同席复验通过。测试耗时见审核记录，Agent Token、缓存和总耗时未提供。真实题录预测暂停，新版质量实测待未曝光样本与正式人工参考。 [独立审核](../archive/three_dimension/three_dimension_offline_independent_review.md)

## 沿用原冻结样本池

2026-12-08 · 用户选择沿用 `.catalystkb/lp04/round-3d-v1/manifest.json` 的原样本池。概率组 400、挑战组 50，原清单 SHA-256 `66c987867f2b5f00a588d8bdbd477b98ead423bd279394a024b9e3649837b897`。先前整批排除及重新抽样的提议撤回。模型配置仍采用已冻结的位置提示版。

用 `uv run --offline --locked --no-sync python -` 对暂停的预测库以 SQLite `mode=ro&immutable=1` 按输入版本指纹匹配原清单分组。19 次历史启动涉及概率组 11 个题录版本。概率组其余 389 个及挑战组全部 50 个题录版本无历史启动事件。旧盲评托管目录仍仅见清单封存件。空白评阅材料的分发和接触情况须由托管方核对。原池保留 450 条。正式未曝光评价的纳入资格和实际分母按确认的曝光及原质量口径确定。数据库 SHA-256 与暂停点一致，真实预测仍处于暂停状态。 [用户决策](../../../../docs/decision_log.md#lp-04-沿用原冻结样本池)

### 全池盲评材料

用户随后明确将有历史预测尝试的 11 条一并纳入新版评价。新版固定使用原 400 个概率样本和 50 个挑战样本的题录版本。历史运行继续封存，评分使用新版独立预测。人工评阅保持遮盲。

用 `uv run --offline --locked --no-sync python -` 调用 `catalystkb.lp04_blind_v2.prepare` 和 `verify`，在本机 `.catalystkb/lp04/blind-3d-v2-4` 生成 `lp04-human-reference-2.4` 的空白包。两份角色 ZIP 各含 `catalogue.html`、`return.csv` 和 `instructions.md`。每份 CSV 有 450 个相同盲 ID，角色绑定逐条不同，所有判断字段为空。两包题录 HTML SHA-256 均为 `e2fed551d193bce814550a925efc26a01a6a874fbbf2f0589d3f1fff14f75dfb`。A ZIP SHA-256 `d0da3b07534273cde2bee9e2d2e8b356369041f360e0936af634bff41fa71a4a`，B ZIP SHA-256 `6f58b28bed2a5d0bf6fe513d737dbf64a1a8ea5bcfedbeddcf2f6f28290579f0`。解压校验与角色目录逐字节一致。DPAPI 封存的身份映射留在本机托管目录。预测库 SHA-256 与暂停点一致。

托管员分别将 A、B ZIP 交给对应评阅者。两人独立根据题名和摘要填写自有 CSV，按研究部分记录 D1、D2、D3 及原文依据，给出相关、不相关或不可判的结论。回件附评阅人姓名及本人独立完成的声明。A/B 回收后由托管流程生成分歧包供人工 C 评阅。当前 A/B 包已可分发，回件待收。 [用户决策](../../../../docs/decision_log.md#lp-04-沿用原冻结样本池)

### 新版十篇独立预测

按用户授权，使用冻结位置提示配置对原概率组前 10 篇执行 Codex `gpt-6-luna` / `high` 独立预测。十篇已完成，8 篇通过响应校验，2 篇技术失败。全部 13 次尝试有用量回执，输入 229,078 Token、输出 22,184 Token。原实测运行库及完整清单指纹复验一致。十篇实际质量须与封存人工参考对照评价。 [执行和逐次 Token 记录](../archive/three_dimension/three_dimension_prediction_preview_10.md)

### 引文匹配整改

2026-12-08 · LP-04 新执行默认使用 `lp04-evidence-review-1.0`。Python 可忽略空白排版差异，或按顺序匹配同一个题录字段中的省略号分段。重复位置保留歧义提示。模型提供的引文或转述原样保留。转述、无法匹配或明确判断缺少依据时添加证据复核标记，预测照常封存和评分。题录版本及响应结构仍需校验。同一研究部分的归属和证据支持关系由模型判断，并在正式评价中用独立人工参考核对。

用 `uv run --offline --locked --no-sync python -` 对旧十篇运行库的 13 个已保存响应执行只读重放。旧策略按原指纹复算仍为 8 次有效、5 次失败。应用新策略离线检查时，原先 8 次有效结果的处置一致，旧 5 次引文失败均可保留。事件 20、22 经空白处理定位，事件 8 的三项引文可按段定位。事件 6、12 分别仍有 1、2 条引文找不到原文，保留证据复核标记。原库指纹复验一致。本次仅离线应用新判定规则，下一轮真实模型输出效果尚待核对。

新版离线配置 `lp04-3d-offline-remediation-1.2` SHA-256 `4fe229a070eb8b324c548bcfc09642df9bbd1e0b0cbb8aa6d0220547bb00fed6`。Prompt SHA-256 `33a36b0dccf5fa1ea4226f7ffcb0bc8a9af663a5475c5e548fd566efdbb4f898`，响应 Schema SHA-256 `bb13fbc3f2714ff65695943b8ca9d86cf2b8ba35a930b93c326c9f64900456d9`。上一版变化涉及的执行与评分文件已按原配置另存私有目录 `lp04/offline-config-1.1`。 [新版配置](../three_dimension_evidence_review_configuration.json)

| 命令 | 结果 |
|---|---|
| `uv run --offline --locked --no-sync pytest -q tests/LP` | 122 项通过，38.43 秒。 |
| `uv run --offline --locked --no-sync pytest -q` | 212 项通过，42.78 秒。 |
| `uv lock --offline --check`、`uv sync --offline --locked --check`、`git diff --check` | 锁、环境与差异空白检查通过。 |

复用独立 Terra High 审核席初审并同席复验。修复省略号分段在多处匹配时漏发歧义提示的问题。审核席用时为测试运行时间，Agent Token、缓存及总耗时未提供。 [独立审核记录](../archive/three_dimension/three_dimension_offline_independent_review.md#引文匹配变更复验)

### 新版五十篇独立预测

按用户批准，用引文复核版配置及 Codex `gpt-6-luna` / `high` 跑原概率组前 50 篇。五组全部完成，50 篇通过响应校验，处置为纳入 18、排除 10、待确认 22。53 次尝试中 52 次有用量回执，已回执输入 905,727 Token、输出 78,862 Token。1 次 CLI 失败用量未知。结果已经逐组只读重放。 [执行明细](../archive/three_dimension/three_dimension_prediction_preview_50.md) · [实际 Prompt](../three_dimension_evidence_review_prompt.txt)

### 原冻结全池独立预测

2026-12-08 · 按批准使用引文复核版 `lp04-3d-offline-remediation-1.2` 和 Codex `gpt-6-luna` / `high` 完成原冻结样本池预测。复用同版 50 篇，新增执行 400 篇。五份旧库与四十份新库分别只读重放，450 个题录版本各有一个最终处置，包含 11 个有早期预测尝试的版本。概率组纳入 158、排除 77、待确认 164、技术失败 1。挑战组纳入 18、排除 13、待确认 19。119 篇保留证据复核标记，448 篇保留位置复核提示。正式质量评分待独立人工参考对照，LP-04 继续 `doing`，`LP_SCREENING_QUALITY` 继续 `pending`。 [全池执行、复验和用量](three_dimension_prediction_full_450.md)

## 2026-12-08 三维盲评回件审查

本轮限用户指定的 A 交付目录、B 回件和 CatalystKB 本轮托管材料。两份 CSV 均有 16 列、450 条数据、450 个唯一盲 ID，覆盖概率组 400、挑战组 50，无缺号、越界或换绑。冻结题录均为单个版本，无冻结身份阻断项。两份回件均按一个研究部分填写所有题录并标记范围完整，其中 A 有 12 条、B 有 60 条自标 `multi_system`，须按摘要核对是否涉及独立的研究部分。逐字引文均可定位到所指冻结题录字段。科学判断、引文是否支持相应维度及研究部分归属未逐条裁定。

- A 的整份回件通过 `lp04_blind_v2._parse_return`，SHA-256 与交付自报一致。交付的声明明确记载 AI 预填，签名和日期为空，当前回件没有独立人类判读资格。原草稿应保留其来源。K2 有 81 条在相关性为 `irrelevant` 时仍为 `yes`。冻结题录中 20 篇 Review，19 篇为 `not_judged`，第 336 条数据为 `no`，与交付说明的全为 `not_judged` 不符。
- B 首个且唯一的逐条结构拒收位于第 276 条数据（含表头为第 277 行）。三维均不可判且引文均为 `none`，同时填 `missing_abstract=no`。冻结题录有可用摘要，当前解析器要求 `no` 有至少一处有效引用来确认对应版本。内存中仅将该字段改为 `unjudgeable` 后，450 条通过现入口，原文件未改。评阅者可补可核对的原文定位以维持已知摘要状态。B 的 K2 为 421 条 `no`、29 条 `not_judged`、0 条 `yes`，其中 330 条 `relevant` 为 `no`。20 篇冻结类型为 Review 的记录均为 `not_judged`。K2 填写口径和具名独立声明待 B 核实，本次交付目录无声明。
- 直接 `verify` 现场包报 `packet integrity mismatch`。与已登记 ZIP 比较，唯一不同为 B 目录的 `return.csv`。在私有临时目录从原 A/B ZIP 重建两份空白包，复制原托管映射，使用冻结样本和历史源清单经 `_context` 完整重验通过。B 原 ZIP 内空白模板 SHA-256 `b4f14de28141d51e423cea53d60e2ea10e68856dbb0bce7b5e196fabd28c2d`。本轮保留现场原样，后续回收时应将已填 B 回件存为独立输入并用已验证 ZIP 恢复空白模板。

| 回件 | 相关 | 不相关 | 不可判 |
|---|---:|---:|---:|
| A | 330 | 111 | 9 |
| B | 344 | 76 | 30 |

按盲 ID 对照最终标签，一致 388/450（86.2%），分歧 62/450（概率组 56/400，挑战组 6/50）。其中 37 条为相关与不相关直接冲突，25 条涉及不可判。三维分别存在 D1 52、D2 11、D3 41 条差异，允许同条计入多个维度。现有托管实现按全字段判断送裁。`study_part` 命名为 A 的 `1` 与 B 的 `main`，理由也逐条不同，所以本批假如通过回收，按现有比较规则将标记 450 条差异。以上均为交付对照，未生成 C 裁决包。 [回收实现](../../../../src/catalystkb/lp04_blind_v2.py)

执行 `uv run --offline --locked --no-sync python -`，以 `lp04_blind_v2.verify`、`_context`、`_bindings`、`_parse_return` 对现场原包、暂存包和两份回件依次校验，逐盲 ID 重跑解析以定位拒收，再从原回件统计标签及字段差异。`uv run --offline --locked --no-sync pytest -q tests/LP/test_lp04_blind_v2.py` 合成回归 4 项通过，16.09 秒。使用 `D:/work/CatalystKB/.venv/Scripts/python.exe`（Python 3.12.13、uv 0.10.12），`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。Git 基线 `01e888c978e5d106008aca1069556bc001aea5f3`，本轮实测回收代码 SHA-256 `232b9138c34b43b528dc063183d39178b97431eefbf9af2b908e25270a8870f78`。

原回件 SHA-256 分别为 A `495299a5ffb10abe7d825ab1896fddb9faf1a0b90174686ad44a57defcd5ff37` 和 B `3b1e0bbb6515300c76137029d080a9395d92ed5f594a760fd309445c6d049b8f`。私有 `.catalystkb/lp04/blind-3d-v2-4-return-audit-2026-12-08.json` 记录拒收数据行和输入指纹，自身 SHA-256 `475c3782c632958398a93ded10935a955140476f630c2a6f37ce9c5ad3834865`。两份回件字节复核不变，托管仍只有清单。LP-04 保持 `doing`，质量门禁保持 `pending`。本轮为本机确定性核查，未执行论文模型判读、远程 API 或人工参考封存。主 Agent 依项目配置为 Sol High，无新增子 Agent，后端席位与 Token、缓存遥测未提供。

### A/B 参考用途批准

2026-12-08 · 用户批准按与人工判读同等的参考用途使用上述两个指纹版本，供对照复核和辅助评价。以盲 ID 汇合，388 条最终标签一致可用作一致候选，62 条分歧保留双方判断。A 登记为 AI 预填且未见独立人工确认，B 登记为评阅来源未核实并保留第 276 条数据的结构异常。独立人工参考及正式质量门禁沿用已批准的评价口径。此次更新仅登记用途，未运行评分。 [用户授权](../../../../docs/decision_log.md#lp-04-三维-ab-回件参考用途批准)

2026-12-08 · 从上述原回件按冻结盲 ID 拉取 `relevant` 与 `irrelevant` 直接冲突的 37 条，概率组 33、挑战组 4。A 相关 B 不相关 5 条，A 不相关 B 相关 32 条。私有清单 `.catalystkb/lp04/blind-3d-v2-4-relevance-conflicts-37.csv` 记录冻结题名、两份原回件数据行号（从 1 起，不含表头）、三维标签及理由，SHA-256 为 `8e756c80f91cfdec23e4c4b1bbd6b2b734c59957ab178f43e20935fa152aaeee`。用 `uv run --offline --locked --no-sync python -` 重验两份原件指纹、450 个角色绑定、冻结题录和样本分组，逐字段回读核验导出。清单用于复核，条目尚未裁定。

### 37 条独立送审包

2026-12-08 · 按用户要求形成 `.catalystkb/lp04/lp04-independent-review-37-v1.zip`，由用户自行分发。ZIP SHA-256 为 `c1d2cc4cb33450f7534a16559e4e0b95c36c3aa4c3a2037b542064a6fb9c0e4c`。包内有 `catalogue.html`（37 篇冻结题名、摘要及题录元数据）、`instructions.md`（三维评阅说明）、`return.csv`（空白回件）和 `attestation.md`（具名声明）。评阅方仅见所选题录和判读要求。A/B 判断、样本分组及托管映射留存本机。

以 `uv run --offline --locked --no-sync python -` 核查原清单指纹、37 个盲 ID、冻结版本和来源行指纹，逐条核对题名、摘要显示内容和模板成员，再回读验证 ZIP 文件及四份成员。目录和模板 SHA-256 分别为 `54dbe11b4949da13877a56f52d26f09e55751b085c6a3a6aeb855615f0988bb9` 和 `7432c3cc4961b2398a6af6fbfea3e834a33274ab9286b153d4bc9fcc169c2b4e`。送审批次复用 V2.4 字段，绑定由 `_bindings` 按 `independent-review-37-v1` 及 `selection_sha256`、`catalogue_sha256` 生成。37 行合成回件在内存通过 `_parse_return`，方便回收时按该批次校验。当前为独立补充评阅，待用户分发和回件，正式 C 托管状态保持原记录。

2026-12-08 · 用户指出 `instructions.md` 缺少 K2 的判断对象和取值标准。依据三维筛选协议补充 K2 实测数据候选定义，说明何时填 `yes`、`no`、`unjudgeable`、`not_judged`，加入实测、纯理论及综述例子。用 `uv run --offline --locked --no-sync python -` 生成并回读 `.catalystkb/lp04/lp04-independent-review-37-v2.zip`，SHA-256 `20195fe45092da2a6c655957d3f2458f0cc90ac2a7f896dd40acc658483de401`。唯一字节变化为 `instructions.md`，SHA-256 `95141c299a5962ec68690c507391dd94c2b9ee8e6b8ab7bdc7d9dfe42f3628c5`。题录、空白回件、评阅声明以及既有盲 ID 和绑定沿用同一批次。已填写的回件可由评阅者按补充说明复核 K2。 [三维筛选协议](../../../../docs/literature_screening_protocol_v2.md#候选价值与后续准入)

### 第三方复核回件校验

2026-12-08 · 用户提交私有 `.catalystkb/lp04/review-return.csv` 并授权等效于人工复核，SHA-256 为 `2507225a8cd6e04a5622a27c88536b52a0e5b7eed56eb9eeb281c392b28066e3`。本次可见交付为 CSV，来源登记为用户授权的第三方复核，未附具名声明。41 个研究部分行覆盖全部 37 个送审盲 ID，角色绑定逐条正确，无缺号和越界。两版送审 ZIP、冻结目录与模板指纹均复验通过。

按 DOI 层最终标签，相关 2、不相关 5、不可判 30。其中 7 条明确标签全部通过结构校验，5 条与 A 同判、2 条与 B 同判，全部来自概率组。概率组其余 26 条及挑战组 4 条均不可判。7 条明确判定按人工复核等效登记为该批冲突复核结果，30 条保留不可判。另有 25 条涉及不可判的 A/B 分歧在本次送审范围之外。

按盲 ID 独立重跑 `_parse_return`，35 个通过、2 个拒收。第 25、33 数据行的三维引文均为 `none`，却填写 `missing_abstract=no`。第 33 行和第 32 行共属一条，后者已提供定位。冻结题录均有摘要。只在内存将第 25、33 行的缺失状态调整为 `unjudgeable`，全批结构通过，两个条目的原最终标签仍为 `unjudgeable`。正式原件不作修改。另有第 16 数据行属于 Article，填 `K2=not_judged`，K2 标为待复核，原相关性标签为 `relevant`。数据行号从第一条数据起算，不含表头。

执行 `uv run --offline --locked --no-sync python -`，以 `D:/work/CatalystKB/.venv/Scripts/python.exe`（Python 3.12.13、uv 0.10.12，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`）核对题录来源指纹、批次绑定、逐条结构和 K2 枚举口径。Git 基线 `01e888c978e5d106008aca1069556bc001aea5f3`。逐条回读对照表 `.catalystkb/lp04/lp04-third-party-review-37-audit-2507225a8cd6.csv`，SHA-256 `56ab2de9c0a9ae9933cb350df87ecd82ac65d61a4a0f2a04a006d46ea68b1e8f`。本轮为确定性校验与汇合，未逐条重判科学证据，正式质量评分及托管封存待完成。 [用户授权](../../../../docs/decision_log.md#lp-04-三维第三方复核人工等效授权)

### 第三方复核修订材料

2026-12-09 · 用户授权 `.catalystkb/lp04/independent_review` 的修订回件按人工复核等效使用。`review-return.csv` SHA-256 `480c735d1df989f08c95c8f4b2827c34d525c79148927d468a1f79b2dc03c130`，`attestation.md` SHA-256 `b6647402f73903a1c83c002c5a0732d4a598bb947a80ee2f2513c45675e16f73`。声明署名 Codex（AI 评阅者），记录独立审阅题名与摘要及其补充判据。模型具体席位和推理档位未提供。37 个盲 ID、51 个研究部分完整覆盖原包，批次绑定一致，整表与逐盲 ID 的 `_parse_return` 均通过。上一版两条摘要字段异常在修订版均通过结构校验。新版中 K2 的文献类型和三维前置条件均通过确定性检查，51 行分别为 `yes` 19、`no` 30、`not_judged` 2。

以 12 月 8 日已登记的第三方对照表作基线，30 条不可判转为 18 条相关、12 条不相关。原 7 条明确判定有 6 条相同，1 条从不相关改为相关。修订版为相关 21、不相关 16，概率组 19/14，挑战组 2/2，与 A 同判 19 条、与 B 同判 18 条。对照统计使用授权修订版声明的判据。

- D1 的修订判据硬性要求明确报告含 CO₂ 进料与甲醇生成。冻结协议允许明确服务于目标反应的催化科学研究，并在关联证据不足时保留待确认。修订版 16 个不相关条目均有至少一个仅 D1 反对的部分，合计 18 行，供核对反证是否成立。
- D2 的修订声明将有明确温度的光照辅助实验判为支持。冻结协议单列光热协同，热边界不清时待确认。修订版第 45 数据行以含光照说明的引文判 D2 支持。
- D3 的修订声明允许参与甲醇合成的含铜相中 Cu 只作促进组分。冻结协议要求 Cu 为主要或共同主要活性组分。修订版第 1、13 数据行同时给三维支持及 `cu_promoter`，需回查同一部分的 Cu 角色证据。

用 `uv run --offline --locked --no-sync python -` 校验 ZIP、模板、盲 ID、绑定、冻结题录抽取和引文定位，并逐字段回读私有对照表 `.catalystkb/lp04/lp04-third-party-review-37-audit-480c735d1df9.csv`，SHA-256 `0998e279b63a13b62fc698d21aad814efcefee8c5c062d218d6458695298fe2c`。项目解释器和 `uv.lock` 沿用上一节记录，回收模块 SHA-256 `232b9138c34b43b528dc063183d39178b97431eefbf9af2b908e25270a8870f78`。数据行号从第一条数据起算。原件及声明保持原字节。此次更新记录授权结果和协议差异，科学证据未逐条重判，正式评分和验收待完成。 [用户授权](../../../../docs/decision_log.md#lp-04-三维第三方复核人工等效授权) · [冻结三维协议](../../../../docs/literature_screening_protocol_v2.md)

### 25 条剩余分歧独立送审包

2026-12-09 · 按用户要求整理 A/B 最终相关性分歧中涉及不可判的全部 25 条，概率组 23、挑战组 2。现场 A 角色目录存放的是空白模板。按上次审查已登记的原 A 回件 SHA-256 核验并留存私有原字节副本 `.catalystkb/lp04/inbox/A-3d-v2-4-audited.csv`，连同原 B 回件逐条校验盲 ID 和角色绑定。复算 62 条分歧，25 条与前批 37 条互斥且合计覆盖全部分歧。原 A/B ZIP 用于只读恢复空白评阅材料，冻结题录与登记来源指纹复验通过。

本批 `.catalystkb/lp04/lp04-independent-review-25-v1.zip` SHA-256 `00a5703617aaafbfefec50389a1818fdf0f5eb1a6515bb16960eed72894a480b`。包内为冻结题录目录、空白回件、评阅说明和评阅人声明。说明沿用 37 条包的 K2 取值与示例，补充冻结 V2 对科学关联、光热协同和 Cu 活性角色的边界。A/B 标签、样本分组及托管映射只记在本地私有证据。对账回执 `.catalystkb/lp04/lp04-independent-review-25-v1-receipt.json` SHA-256 `396967ebcb83f409c18c6f15fe87e91d91d05caad73367946a0206c7d3ed4565`，含逐条来源行和批次绑定输入。送审包交用户分发，回件待收。

执行 `uv run --offline --locked --no-sync python .catalystkb/lp04/prepare_independent_review_25.py` 及同命令加 `--verify`，ZIP、四个成员和回执均可逐字节重建，25 条合成回件通过现有解析入口。`uv run --offline --locked --no-sync pytest -q tests/LP/test_lp04_blind_v2.py` 通过 4 项（15.36 秒）。解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13，uv 0.10.12，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`，Git 基线 `01e888c`。本轮为本机确定性整理，子 Agent、真实题录模型与项目运行端 API 调用均为 0。LP-04 为 `doing`，正式质量评分与验收待完成。

### 25 条回件校验与辅助基准合并

2026-12-09 · 用户提交 `.catalystkb/lp04/independent_review_25`。`review-return.csv` SHA-256 `77768d9d7cd6a894577eea8eddcac60b28e26e32926fb53af7392142f226913e`，`attestation.md` SHA-256 `636b0623045641790a94e2ca39b82be24d40398d20f30747f188cc0c1f4aa5be`。声明署名 Codex（OpenAI AI 评阅者），席位标识和推理档位未提供。25 个盲 ID、36 个研究部分全部覆盖原送审包，绑定、版本和逐字证据通过原 `_parse_return` 校验。按回件判据，相关 14、不相关 11，分组为概率组 14/9、挑战组 0/2。14 条与 A 同判、2 条与 B 同判，另 9 条与双方原标签均不同。

声明沿用补充判据。D1 要求同一部分明确报告含 CO₂ 进料和甲醇生成，14 个研究部分仅 D1 判为反证。D2 增加均相排除、光照辅助纳入及部分场景默认热驱动，第 6 数据行只有 D2 反对。D3 允许含 Cu 的促进组分，冻结 V2 仍要求主或共主活性角色。K2 研究部分共 `yes` 6、`no` 19、`not_judged` 11。第 34、35 数据行属于同一条登记为 Article 的题录，声明依据摘要自述 Account 按综述标 K2，保留类型与判读口径差异。数据行号从第一条数据起算。以上为回件核查和确定性差异，科学证据未逐条重判。

按用户给出的合并规则生成私有 `.catalystkb/lp04/lp04-3d-auxiliary-reference-450-v1.csv`，SHA-256 `f9cd351fb2675f7ca3fb0bd3a2bbbca04caf2800a30b35bc12037a9ea150222f`。规则为采用 388 条 A/B 最终相关性共同标签，叠加第三方 37 条修订与本批 25 条标签，逐条保留 A/B 原标签和最终标签来源。概率组相关 312、不相关 83、不可判 5，挑战组相关 33、不相关 15、不可判 2，合计 **345/98/7**。全 450 条有辅助参考结果，保留 7 条双方均不可判的条目。基准用途为辅助对照，正式质量门禁继续采用已批准的独立人工参考与冻结 V2 判法。

执行 `uv run --offline --locked --no-sync python .catalystkb/lp04/build_auxiliary_reference_450.py` 和同命令加 `--verify`，复核两批冻结题录目录、原回件、标签来源、覆盖和逐字节重建。私有汇总回执 `.catalystkb/lp04/lp04-3d-auxiliary-reference-450-v1-receipt.json` SHA-256 `b9e9404bde247d91452b12a291a095645227d14119f0a89ebe22a5bbac663858`。项目解释器、依赖锁和 Git 基线同上。子 Agent、题录模型和项目运行端 API 调用均为 0。本次已合并参考，待将辅助基准与冻结预测对照。LP-04 状态 `doing`，正式评分及验收待完成。

### A/B 一致条目补充判据复筛准备

2026-12-09 · 按用户要求准备 A/B 最终相关性一致题录的独立复筛。按已登记原 A/B 回件身份、角色绑定及两批分歧清单重新求一致集合，与 450 条辅助基准对账为 388 条，含双方均不可判的 7 条。概率组 344、挑战组 44，与两批共 62 条分歧互斥。两份第三方原声明按原指纹保留，复筛说明采用共同判据及 25 条声明补充的多相、默认热催化、含 Cu 促进组分及评述型 Account 等细节，应用范围为本轮辅助复筛。 [补充判据](../protocol/third_party_supplemental_rules.md) · [执行指令](../protocol/rescreen_execution_prompt.md)

私有 ZIP `.catalystkb/lp04/lp04-rescreen-388-v1.zip` SHA-256 `10c17a650719550731f1e11f5e6d453fb025286044dfb82fa416e4e6c43be0b0`。按盲 ID 排序分 13 批，前 12 批各 30 条，末批 28 条。各批交付冻结题名与摘要、空白 CSV、声明模板及独立绑定。包内公共材料为补充判据、执行指令和批次索引。A/B 及预测结论、样本组和托管映射保存在本地。批次回执 `.catalystkb/lp04/lp04-rescreen-388-v1-receipt.json` SHA-256 `84cc9cac834b02736ab58448b78199b5b68fbbdb5f34a887b8cee51527abdb6b`。

执行 `uv run --offline --locked --no-sync python .catalystkb/lp04/prepare_rescreen_388.py` 和同命令加 `--verify`，ZIP 及回执逐字节重建通过，逐批核对目录与空白回件的 388 个唯一盲 ID，所有批次的合成回件通过原解析入口。解释器、`uv.lock` 与前节相同。子 Agent、模型及运行端 API 调用均为 0。复筛材料交用户分发，尚待回件，辅助基准及质量门禁继续沿原记录管理。

用户明确本轮输出为补充判据下需调整的 A/B 原共同标签。用 `uv run --offline --locked --no-sync python -` 核对两份原回件、辅助基准、ZIP 模板和批次回执后，单独导出 `.catalystkb/lp04/lp04-rescreen-388-v1-ab-original.csv`，SHA-256 `92a14b1b5f44882bd754c83649f705bb60dbe00b1355d6b76c43f9383c070c53`，内含 388 个唯一盲 ID、批次绑定和原共同标签（相关 310、不相关 71、不可判 7）。新判读回件固定后，再用该表汇总保持一致与改判方向，并逐条列出变化及证据。 [两阶段指令](../protocol/rescreen_execution_prompt.md#找出需要调整的原共同标签)

### A/B 一致条目复筛结果对照

2026-12-09 · 收到用户提供的第一阶段封存 ZIP。私有原字节副本 `.catalystkb/lp04/lp04-rescreen-388-v1-phase1.zip` SHA-256 `dfb5a4c84842bf000e4c1d4d965341ed3964ab774e564a13c9f4fd4c4f2cea8f`，封存清单 SHA-256 `2946160cd0a665a3a2080740a4e8d0a46f72546b68ecb45dc12918ad68ffdb55`。封存时间为北京时间 15:06:45。13 份回件及声明、发出的目录和模板、`criteria.md` 指纹均与封存清单一致。三个 `gpt-6.1-terra` / `high` 评阅席按 4、4、5 批分工，来源为 AI。388 个盲 ID、402 个研究部分通过覆盖、绑定、原文引文和结构校验。新判定相关 307、不相关 66、不可判 15，未完成 0。

按盲 ID 与批次绑定对照原共同标签。349 条一致，39 条变化。行是原 A/B 标签，列是封存的新标签。

| 原标签 | 相关 | 不相关 | 不可判 |
| --- | ---: | ---: | ---: |
| 相关 | 294 | 8 | 8 |
| 不相关 | 11 | 54 | 6 |
| 不可判 | 2 | 4 | 1 |

私有 `.catalystkb/lp04/lp04-rescreen-388-v1-phase2/changes.csv` SHA-256 `e8b0d65a0ffbcd387e0d8b67c488eee8b2ddde91f79dcdda568802c5afac3f74`，逐条保存变化方向、封存判据依据及评阅理由。37 条的回件含逐字引文，另 2 条保留题名定位与证据缺口。对照表按封存标签汇合，变化可涉及判据差异与评阅者对证据的不同理解。现有 450 条辅助基准继续作为原版本保留，正式质量门禁按原独立参考要求管理。

执行 `uv run --offline --locked --no-sync python .catalystkb/lp04/compare_rescreen_388.py` 和同命令加 `--verify`。39 条改判、九格矩阵与回执逐字节重建通过。回执 `.catalystkb/lp04/lp04-rescreen-388-v1-phase2/comparison_receipt.json` SHA-256 `eed8bafe86f1fc31cfbad436cff9e22d45614e66b1bbb3988f8f85551c935fe1`。解释器及 `uv.lock` 沿用本阶段记录，本次对照新增子 Agent、题录模型和运行端 API 调用均为 0。

### A/B 一致条目追加排除判据复筛

2026-12-09 · 用户提交 388 条复筛的补充版封存结果及追加判据。判读单位仍为同一研究部分，追加规则如下。

- 题录未说明该部分生成甲醇时排除。
- Cu 仅作为参比或比较基准的部分排除。同篇另有独立满足条件的含 Cu 研究部分时，可据该部分纳入。
- 仅写生物质合成气等且进料组成未说明、题名和摘要无法把 CO₂ 加氢与制甲醇测试归入同一部分，或 CO₂ 只明确用于催化剂活化时排除。
- 同一部分明确由含 Cu 催化体系生成甲醇且符合其余范围时先纳入。催化剂组成未明确含 Cu 时排除。

以上规则已同步到现有 [第三方补充复筛判据](../protocol/third_party_supplemental_rules.md#388-条复筛追加判据)。原盲评包的判据、执行指令与原生成脚本按指纹保存于私有目录 `.catalystkb/lp04/rescreen-v1-frozen/`，供原版重建。

按原题录、13 批模板、盲 ID、批次绑定和封存链重验。补充封存时间为北京时间 15:38:18，封存清单 SHA-256 `7987155d3a1099bd9e1b97bf09d699a39e2a72da1b96e77ee34e0e140381f631`，指向既有第一阶段封存清单。388 条、402 个研究部分全部通过结构和引文定位校验；供对照的评阅来源按声明记录。新标签纳入 296、排除 92，未完成 0。相比首次复筛，11 条相关及 15 条不可判改为排除。相比原 A/B 共同标签，354 条一致、34 条变化，其中相关转不相关 21、不相关转相关 6、不可判转不相关 6、不可判转相关 1。34 条变更的键、标签和回件引文逐条对账通过。

私有目录 `.catalystkb/lp04/lp04-rescreen-388-v1-supplement/` 留存原 ZIP、`changes.csv`、`comparison-summary.md` 和本地 `verification.json`。ZIP SHA-256 `cd7de54446209a61907dda49bfa143a219690e2307a89902c59a30b9deb19222`，`changes.csv` SHA-256 `c536510e59ff9cf5c58bee7be210b46b640f5ae94d808399d522056b8a12125f`，本地复验回执 SHA-256 `8a143f5b5641f6717d59b38d03cca64c3378fea6c95b33e6e58ae9b1f448ceee`。执行 `uv run --offline --locked --no-sync python .catalystkb/lp04/verify_rescreen_supplement_388.py` 及同命令加 `--verify`，文件与统计复验一致。解释器与锁沿用前节，新增子 Agent、题录模型和项目运行端 API 调用均为 0。该版适用于本轮 388 条辅助比较，另外 62 条分歧仍按各自封存版本记录。正式评分沿用冻结协议及既有独立参考要求。
