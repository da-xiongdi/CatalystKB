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

## M4 正式准入补证送审

2026-12-04 · 首候选本地准入已获用户验收。单独补证授权限两项目本地工作区、既有 A01/A03 范围及项目 API 额度 0。M4 正式门禁送审，建议保持 `pending`。 [本地验收](../../../docs/decision_log.md#m4-首候选本地验收) · [补证授权](../../../docs/decision_log.md#m4-正式准入补证授权)

只读基线为 `0.3-m4-local`，发布 ID `06700027-ddfc-5ada-918f-2c30cfe44e51`，manifest SHA-256 `02db1b2aac8bc22e019aceb28e5e7e41f976e906b026d89430ecf61bb9eca2be`。11 个文件逐项匹配原回执，546 个成员与前版及 Cat_AI 原实导目录的只读回读逐项一致。Cat_AI 以同一入口按原哈希 `dry-run` 复验，51 条逐项回执一致。候选和目录库核验前后未变。草案的正式生产试算和权限缺口作为审议证据交付，已验收本地契约仍适用，现阶段无需改包。 [首候选实导](candidate-20261204-final/import_receipt.json) · [本轮试算和复验](production_admission_trials.json)

### 接收角色、字段与证据路径

| 核对项 | 现有批准与实测 | 对正式门禁的影响 |
|---|---|---|
| 接收身份与用途 | 既有批准覆盖两项目本地联调人员及 `local_exploration`。拟正式角色为经两方批准的 Cat_AI 只读科研查询及证据复核操作人，拟用途限结构化量值和条件化论断查询。 | 缺少批准到具体操作身份的受众及用途记录，正式角色实测阻塞。Cat_AI 现有入口请求 `structured_source_query` 返回退出码 1。该拒收验证的是用途门禁。 |
| 披露字段 | 本地包内可交付已核验的科学投影及限制、来源族和 DOI、精确来源/资产/证据修订、资产哈希、物理页和原生表格/IR/跨度定位、访问核对结果及最小审核链。原件、本机路径和私有核验底稿由 CatalystKB 保管。 | 正式字段白名单及使用限制待按拟接收角色批准。两份正文的登记许可证据涵盖 CC BY 4.0，项目受众、目录和用途按项目批准记录执行。 |
| 授权复核路径 | 已验收路径由获准 CatalystKB 本机操作者使用 K1 资产登记回查，Cat_AI 绑定包内 `access.json` 精确证据和资产哈希。本轮在两本地工作区内实测冻结 IR 与 87 条定位，全部匹配。A01/A03 登记原件在授权工作区之外，本轮原件路径未探测，原件字节与主体 ACL 无本轮实测。 | A01 64、A03 23 条证据缺少面向正式角色的权限与可达回执。`access.json` 历史回执仍支持既有本地用途。待在批准边界内提供精确资产及可用复核路径，按角色重测。 |
| 负例 | 实际 Cat_AI 入口以既有合成不可达证据包复验，退出码 1，实导库与合成库快照一致。试算另覆盖身份缺失或不匹配、定位字段未准、访问拒绝、路径不可达、仅有发送方声明、不同证据修订及原件指纹未核。 | 合成与草案逻辑的拒收或隔离证据已取得。正式角色和实际 ACL 负测待同一正式路径配置后验证。 |

角色依据见 [交换契约](../../../docs/exchange_contract.md#m4-首候选本地验证契约) · [M3 限定验收](../../../docs/decision_log.md#m3-限定验收) · [K1 登记与回查范围](../../../docs/decision_log.md#k1-01-用户验收与-k1-02-本轮范围)。

### 生产规则逐条试算

| 来源 | K2 | K3 | 证据修订 | 正式拟放行 | 正式限制使用 | 正式隔离 | 既有本地限制使用 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A01 | 24 | 10 | 64 | 0 | 0 | 34 | 34 |
| A03 | 8 | 9 | 23 | 0 | 0 | 17 | 17 |
| 合计 | 32 | 19 | 87 | 0 | 0 | 51 | 51 |

从指纹固定的 M3 材料重算冻结投影，核对历史独立原文核验和确定性检查与精确修订的绑定，复用其质量结论。逐条回核字段证据和同源闭包，本轮证据定位以冻结 IR 作确定性复核。历史质量支持覆盖 51/51 条，限其既有用途及科学语义。逐条 `rows` 记录 K2/K3 类型、原用途、核验运行、精确修订、闭包及处置原因。逐条确认闭包内证据与直接引用相等，`evidence` 登记 87 个证据修订及其全部受影响记录、路径核对状态和资产修订。正式规则仍待批准。对全部 51 条，正式角色、披露、用途、访问和同版自动决定缺失，且本轮无法回查登记原件字节，因此正式处置均为隔离。 [生产放行规则](production_admission_policy.md) · [逐条及逐证据结果](production_admission_trials.json)

### 生命周期和回归

只读复用合成基线、更正和撤回包，逐版对照恢复目录的成员与已存 manifest 哈希。恢复目录匹配外部检查点，截断副本指纹失配。反馈、处置和确认回执匹配检查点。已验收的 K5-03 增量日志、失败回滚和历史重放继续提供本地证据。草案试算覆盖同 ID 新修订复验、旧修订与其他发布决定失效、撤回后当前视图隔离、现有授权下的合成历史读取，以及恢复成功但无现行授权仍隔离。新增场景覆盖角色及资产指纹错配、两条必选证据缺一、授权撤销与过期。草案函数对标准化事实试算，正式生命周期的授权、保管责任及运行入口仍待评审。 [合成检查点](candidate-20261204-final/checkpoint.json) · [既有生命周期回执](candidate-20261204-final/candidate_verification.json) · [草案用例](production_admission_trials.json)

本轮 CatalystKB 88 项回归通过（4.41 秒），26 项合成规则试算符合预期。双方源码集合指纹与候选终验一致。本轮在 Cat_AI 原入口运行 3 项定向检查，294 项全量回归引用首候选终验。双方离线锁检查通过。项目 API 调用 0。

```powershell
# D:/work/CatalystKB，复验输出须为新文件
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/M4/verify_production_admission.py --output .catalystkb/m4-production-admission-submission-20261204.json
uv run --locked --offline --no-sync python -m pytest -q -p no:cacheprovider
```

逐条回执保留两项目命令实参、退出码、拒收理由、解释器、锁和源码指纹。CatalystKB 使用 `D:/work/CatalystKB/.venv/Scripts/python.exe`（3.12.13），Git `16ba48ee45b79eb0dd01c0a15135600b5c4ad440` 加补证文件。Cat_AI 使用 `D:/work/Cat_AI/.venv/Scripts/python.exe`（3.14.3），Git `3b18662ee86d0ca0bd4be9569bc707302baf329e` 加已存在的消费适配。最终补证脚本耗时 2.41 秒，回执归档为 `production_admission_trials.json`，SHA-256 `ab5a9905540071d7f91bf32884483e5c37b85835d39011bc060d92ad00c0be59`。 [机器回执](production_admission_trials.json)

主 Agent 按项目登记使用 Sol High。独立只读审核显式请求 `gpt-6.1-terra` / `high`，新启 1 次、续派 1 次。后端模型实测、Token、缓存及 Agent 全程用时未提供。 [独立审核及复审](production_admission_independent_review.md)

### 待审议与未决项

- 确认拟正式接收身份、用途、字段白名单和复核路径，明确原件在批准边界内的提供方式。按该角色逐证据实测可达性和拒绝行为。
- 审议生产策略及历史 M3 证据的用途衔接，冻结正式交换字段和最终自动决定格式。实际完成同版权限及证据接入后，按获准范围判断是否生成独立候选，并以新哈希经 Cat_AI 原入口重验。
- 审议正式生命周期角色、保管方式及检查点的适用范围。正式发布、权限扩大、真实数据更正、训练与评价、K6 执行各待独立授权。

## M4 同账号原件回查结果

2026-12-04 · 用户确认允许现有本机账号只读回查 A01/A03 已登记正文原件并继续 Cat_AI 本地只读验证。两项目运行使用同一个 Windows 用户 SID，回执只保存按发布指纹计算的账号摘要。此次把「接收人」落到已有账号，无需新建账号。 [新增授权](../../../docs/decision_log.md#m4-同账号原件回查授权)

| 核对项 | 本轮结果 |
|---|---|
| 原件和候选 | `catalystkb release candidate validate` 实际打开两份登记原件，校验资产 SHA-256、登记与冻结 IR 绑定、87 个定位并逐字节对照首候选。发布 ID `06700027-ddfc-5ada-918f-2c30cfe44e51`，manifest SHA-256 `02db1b2aac8bc22e019aceb28e5e7e41f976e906b026d89430ecf61bb9eca2be`。 |
| 消费与复核入口 | Cat_AI `ingest --adapter catalystkb-local --purpose local_exploration --dry-run` 通过，51 条逐项回执与原实导一致。从 Cat_AI 回执选取 A01 K2 `A01-r11-c1` 和 A03 K3 `EXT-A03-01`，用同账号在 CatalystKB 的前版快照实际执行 `release query` 和 `release resolve`，两条科学记录及其证据都精确匹配。前版与候选的封装成员逐项相等。全部 87 个位置由同账号候选校验覆盖。Cat_AI 侧验证为导入预检与存档回读，量值和论断查询实测在 CatalystKB 入口运行。 |
| 拒绝行为 | CatalystKB 拒绝未随包的证据 ID。Cat_AI 拒绝已有合成包的不可达证据及原候选的拟正式用途请求，三项各退出 1。无权限的应用拒绝仍采用合成证据，实际文件访问使用现有本机账号。 |
| 逐条试算 | A01 34 条依赖 64 个证据修订，A03 17 条依赖 23 个证据修订。51 条全数通过同账号原件访问与定位检查。正式试算仍隔离 51 条，待批准现有账号为正式接收角色并确认当前访问范围、正式字段及用途、策略和同版自动决定。另存条件试算显示，若以该账号和实测访问范围承担正式角色，访问这一项可以通过。现有本地探索按既有许可继续。 |

沿用原包和既有生命周期回执。源核验和科学结论照历史 M3 记录绑定，本轮验证原件内容指纹、证据定位及访问。原件及本机路径留在登记环境，工作区回执仅记证据引用、定位和指纹。本轮未改包，Cat_AI 消费与合成目录前后回读一致。项目 API 调用 0。 [逐条更新及实际命令](same_account_access_20261204.json)

```powershell
# D:/work/CatalystKB。输出路径需为新文件
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/M4/verify_same_account_access.py --output .catalystkb/m4-same-account-20261204-submission.json
uv run --locked --offline --no-sync python -m pytest -q -p no:cacheprovider
```

最终脚本用时 7.73 秒，回执 SHA-256 `191c03923cf4bfd2710f7d6d2fc3b3c884eb4224ad2640491430ea1d9fc1735a`。两项目 `uv lock --check --offline` 通过。CatalystKB 与 Cat_AI 分别用各自 `.venv` 的 Python 3.12.13 和 3.14.3，依赖锁和源码指纹与上一轮一致。CatalystKB 回归 88 项通过（4.78 秒），Cat_AI 本轮沿用实导和全量回归证据并复跑上述入口。

主 Agent 按项目登记使用 Sol High。独立审核沿用 `gpt-6.1-terra` / `high` 原线程，续派 2 次。席位 Token、缓存命中和 Agent 全程用时未提供。 [独立复审](production_admission_independent_review.md#同账号原件回查复审)

M4 保持 `pending`。下一项审议是在此次已实测的本机账号下，是否按送审规则将 A01/A03 现有字段用于正式只读查询。审议通过后可按批准范围处理正式自动决定与消费回执，再提交 M4 验收。 [规则草案](production_admission_policy.md)

## M4 同账号正式查询实测送验

2026-12-04 · 用户批准按原稿规则在现有 Windows 账号下正式只读查询指定 51 条记录。核对批准策略 SHA-256 `969f1a8909f231d114115edfb05df2936b115692e00c8344fd9e131af64e3a9e`。正式用途已启用，阶段验收提交用户。 [授权记录](../../../docs/decision_log.md#m4-同账号正式只读查询授权) · [交换契约](../../../docs/exchange_contract.md#m4-同账号正式只读查询)

| 核对项 | 实测与适用范围 |
|---|---|
| 正式发布身份 | `0.4-m4-query`，`a2155d97-0774-53c7-89f5-6d5c4f12d011`，manifest SHA-256 `be4483a3c4f3c7cab1aba685db9d1a8ef65881f6e2c960857ebada39e612f2ad`。用途 `structured_source_query`。原 `0.3-m4-local` 只读基线按发布 ID 和哈希引用。新包只装载正式决定及 manifest。 |
| 逐记录自动决定 | A01 34 条、A03 17 条，合计放行 51、限制或隔离 0。每条决定绑定科学及来源修订、历史审核、独立核验及确定性运行、证据集合和批准策略。原 546 个成员和科学修订继续按原哈希读取。 |
| 受众与证据 | 独立回执 SHA-256 `716ca724b249255c12f557f30a3f8fd52c50a948cf002146c29d8b940f422630`，绑定当前 Windows 账号和最终发布。Cat_AI 每次导入或查询均校验获准账号、有效授权配置、包与回执指纹，并在同账号下通过 CatalystKB 校验两份原件和 87 个定位。包和回执可在两项目本地边界内读取，正式库写入 Cat_AI 工作区。 |
| 真实查询与隔离 | 实导 546 个成员后从独立目录只读查询，K2 32 条、K3 19 条，逐项回读对应科学投影、用途、限制和证据。两条精确条件查询命中，改变条件均无结果。导入预检无落盘，同版复导复用，研究库指纹和各表计数保持一致。 |
| 拒绝及恢复 | 权限文件缺失、撤销或账号绑定不符，旧包请求正式用途、正式包请求训练或探索、出包目录越界、正式决定变动、回执改动及恢复目录截断均拒绝。恢复自预存内容检查点的目录通过当前授权和活体原件核验，并成功重放查询。0.3 本地探索入口在同轮通过预检。更正及撤回的版本链证据来自既有合成版本，0.4 的本轮验证范围为正式首快照、只读恢复和授权撤销拒绝。 |

正式包和回执保存在 `.catalystkb/m4-formal-query-20261204`。Cat_AI 使用 `configs/catalystkb-formal-query.json` 固定回执、manifest 和账号，用 `configs/catalystkb-m4-local.yaml` 指向最终隔离目录。`enabled` 设置为 `false` 后以现有正式入口拒绝后续读取。该配置和接收账号供本机获准范围使用。 [Cat_AI 可运行命令](../../../../Cat_AI/docs/api_contracts.md#catalystkb-m4-同账号正式只读查询) · [联合机器回执](formal_query_verification_20261204.json)

```powershell
# D:/work/CatalystKB。构建和复验输出应使用新路径
uv run --locked --offline --no-sync catalystkb release formal-build .catalystkb/m4-formal-query-20261204
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/M4/verify_formal_query.py --output .catalystkb/m4-formal-query-verification-reviewed.json
# 两项目根目录分别执行
uv lock --check --offline
uv run --locked --offline --no-sync python -m pytest -q -p no:cacheprovider
```

正式查询只在已批准账号和 A01/A03 现有范围内启用。项目 API 调用 0。M4 阶段、正式对外发布、真实数据更正、特征、训练、评价和 K6 按各自审批记录执行。 [任务台账](../../../docs/tasks.yaml)

两项目使用各自项目解释器，CatalystKB Python 3.12.13，Cat_AI Python 3.14.3。最终两边分别通过 88 项（4.26 秒）和 294 项（52.59 秒）回归及离线锁校验。Cat_AI 有一条 Starlette 测试客户端弃用警告，新查询适配 Ruff 检查通过。正式 CLI 终验用时 24.19 秒，整合回执 SHA-256 `5788da072fbf221223ae5fab877875e729273d06f8471b801baaf6a542d6cff3`。 [回执](formal_query_verification_20261204.json)

主 Agent 按项目登记使用 Sol High。Cat_AI 执行显式请求 `gpt-6.1-terra` / `high`，新启 1 次、续派 1 次。独立只读审核沿用原 `gpt-6.1-terra` / `high` 线程，本轮续派 3 次。席位 Token、缓存命中和全程时长未提供。 [独立复审](production_admission_independent_review.md#同账号正式查询审核)

## M4 本机只读查询验收

2026-12-04 · 用户按指定范围验收 M4。验收覆盖现有获准 Windows 账号通过 Cat_AI 对 `0.4-m4-query` 中 A01/A03 的 51 条记录进行本机只读查询，其中 K2 32 条、K3 19 条。以本报告的同版实导、逐条查询、拒收和恢复回执为验收证据。 [用户验收记录](../../../docs/decision_log.md#m4-本机只读查询限定验收) · [联合回执](formal_query_verification_20261204.json)
