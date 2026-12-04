# M4 正式发布前本地准入评审

2026-12-03 · 提交用户审阅。K5-01、K5-02、K5-03 均已按各自的本地范围验收，M4 正式门禁建议维持 `pending`。K5-02 已满足固定 `0.2-local` 包的实际联读及本地来源隔离核对。正式候选包仍需冻结双方契约与用途许可，并提交同一候选版本的正式准入回执。K6-01 处于 `planned`，执行授权为 `pending`。本轮范围限 `D:\work\CatalystKB` 与 `D:\work\Cat_AI`，项目 API 额度及实际调用均为 0。 [任务台账](../../../docs/tasks.yaml) · [本轮授权](../../../docs/decision_log.md#k5-03-验收与-m4-本地准入评审授权)

判据采用任务台账中 M4 的三个任务依赖和实际联读硬条件，以及交换契约中的包级、成员级、访问与消费要求。生产逻辑契约仍处草案状态。M3 已批准 A01/A03 限定的本地结构化查询范围。正式候选包的缺口按拟发布内容和批准用途核对。 [交换契约](../../../docs/exchange_contract.md) · [Cat_AI 消费契约](../../../../Cat_AI/docs/api_contracts.md#catalystkb-k5-02-本地探索导入) · [M3 限定验收](../../../docs/decision_log.md#m3-限定验收)

## 逐项准入结论

下列补证步骤供后续授权时采用。固定包及合成试验已覆盖的部分沿用现有回执。

| 门槛 | 结论与实测覆盖 | 证据路径 | 最小补证步骤 |
|---|---|---|---|
| K5 任务依赖 | **满足。** K5-01 本地版本包与查询、K5-02 固定包联合实导、K5-03 合成生命周期及历史只读重放均有用户验收记录。 | [任务台账](../../../docs/tasks.yaml) · [决策日志](../../../docs/decision_log.md#k5-03-验收与-m4-本地准入评审授权) | 本项已闭合。 |
| 发布身份、文件完整性与版本冻结 | **固定包通过，正式版本待补证。** `0.2-local` 包 546 个成员，验证 manifest 及 8 个列入清单的文件。重建复用及内容寻址由 K5-01 实测。本轮回算 K0 和 K5-01 的逐文件指纹，与两轮历史回执一致。 | [K5-01 验证](../K5-01/release_validation.md) · [本轮复验](local_review_verification.json) | 双方审定一个拟发布契约和候选包，固定 `release_id`、manifest 哈希、数据/知识和模式版本、词表及适用的单位/派生规则、前版和变更说明、成员与来源范围。用拟上线入口按清单核验路径、字节、行数、指纹及版本兼容性。 |
| 质量放行与科研语义 | **本地范围通过，生产策略待补证。** 32 条 K2 保留 12 条实测、12 条预测和 8 条表征比值，19 条 K3 保留条件、归属及限制。同一受审修订、字段证据和冻结投影闭包经验证。M3 的科学证据限定于获准锚点和用途。 | [M3 验收](../../K4/M3_acceptance.md#k3-补样与本地查询实测) · [K5-01 质量及异常验证](../K5-01/release_validation.md) · [引用校验](../../../docs/exchange_contract.md#引用校验) | 对首个候选包按记录绑定适用的获准生产策略、独立原文核验和确定性检查，用最小反例分别验证旧决定、错修订、缺核验运行、策略或用途越界及悬空依赖。记录拒收或隔离原因和分母。 |
| 受众权限与证据可达性 | **本机可复核，拟发布受众待补证。** 固定包保存资产指纹及定位，原件留在 CatalystKB。两轮均由 CatalystKB 实际回查 A01 `A01-r6-c1`（物理 p11、原表行列 `[6,1]`）和 A03 `EXT-A03-01`（物理 p3、正文跨度 `[40,183]`），与消费库定位和资产指纹一致。51 条已核对证据链回到各自来源版本。 | [K5-02 逐条回执](../K5-02/import_receipt.json) · [许可与可达性契约](../../../docs/exchange_contract.md#交付与消费) | 固定受众、用途、许可与元数据披露范围。以拟发布的访问角色验证授权复核路径，并用受限或不可达样本验证连带隔离。按拟发布成员确认定位元数据和复核权限均在许可范围内。 |
| Cat_AI 实导、映射与回读 | **固定包实际联读通过，正式候选待补证。** 现有 `catalystkb-local-1` 固定一个 manifest。两轮各实际提交 1 个发布，落盘并回读 546 个成员，其中 K2 32、K3 19、追溯成员 495。51 条科研记录按发布及 `(record_type, id, revision_id)` 与源锚点和核验摘要对应。科学实体归并尚无验证。 | [联调报告](../K5-02/cat_ai_joint_validation.md) · [原始回执](../K5-02/import_receipt.json) · [本轮复验](local_review_verification.json) | 新版消费适配获准后，双方在同一候选 `release_id` 及 manifest 哈希下实际导入并回读。保存双方构建/消费版本、映射版本、成员和排除原因，按候选范围标明精确映射、歧义及未映射。 |
| 来源及消费用途隔离 | **固定包范围通过，正式范围待补证。** A01 为 K2 24、K3 10，A03 为 K2 8、K3 9。51 条当前记录的 `Evidence → Asset → SourceVersion` 回到各自 DOI、无跨源串绑。导入排除 0，51 条的训练、特征、评价资格均排除。独立本地探索 SQLite 与验证用研究库分开，研究库指纹相同，`import_run`、`staged`、`curated` 均为 0。 | [逐条来源及处置](../K5-02/import_receipt.json) · [SQLite 回读摘要](local_review_verification.json) · [使用边界](../../../docs/exchange_contract.md#使用边界与评价独立性) | 冻结候选范围允许/排除清单，至少给出一条同源闭合正例与一条间接越界负例，按来源族、版本/近重复及适用的知识引用或派生闭包复核。训练、特征、评价持续受独立授权和资格约束。 |
| 拒收、原子写入和重复导入 | **固定包通过，正式入口待补证。** 追加观测文件一行、删除证据文件、请求 `training`，三类各在空目录和已有库上返回退出码 1，新增 0。插入 10 个成员后注入 SQL 错误，整笔回滚为 0 发布、0 成员；同包再导入复用、新增 0；dry-run 未建库。 | [失败记录和命令](../K5-02/import_receipt.json) · [本轮复验](local_review_verification.json) | 在新入口复跑坏包、用途、事务回滚及幂等，并用获准的负例清单触达 schema、间接悬空引用及权限校验。记录每项退出码、拒绝原因及落盘前后对比。 |
| 增量更正 | **合成通过，生产同等证据待补。** `k5-03-synthetic-1` 绑定 K0 父发布 ID 和 manifest 哈希。转化率 20%→22%、选择性 50%、派生收率 10%→11%，六个成员保留 ID 并更换修订，含两个字段证据边和一个来源依赖。拒绝父哈希错、缺依赖、派生错值和复用历史修订。 | [试验报告](../K5-03/replay_and_recovery.md) · [完整增量](../K5-03/verification.json) | 对拟发布契约以一个受控样例验证同 ID 新修订、质量重新放行、依赖闭包和旧版可查。可先用符合该契约的合成夹具。真实数据更正另行授权。 |
| 撤回与反馈 | **合成撤回通过，拟发布反馈闭环待补证。** 合成论断和一条论断证据边一起退出当前视图，37→35；只撤论断留悬空边会拒绝。撤回后回读两个历史版本成功，重提过期更正被拒绝。现有证据覆盖 CatalystKB 本地日志。 | [合成撤回回执](../K5-03/verification.json) · [验收与反馈契约](../../../docs/exchange_contract.md#验收与反馈) | 用一个拟发布契约的撤回样例核对当前成员、依赖处置与旧版回读。按双方拟用的交接方式演练一单 `feedback_id`，从发布/修订与字段定位到处置状态和适用的新修订引用，核对消费侧保留的版本及处置记录。 |
| 故障恢复与可信检查点 | **合成通过，拟发布恢复能力待补证。** SQLite 日志插入后故障回滚新增 0，解除故障后重试成功。缺库时按事先记录的撤回版哈希重放被拒绝。用独立目录恢复备份，按指定发布和检查点比对 35 个成员完全一致。本地无外部检查点时可返回较旧有效日志尾部。 | [验证回执](../K5-03/verification.json) · [恢复边界审查](../K5-03/independent_review.md) · [本轮复验](local_review_verification.json) | 对拟发布首版指定检查点、冻结基包和持久备份的保管方式。演练一次库缺失或日志尾部截断，再以外部预存的当前版本及哈希校验恢复后的成员和处置状态。 |
| 历史重放与兼容 | **CatalystKB 旧版重放通过，正式版本及消费者升级待补证。** `release validate` 复验 K0 `0.1` 的 37 个合成成员和 K5-01 `0.2-local` 的 546 个成员，原包逐文件哈希一致。K5-03 可按版本和哈希回读合成基线及更正版。K5-01 重放依赖登记原件、IR 与冻结投影。Cat_AI 已实测固定包重导。 | [K5-03 回执](../K5-03/verification.json) · [Cat_AI 独立审查](../K5-02/independent_review.md) · [本轮包指纹](local_review_verification.json) | 固定版本兼容说明和可重放输入，按旧包对应入口及新包拟用入口验证清单内的历史/当前版本，记录直接读取或显式迁移。验证 Cat_AI 在新版消费适配下能重现历史固定包消费回执或调用保留的旧版入口。 |
| 正式门禁签核 | **待审。** 本地评审材料已提交，M4 正式验收与发布授权分别按实际批准登记。 | [任务台账](../../../docs/tasks.yaml) · [本轮授权](../../../docs/decision_log.md#k5-03-验收与-m4-本地准入评审授权) | 汇集上述同一正式候选版本的最小证据，送用户审阅 M4。正式发布、真实更正、新版消费适配、训练与评价、K6 执行按各自授权推进。 |

## 版本、运行与回执

| 输入或实测版本 | `release_id` | manifest SHA-256 | 成员 |
|---|---|---|---:|
| K0 合成基线 `0.1` | `528f80c4-a645-52c3-a44e-33f80b5e2c19` | `e5b5283bf63d93cce9ed253ec915b7846f77ed291b594da4f08e00600e357322` | 37 |
| K5-01 / K5-02 固定实导 `0.2-local`，`m3-a01-a03-local` / `local_exploration` | `0ecb6788-7850-5caa-9c21-354415ea4f80` | `2bd0745a103e54bb28fd186ac57a7a65bfcc8df0d30f7f687757d5df95370f4c` | 546 |
| 合成更正版 | `a4486d6a-8090-5225-8f16-cf7d88e73dd8` | `1c501982d217583d07739d6ddcd95251a2419ebd70d3e359243e815c9bf7c988` | 37 |
| 合成撤回版及恢复后检查点 | `a5f67daa-0515-5a7c-a03f-c41fbfdb31b7` | `d925370654b0c3001b4f109719e54d5223af64e10fc065d93cad951099a80759` | 35 |

本轮在新目录复用原有验证脚本。以下为实际命令，验证脚本复跑须使用全新的回执路径、消费目录及合成目录名。复验明细保存了新旧回执哈希、两套 Cat_AI 消费库和四套合成日志库位置。对上述库以 SQLite `mode=ro` 比对，`integrity_check` 与 `foreign_key_check` 通过。两套消费库各 546 个成员与固定包逐项一致，四套日志库各两条增量，与回执内容及指纹一致。比对初稿将运行隔离路径造成的配置变化误判为不一致，后按 Cat_AI 实际口径对规范化配置回算哈希，并比较路径以外的配置和源码指纹，全部通过。 [复验摘要](local_review_verification.json) · [本轮实导回执](../../../.catalystkb/m4-review-20261203/k5-02-import-receipt.json) · [本轮生命周期回执](../../../.catalystkb/m4-review-20261203/k5-03-verification.json)

```powershell
# D:\work\CatalystKB
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/K5-02/verify_joint_import.py --cat-ai D:/work/Cat_AI --run-dir D:/work/Cat_AI/artifacts/reports/m4-review-20261203 --evidence .catalystkb/m4-review-20261203/k5-02-import-receipt.json
$reviewScratch = Join-Path (Get-Location) '.catalystkb/m4-review-20261203/scratch'
New-Item -ItemType Directory -Force -Path $reviewScratch | Out-Null
$env:TEMP = $reviewScratch
$env:TMP = $reviewScratch
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/K5-03/verify_replay.py --catalog m4-review-20261203 --evidence .catalystkb/m4-review-20261203/k5-03-verification.json
uv run --locked --offline --no-sync python -X utf8 .catalystkb/m4-review-20261203/compare_receipts.py
# 分别在两个项目根目录运行
uv lock --check --offline
```

| 环境 | 本轮实测 |
|---|---|
| CatalystKB | `0.1.0`，HEAD `a621123cda80d1e73be5e27379aeb380ea4d5f16` 加已有工作树。`D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。生命周期、CLI 与旧包校验器源码哈希与 K5-03 独立审核记录一致。 |
| Cat_AI | `0.1.0`，HEAD `3b18662ee86d0ca0bd4be9569bc707302baf329e` 加已有工作树。`D:/work/Cat_AI/.venv/Scripts/python.exe`，Python 3.14.3，`uv.lock` SHA-256 `c6b81a44bf67db845febabf3962d908cf2cdfc3a32d3fd654981af5c5915a935`。源码集合哈希 `6b16f25cf614bb13fb7a6cd8984ba0ae9d56ce29f0b8e195ff239e3806be7cd0` 与原实导回执一致。 |
| 校验和耗时 | uv 0.10.12、SQLite 3.50.4，双方离线锁校验通过。实导脚本 13.19 秒、合成脚本 10.41 秒，只读比对 0.015 秒。双方 88/294 项完整回归沿用 K5 历史运行证据，本轮执行上述定向复验。 |
| Agent 资源 | 主席位按项目记录为 Sol High，本轮子 Agent 新启与续派均为 0，复用了 K5-02 和 K5-03 独立只读审核。后端模型实测、Token、缓存命中与 Agent 全程用时未提供。 |

## 2026-12-04 首候选本地准入送验

用户已验收 K5-02 本轮本地复验，并单独批准 M4 首候选本地验证。提交用户验收本节的 A01/A03 本地准入证据。正式 M4 门禁为 `pending`，下一阶段 K6-01 的执行授权为 `pending`。项目 API 额度及调用为 0。 [本轮授权](../../../docs/decision_log.md#2026-12-04-k5-02-复验验收与-m4-首候选本地验证授权) · [任务台账](../../../docs/tasks.yaml)

### 候选冻结与消费结果

| 项目 | 冻结与实测结果 |
|---|---|
| 发布身份 | `06700027-ddfc-5ada-918f-2c30cfe44e51`，manifest SHA-256 `02db1b2aac8bc22e019aceb28e5e7e41f976e906b026d89430ecf61bb9eca2be`。独立目录 `.catalystkb/m4-candidate-20261204-v2/package`。重建副本逐文件与候选一致。 |
| 双方契约 | `0.3-m4-local`，消费映射 `catalystkb-local-2`。数据、知识、成员 schema 和词表沿用 `0.2-local` 口径，证据定位为 `k5-local-ir-anchor-0.1`。manifest 固定 10 个清单文件、前版身份及哈希，随包提供 schema、词表、变更和访问核对结果。 |
| 受众与用途 | 两项目获准的本地联调人员，`local_exploration`。原件复核通过持既有权限的 CatalystKB 本地操作者。消费方接收定位、资产哈希及访问核对结果。科学记录全部排除于特征、训练、评价。 |
| 来源与质量规则 | 按精确来源版本仅接收 M3 获准锚点内的 A01 与 A03，保留原报单位和角色、工况、时点、来源及论断限制。沿用 `m3-model-crosscheck-0.1`，要求同一修订的两类核验、闭合的证据与字段边、投影和来源相符、资产原件指纹相符及本机定位可核对。源白名单外成员、引用跨来源及缺少有效访问结果均使候选拒收。 |
| 证据与精确修订 | CatalystKB 用登记原件及 IR 校验 87 条不同证据修订的定位，Cat_AI 对照全部证据修订及其资产哈希。逐项回读 546 个成员封装，和候选及原固定包中的成员一致。51 条科学记录与既有精确修订一一对应。 |
| 结果与隔离 | A01 接收 K2 24、K3 10，A03 接收 K2 8、K3 9。接收 K2 32、K3 19，导入排除 0，仅限本地探索 51。Cat_AI 验证用研究 SQLite 指纹一致，`import_run`、`staged`、`curated` 均为 0。原 K5 固定包通过旧映射重导，K0 合成旧包在 CatalystKB 对应入口重放。K0、K5 和候选的全文件指纹在验证前后一致。 |

逐条回执保留源键、DOI、来源版本、科学成员与核验精确修订、证据数、限制与排除理由。完整命令、失败前后数据库行数、包内文件指纹、双方源码和锁的指纹均在机器回执。 [候选逐条导入回执](candidate-20261204-final/import_receipt.json) · [旧包逐条回执](candidate-20261204-final/legacy_import_receipt.json) · [机器回执](candidate-20261204-final/candidate_verification.json) · [双方契约](../../../docs/exchange_contract.md#m4-首候选本地验证契约)

### 拒收、恢复与反馈

- 真实候选实测在空库与已有库拒收损坏成员、训练用途和评价用途。注入第 10 个成员写入后的失败，回滚至 0 个发布、0 个成员，解除故障后重试成功。相同候选复导新增 0，dry-run 未建库。
- 合成反例覆盖错修订、旧策略、缺核验运行、核验用途不符、非法定位、间接引用白名单外来源、证据跨来源、不可达证据、未挂接依赖、历史同修订内容改动、未声明溯源变更、错误及过期父版和撤回悬空证据。拒收时原目录成员与发布行保持一致。
- 合成基线 `bca8a279-5181-5b70-bd71-097fa1ad861f` 共有 16 个成员。更正版 `77773246-b4ab-5456-b06b-252dfcdd2604` 将量值 20 改为 22，科学记录保留逻辑 ID，固定新修订及其追溯和质量核验。撤回版 `48eab615-7a9e-59e6-9f4f-b7140dbda520` 同步移除论断和独占追溯依赖，保留 10 个成员。三版均通过旧版回读，目录缺失时拒绝续版，截断副本与外部检查点不符，恢复备份后按三版指纹及库内容检查点核对一致。 [基线回执](candidate-20261204-final/synthetic-baseline-receipt.json) · [更正回执](candidate-20261204-final/synthetic-corrected-receipt.json) · [撤回回执](candidate-20261204-final/synthetic-withdrawn-receipt.json) · [外部检查点](candidate-20261204-final/checkpoint.json)
- Cat_AI 从只读合成目录发出含发布、精确修订、字段、证据及建议的反馈，CatalystKB 对照合成原件写出处置回执并绑定更正版。Cat_AI 在新旧快照中核对原修订、新修订和更正字面值，回写确认。恢复后再次确认，回执字节与检查点一致。 [反馈](candidate-20261204-final/feedback.json) · [处置](candidate-20261204-final/disposition.json) · [消费方确认](candidate-20261204-final/feedback-ack.json)
- K5-03 原有 K0 增量日志的派生一致性、事务追加回滚和历史重放证据继续有效。本次候选演练使用父版绑定的不可变完整快照，验证新消费入口接收、保留历史和恢复。 [K5-03 已验收证据](../K5-03/replay_and_recovery.md) · [独立审核与复审](candidate_independent_review.md)

### 未决项与影响

| 未决项 | 影响 |
|---|---|
| 正式受众、可披露证据范围、独立消费账号权限和正式 resolver 尚待审批及实测。 | 本机回查由获准 CatalystKB 操作者完成。Cat_AI 仅核对访问回执与定位，证据可达性结论限本机授权路径。 |
| 正式自动质量策略、扩大来源范围和独立评价隔离规则待批准。 | 当前只支持 M3 获准 A01/A03 锚点、原报字段和条件；推导、跨块实验身份、实体归并和更广来源的许可或科学资格未建立。 |
| 生产更正、撤回和长期保管制度待批准与实演。 | 已覆盖本地合成更正、撤回、历史重放与检查点恢复。真实数据更正和生产发布仍须另行授权。 |

### 命令与环境

```powershell
# D:/work/CatalystKB
uv run --locked --offline --no-sync catalystkb release candidate build .catalystkb/m4-candidate-20261204-v2/package
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/M4/verify_candidate.py --cat-ai D:/work/Cat_AI --run-dir D:/work/Cat_AI/artifacts/reports/m4-candidate-20261204-final --package .catalystkb/m4-candidate-20261204-v2/package --evidence artifacts/K5/M4/candidate-20261204-final
# 分别在两项目根目录
uv run --locked --offline --no-sync python -m pytest -q -p no:cacheprovider
uv lock --check --offline
# D:/work/Cat_AI
uv run --locked --offline --no-sync ruff check src/catalyst_ai/sources/catalystkb_local.py
```

两项目均为 `0.1.0`，uv `0.10.12`。CatalystKB Git 基线 `a621123cda80d1e73be5e27379aeb380ea4d5f16`，使用 `D:/work/CatalystKB/.venv/Scripts/python.exe`（3.12.13），锁 SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。Cat_AI Git 基线 `3b18662ee86d0ca0bd4be9569bc707302baf329e`，使用 `D:/work/Cat_AI/.venv/Scripts/python.exe`（3.14.3），锁 SHA-256 `c6b81a44bf67db845febabf3962d908cf2cdfc3a32d3fd654981af5c5915a935`。两边均在已有修改的工作树上运行，以机器回执中的源码集合指纹为准。 [机器回执](candidate-20261204-final/candidate_verification.json)

终验脚本运行 31.55 秒，记录 53 条子命令和 21 项带前后行数的拒收或回滚检查。两项目离线锁校验通过，全量回归分别为 88 项（4.42 秒）和 294 项（54.11 秒）。Cat_AI 回归保留一条 Starlette 测试客户端弃用警告，定向 Ruff 检查通过。初跑修正了复验脚本的发行包名、回滚库目录初始化和故障夹具生成路径。Cat_AI 初次直接执行 `pytest` 因仓库根目录未进入模块搜索路径而中断收集，改用上述入口后的回归结果计入验收证据。

主 Agent 按项目登记为 Sol High。独立审核显式请求 `gpt-6.1-terra` / `high`，新启 1 次、续派 1 次。Agent 执行时长、后端模型实测、Token 与缓存命中遥测未提供。 [独立审核记录](candidate_independent_review.md)
