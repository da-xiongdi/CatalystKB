# K5-02 Cat_AI 本地联合导入验证

2026-12-03 · `done` · 用户验收 Cat_AI 的 `ingest` 实际写入及回读结果。项目 API 调用 0。 [验收](../../../docs/decision_log.md#k5-02-验收与-k5-03-本地验证授权) · [逐条回执](import_receipt.json) · [独立审查](independent_review.md)

## 固定输入与实际接收

| 项目 | 实测 |
|---|---|
| release_id | `0ecb6788-7850-5caa-9c21-354415ea4f80` |
| manifest SHA-256 | `2bd0745a103e54bb28fd186ac57a7a65bfcc8df0d30f7f687757d5df95370f4c` |
| 契约、映射与用途 | `0.2-local`、`catalystkb-local-1`、`m3-a01-a03-local` / `local_exploration` |
| 入库 | 1 个发布、546 个成员，含 51 条当前科研记录和 495 条追溯成员 |
| 消费库 | `D:/work/Cat_AI/artifacts/reports/k5-02-20261203/data/catalystkb-local/releases.sqlite` |
| 逐条回执 SHA-256 | `9202100f457ed719e0af685afffa6a8ab1a3845f4837e78bc47431ac3a8ab64d` |

| 通道 | 包内分布 | 实际接收 | 限本地探索 | 导入排除 | 训练、特征和评价资格排除 |
|---|---|---:|---:|---:|---:|
| K2 量值 | A01 实测 12、预测 12，A03 表征比值 8 | 32 | 32 | 0 | 32 |
| K3 论断 | A01 10、A03 9 | 19 | 19 | 0 | 19 |

资格排除原因统一为 `local_exploration_only`。K2 的实测、预测、表征角色，A03 原报比值、单位、原始条件及未决身份，以及 K3 的适用条件、作者归属和限制随原载荷保存。回执逐条列出来源族、DOI、来源 ID 和修订、来源锚点、成员 ID 和修订、核验摘要引用、上游修订、证据数量、科学限制和用途。消费身份按发布 ID 及 `(record_type, id, revision_id)` 定位。映射保留上下游标识，科研实体归并需后续评审。

## 来源与证据

实际回读 546 个成员并与包内完整 JSONL 封装逐项对照。51 条当前记录均匹配自身来源版本和准确受审修订。沿证据逐条检查 `Evidence → Asset → SourceVersion`，两组记录的证据均回到各自 DOI。消费侧采用固定 manifest 哈希、文件清单与成员结构检查，并校验字段证据、引用闭包、质量摘要和同源证据。原件由 CatalystKB 的本地授权解析器保管。两条消费库中的证据引用经生产侧实际解析，资产指纹和定位与消费库一致。

| 来源与记录 | 证据 ID | 实际复核定位 |
|---|---|---|
| A01 `10.1016/j.jcat.2024.115344` · `A01-r6-c1` | `682d4698-b347-5b5c-9118-4eee1c108c50` | 物理 p11，`#/tables/0`，原生行列 `[6,1]`，页框一致 |
| A03 `10.1021/jacs.4c01077` · `EXT-A03-01` | `b15a4061-2676-58b6-a8c3-75f4ec625215` | 物理 p3，`#/texts/49`，文本跨度 `[40,183]` |

本地探索库位于独立 SQLite 文件。验证用 Cat_AI 研究库导入前后 SHA-256 一致，`status` 的 `import_run`、`staged`、`curated` 计数全部为 0。包内所有文件导入前后 SHA-256 一致。

## 拒绝、回滚与重复导入

| 用例 | 入口实测 | 落盘 |
|---|---|---|
| 临时包 `observations.jsonl` 追加一行 | 退出 1，成员哈希、大小或行数不符 | 新库未创建，已有库内容逐项一致 |
| 临时完好包请求 `--purpose training` | 退出 1，要求 `local_exploration` | 新库未创建，已有库内容逐项一致 |
| 临时包删除 `evidence.jsonl` | 退出 1，缺少发布文件 | 新库未创建，已有库内容逐项一致 |
| 已初始化临时库在插入 10 个成员后触发 SQL 错误 | 退出 1，返回注入的写入错误 | 回滚后 0 个发布、0 个成员，SQLite 完整性与外键检查通过 |
| 同一原包重复导入 | 退出 0，`reused`，新增 0 个成员 | 仍为 1 个发布、546 个成员，内容逐项一致 |
| `--dry-run` | 退出 0，返回验证回执 | 未创建消费库 |

详细参数、退出码、拒绝信息、原包全文件指纹、两条定位样本及计数均见 [逐条回执](import_receipt.json)。

## 命令与版本

```powershell
# D:\work\CatalystKB
$release = 'D:/work/CatalystKB/.catalystkb/k5-01/releases/0ecb6788-7850-5caa-9c21-354415ea4f80'
uv run --locked --offline --no-sync catalystkb release validate $release
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/K5-02/verify_joint_import.py --cat-ai D:/work/Cat_AI --run-dir D:/work/Cat_AI/artifacts/reports/k5-02-20261203 --evidence artifacts/K5/K5-02/import_receipt.json

# D:\work\Cat_AI
$config = 'D:/work/Cat_AI/artifacts/reports/k5-02-20261203/config.yaml'
uv run --locked --offline --no-sync catalyst-ai --config $config ingest --adapter catalystkb-local --input $release --purpose local_exploration
```

验证脚本需要新的 `--run-dir` 和 `--evidence` 路径。最后一条命令在本轮消费库上返回 `reused`。 [验证脚本](verify_joint_import.py)

| 项目 | 实际版本及锁 |
|---|---|
| CatalystKB | `0.1.0`，HEAD `a621123cda80d1e73be5e27379aeb380ea4d5f16` 加已有本地发布实现。`D:/work/CatalystKB/.venv/Scripts/python.exe` 3.12.13。锁 SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。 |
| Cat_AI | `0.1.0`，HEAD `3b18662ee86d0ca0bd4be9569bc707302baf329e` 加本地适配实现。回执源码集合 SHA-256 `6b16f25cf614bb13fb7a6cd8984ba0ae9d56ce29f0b8e195ff239e3806be7cd0`。`D:/work/Cat_AI/.venv/Scripts/python.exe` 3.14.3。锁 SHA-256 `c6b81a44bf67db845febabf3962d908cf2cdfc3a32d3fd654981af5c5915a935`。 |

双方使用 uv 0.10.12，各自执行 `uv lock --check --offline` 通过。CatalystKB 全量回归 `uv run --locked --offline pytest -q` 通过 88 项。Cat_AI 全量回归 `uv run --locked --offline --no-sync python -m pytest -q -p no:cacheprovider` 通过 294 项，有一条 Starlette 弃用告警。Cat_AI 首次直接调用 `pytest -q` 在收集阶段因三个测试无法导入仓库 `scripts` 失败，改用 `python -m pytest` 后完整通过。

联调前 CatalystKB 已有未提交改动，Cat_AI 已跟踪文件无改动，Git 扫描部分历史恢复目录时报告访问拒绝。Cat_AI 工作台用 `catalyst-ai workbench query --category research` 只读核对 26 个研究任务，S8-01A 为 `in_review`，K5-02 按 CatalystKB 台账提交验收，Cat_AI 在输入交接台账登记本次消费。 [Cat_AI 输入交接](../../../../Cat_AI/docs/s8_01a_input_bindings.md#catalystkb-输入)

主 Agent 按项目登记为 Sol High。新启一席 `gpt-6.1-terra` / `high` 独立审查，续派 0 次。联合验证脚本执行 12.62 秒。Agent 总时长、Token 及缓存命中遥测未提供。适配器绑定本次批准的 manifest，用于本地探索。通用生产包适配、K5-03、正式发布和训练用途需各自授权与验证。

## 2026-12-04 本地复验

本轮 `in_review`，提交用户验收。Cat_AI 路径依据本机目录与历史联调记录确定为 `D:\work\Cat_AI`。按既有 `0.2-local` 契约和 `catalystkb-local-1` 映射复用现有入口，使用独立的新库 `D:/work/Cat_AI/artifacts/reports/k5-02-20261204/data/catalystkb-local/releases.sqlite`。批准包为 `0ecb6788-7850-5caa-9c21-354415ea4f80`，manifest SHA-256 为 `2bd0745a103e54bb28fd186ac57a7a65bfcc8df0d30f7f687757d5df95370f4c`。本轮回执 SHA-256 为 `886561cd4215912f4a533bd2be14b2c2bbf6f729aba8c1e9952797b0975ab157`。 [授权与提交](../../../docs/decision_log.md#2026-12-04-k5-01-验收确认与-k5-02-本地复验授权) · [本轮逐条回执](import_receipt_20261204.json)

| 通道 | 实际接收 | 限本地探索 | 导入排除 | 训练、特征及评价资格排除 |
|---|---:|---:|---:|---:|
| K2 量值 | 32（A01 实测 12、预测 12，A03 表征比值 8） | 32 | 0 | 32 |
| K3 论断 | 19（A01 10、A03 9） | 19 | 0 | 19 |

首次实导返回 `imported`。回读 1 个发布及全部 546 个成员，逐项比对原包封装。51 条科研记录的来源 ID、记录 ID、来源及成员修订、核验目标和上游修订与逐条回执一致。证据沿资产回链到各自来源，CatalystKB 实际回查 A01 `A01-r6-c1` 的物理页 11 表格单元 `[6,1]` 与 A03 `EXT-A03-01` 的物理页 3 文本跨度 `[40,183]`，资产 SHA-256 和定位均与消费库一致。51 条资格排除原因均为 `local_exploration_only`，逐条用途及修订回执与历史实测一致。隔离用的 Cat_AI 研究库前后哈希一致，`import_run`、`staged_record`、`curated_record` 均为 0。原包 9 个文件的导入前后指纹一致。 [本轮逐条回执](import_receipt_20261204.json)

| 临时副本或复测 | 结果 | 落盘检查 |
|---|---|---|
| `observations.jsonl` 追加一行 | 退出 1，成员哈希、字节数或行数校验拒收 | 空库未创建，已有库内容逐项一致 |
| 完好副本请求 `training` | 退出 1，入口要求 `local_exploration` | 空库未创建，已有库内容逐项一致 |
| 删除 `evidence.jsonl` | 退出 1，发布文件清单校验拒收 | 空库未创建，已有库内容逐项一致 |
| 临时库插入 10 个成员后触发 SQL 错误 | 退出 1，记录注入故障 | 回滚后 0 个发布、0 个成员，SQLite 完整性和外键检查通过 |
| 重导原包 | 退出 0，`reused`，新增 0 个成员 | 仍为 1 个发布、546 个成员，内容逐项一致 |
| `--dry-run` | 退出 0，`dry_run` | 未创建消费库 |

本轮实际调用如下。后两条由验证脚本分别在对应项目工作目录执行，精确参数、工作目录、退出码和 stderr 见回执的 `verification.commands`。复跑时为 `--run-dir` 与 `--evidence` 指定新的路径。

```powershell
# D:\work\CatalystKB，运行完整联调
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/K5-02/verify_joint_import.py --cat-ai D:/work/Cat_AI --run-dir D:/work/Cat_AI/artifacts/reports/k5-02-20261204 --evidence artifacts/K5/K5-02/import_receipt_20261204.json

# D:\work\CatalystKB，验证只读原包
$release = 'D:/work/CatalystKB/.catalystkb/k5-01/releases/0ecb6788-7850-5caa-9c21-354415ea4f80'
uv run --locked --offline --no-sync catalystkb release validate $release

# D:\work\Cat_AI，实际导入入口
$config = 'D:/work/Cat_AI/artifacts/reports/k5-02-20261204/config.yaml'
uv run --locked --offline --no-sync catalyst-ai --config $config ingest --adapter catalystkb-local --input $release --purpose local_exploration
```

| 项目 | 本轮版本及环境 |
|---|---|
| CatalystKB | `0.1.0`，HEAD `a621123cda80d1e73be5e27379aeb380ea4d5f16` 加已有本地发布实现。`D:/work/CatalystKB/.venv/Scripts/python.exe` 3.12.13。`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。 |
| Cat_AI | `0.1.0`，HEAD `3b18662ee86d0ca0bd4be9569bc707302baf329e` 加已有本地适配。回执源码集合 SHA-256 `6b16f25cf614bb13fb7a6cd8984ba0ae9d56ce29f0b8e195ff239e3806be7cd0`。`D:/work/Cat_AI/.venv/Scripts/python.exe` 3.14.3。`uv.lock` SHA-256 `c6b81a44bf67db845febabf3962d908cf2cdfc3a32d3fd654981af5c5915a935`。 |

双方入口和契约在各自工作区核对。Git 起始状态均有本地改动，Cat_AI 扫描历史恢复目录时有访问拒绝。`catalyst-ai workbench query --category research` 核对 26 个研究任务，S8-01A 为 `in_review`，其输入交接已登记该固定版本。双方 `uv lock --check --offline` 通过，uv 版本为 0.10.12。跨工作区调用时 uv 提示忽略继承的 CatalystKB `VIRTUAL_ENV`，Cat_AI 使用自身环境。本轮执行联合导入及拒收回归，双方全量回归的历史结果见前节。Cat_AI CLI 和适配器的文件哈希与历史独立审查基线一致，本轮无代码改动。 [Cat_AI 输入交接](../../../../Cat_AI/docs/s8_01a_input_bindings.md#catalystkb-输入) · [独立审查基线](independent_review.md)

主 Agent 按项目登记为 Sol High，子 Agent 新启 0 次、续派 0 次，联合验证脚本计时 17.53 秒。Agent 总时长、Token 和缓存命中遥测未提供。项目 API 调用 0。用途限 `m3-a01-a03-local` / `local_exploration`，K5-03、正式发布和训练用途依单独授权。
