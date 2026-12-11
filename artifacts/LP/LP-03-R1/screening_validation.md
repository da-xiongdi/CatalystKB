# LP-03-R1 三维筛选离线送验

2026-12-07 · `lp-screening-2.0` 冻结送验，运行库格式 1。基点为 `01e888c978e5d106008aca1069556bc001aea5f3`。主 Agent 在现有工作树集成，保留原 LP-04 分歧复核记录。 [授权](../../../docs/decision_log.md#lp-03-r1-多-agent-离线执行授权) · [执行 Prompt](../../../docs/plans/LP_03_R1_execution_prompt.md) · [三维协议](../../../docs/literature_screening_protocol_v2.md) · [独立审核](independent_review.md)

## 送验接口

| 入口 | 行为 |
|---|---|
| `freeze_doi(record, contract_version='lp-screening-2.0')` | 复用 LP-02 题录来源及版本、缺失与冲突。相同题录的来源内容 SHA-256 一致，契约输入 SHA-256 按版本计算。 |
| `judge(version, raw)` → `aggregate(input, results)` | 按冻结输入选契约，检查响应、原文和研究部分绑定。同部分 D1–D3 充足时纳入，`SAME_PART_THREE_DIMENSIONS` 记为确定性原因。纯间接法工艺等 D1 反证使用 `NOT_TARGET_REACTION`，关联未决使用 `TARGET_REACTION_UNCLEAR`。原路线原因随四维结果回放。 |
| `run_screening(path, inputs, MockProvider(...), contract_version='lp-screening-2.0')` | 入库与调用前校验输入契约、嵌套题录和身份。新运行快照绑定协议摘要、两个 Schema、Prompt、代码、输入、授权与模拟配置。沿用单写锁和限重试。四维为原入口默认版本。 |
| `replay_screening(path, run_id)` | 只读回放固存的版本、快照、尝试与结果。原实现的中断运行以原冻结代码和环境续跑，原运行 ID 与尝试计数随库保留。 |

[筛选 Prompt](screening_prompt.txt) · [输入 Schema](screening_input.schema.json) · [响应 Schema](screening_response.schema.json)

## 复验结果

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync pytest -q tests/LP/test_screening.py tests/LP/test_screening_v2.py
uv run --offline --locked --no-sync pytest -q
uv run --offline --locked --no-sync python -m catalystkb.lp04_sampling verify --registry .catalystkb/literature/registry.sqlite3 --manifest .catalystkb/lp04/manifest-v2.json
git diff --check
```

- 定向 50 项通过（1.36 秒），其中原四维 22 项、三维新增 28 项。全量 159 项通过（13.65 秒）。首次集成的两个原四维运行测试发现严格元组被 JSON dump 转为列表的问题，换用保留元组的 Python dump 后，上述复验通过。
- 测试覆盖 CO 共生成、微观路径、目标 RWGS、低/零甲醇、未说明路线、理论研究、仅间接法流程、独立反应、Cu/热边界、同部分证据限制和 DOI 冲突。合成夹具为确定性层提供已知 finding，模型识别能力仍需 LP-04 实际评价。K2 实测边界、Review 禁入 K2、V1/V2 错绑写前拒绝、新运行身份、重试恢复和原制品一致性通过。
- 历史复验以 `git show 01e888c:src/catalystkb/screening.py` 和 `git show 01e888c:src/catalystkb/screening_run.py` 提取旧代码。用 `uv run --offline --locked --no-sync python -` 启动合成验证脚本，于临时子解释器将旧模块目录加入 `catalystkb.__path__` 首位。以 `test_screening` 的原合成夹具产生完成库和首次尝试中断库。现版按旧运行 `f5bbb5a611b1b36efcac0e92584e3d321e6f5cb419a465a1adee82ce40f95bff` 回放，两个数据库指纹均保持一致。旧冻结实现续跑仅执行尝试 2，保留首次中断和 `INDIRECT_ROUTE`。续跑快照与原完成快照相同，现版回放结果逐项一致。临时库已由验证脚本清理。
- LP-04 四维抽样清单对正式登记库只读重放，2,175 个 DOI、原 50/400/33 成员与分组指纹一致。登记库 SHA-256 为 `56f5a566816087a7fc7510248a2ded831a9714578bda6e0474852887cf24f60f`。本轮新增真实题录模型调用、运行端 API 及全量筛选均为 0。

解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12。锁与 12 个包核查通过。

| 对象 | SHA-256 |
|---|---|
| 三维协议（UTF-8，LF） | `86f4eef411134fd164982eb494f2b9518a41ce7bcf967600969a6acdfc7f1226` |
| `screening_prompt.txt` | `924b4db522fc7049fa8bc905731b5feb678ab79a5606b32c0c17a77f0b559eca` |
| `screening_input.schema.json` | `93aa9a783ae16f2773bfe84e089afb7a87ba5b0a1bb6a85b37661199f92b4788` |
| `screening_response.schema.json` | `ac15d43b609c93999b3078f614969198c051cfe5d5a06d40c96297c3cd96ac8d` |
| `src/catalystkb/screening.py` | `c23608c7f02c0b1e5c100a3da7ec5478e2097ebba1cbd61d00073d630011c807` |
| `src/catalystkb/screening_run.py` | `571527dab93298bab7537b3e70875793212aac6b29731830bc77d8d3ef757ef8` |
| `tests/LP/test_screening_v2.py` | `ff18e40333456157cf9c8c948c1ad0269a7e638e597766758fae797a32d56867` |
| `uv.lock` | `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2` |

## 多 Agent 执行记录

| 席位 | 配置与职责 |
|---|---|
| 主 Agent | 项目配置 Sol High。负责共享契约、筛选判定、冻结制品、送验和旧版本兼容复验。 |
| `/root/lp03_r1_runner` | `gpt-6.1-terra` / `high`。独占 `screening_run.py`，负责显式版本入口与写前校验。 |
| `/root/lp03_r1_tests` | `gpt-6.1-terra` / `high`。独占 `tests/LP/test_screening_v2.py`，负责三维及兼容回归。 |
| `/root/screening_plan_review` | 复用 `gpt-6.1-terra` / `high` 线程，仅只读独立审核与定向复验。 |

两条新执行线程，复用一条独立审核线程。本轮续派三次，其中测试补测一次、独立审核初审和复验各一次。模型 Token、缓存命中和席位执行耗时未提供，已记录可得定向与全量测试耗时。

## 2026-12-07 补充送验

从工作树已有的 `in_review` 送验恢复，基点及本地 `origin/main` 均为 `01e888c978e5d106008aca1069556bc001aea5f3`。上文保留前次送验的制品和验证记录，本节登记当前复验。现版继续以四维为默认，三维须在 `freeze_doi` 和 `run_screening` 显式选择 `lp-screening-2.0`。运行库格式为 1。三维 Prompt 增补成对判例，覆盖微观 CO 与纯间接法流程、目标催化剂 RWGS 与独立制 CO、具有目标证据与目标关联待定的混合进料。V2 DOI 汇总核对结果内的完整题录身份，旧版结果改用三维摘要作键仍会拒收。无科学响应的技术失败保留原失败语义，LP-02 身份和题录阻断优先保留待确认。

深层合成 JSON 在本机可使预解析抛出 `RecursionError` 并中止批次。运行器执行席先验证了重复预解析的修复方案，随后撤回该临时代码。现版在已有响应解析处将该异常归为无效响应，沿用有限重试，判定阶段自身的同类异常仍会传播。专项复验覆盖次次失败、重试成功和判定异常传播。合成样本的科学 finding 由夹具给定，实测范围为契约、确定性判定和运行链路。模型识别能力由 LP-04 正式评价。

```powershell
git status --short --branch
git rev-parse HEAD origin/main
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync python -c "import sys,sqlite3; print(sys.executable, sys.version, sqlite3.sqlite_version)"
uv run --offline --locked --no-sync pytest -q tests/LP/test_screening.py tests/LP/test_screening_v2.py
uv run --offline --locked --no-sync pytest -q
git diff --check
git diff --exit-code HEAD -- artifacts/LP/LP-03 docs/literature_pool_protocol.md tests/LP/test_screening.py uv.lock
```

- 定向 64 项通过（2.25 秒），含 V1 原回归 22 项、V2 文件 42 项。全量 173 项通过（14.68 秒）。锁和 12 个包一致。解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12，Git 2.45.1.windows.1。Git 差异检查含临时索引中登记的三维新增文件，实际索引无暂存改动。四维协议、冻结件和原测试无差异。
- `test_git_baseline_v1_synthetic_replay_and_resume` 用 `git archive` 提取上述提交的项目代码，并用同一解释器在临时目录生成 V1 完成库和中断库。旧代码续跑仅补第二次尝试，保留首次中断记录、原运行 ID 与 `INDIRECT_ROUTE`。现版回放完成、中断和续跑三份库，SHA-256 前后一致。该项依赖本地 Git 基线对象，本次执行未跳过。
- `test_versioned_runs_retry_replay_and_independence` 复用同一合成 DOI 与模拟配置写入临时同库。用 `uv run --offline --locked --no-sync python -` 调用同夹具复算下表。V1 一次响应，V2 两次响应，V2 同版再次调用复用结果。`test_v2_interrupted_run_resumes_without_repeating_completed` 验证 V2 留存中断和已完成结果，并只执行剩余尝试。
- 本轮真实题录模型、运行端 API 和正式筛选均为 0 次。未访问正式登记库。LP-04 正式批次待用户验收、三维运行配置冻结、独立人工参考安排和实际题录处理条件落实。 [任务台账](../../../docs/tasks.yaml)

| 合成样例 | V1 默认 | V2 显式 |
|---|---|---|
| 来源内容 SHA-256 | `f571a7a323a72df982333ee7fb052d3ad244a5c1fd6f7a72c84762d2d622798c` | `f571a7a323a72df982333ee7fb052d3ad244a5c1fd6f7a72c84762d2d622798c` |
| 契约输入 SHA-256 | `ab04ddbaeb2c456fbcf6818ad187aa3cf69fe5cdc5bb92e4d3c89b2341f59c35` | `e9e3c50d8f0a5ad3920d910403f5faf6c3c33ce4079c6aa3b0635eae3e6c7d1c` |
| 运行 ID | `61210317c61c3367fc209908489112d0c9d4b0b8200a6b856889b1a61eecabfa` | `58d9e6ddf7c3028e2780f8a48522a850b7731939f9acd00826ce7de6608d785e` |

用项目解释器通过 `hashlib.sha256(Path(...).read_bytes())` 核对本机冻结文件。协议同时按 UTF-8 和 LF 校验，Prompt 和两份 Schema 通过冻结件回归。

| 当前冻结对象 | SHA-256 |
|---|---|
| 三维协议 | `86f4eef411134fd164982eb494f2b9518a41ce7bcf967600969a6acdfc7f1226` |
| 三维 Prompt | `99bd82d74a60ace18ece08c74f786c702f81064e05bbaaeb2d8df31bc7fdf53c` |
| 三维输入 Schema | `93aa9a783ae16f2773bfe84e089afb7a87ba5b0a1bb6a85b37661199f92b4788` |
| 三维响应 Schema | `ac15d43b609c93999b3078f614969198c051cfe5d5a06d40c96297c3cd96ac8d` |
| `src/catalystkb/screening.py` | `18a7209c1091ea3efe27650ad988573fef87dc8c27fdad5b4182c07619e8a708` |
| `src/catalystkb/screening_run.py` | `571527dab93298bab7537b3e70875793212aac6b29731830bc77d8d3ef757ef8` |
| `tests/LP/test_screening_v2.py` | `ff59c828eb880fa16ea43bb2c6d61c7cbc4811e5eed50db157e45b61d32466db` |
| `uv.lock` | `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2` |

### 补充送验席位与资源

| 席位 | 配置与文件所有权 | 新启 | 续派 |
|---|---|---:|---:|
| `/root` | 项目配置 Sol High。负责 `screening.py`、协议和制品、集成与台账，归档独立结论。 | — | — |
| `/root/lp03_r1_runner` | 显式 `gpt-6.1-terra` / `high`。独占 `screening_run.py`，核查版本和运行边界，复现深层 JSON 问题并撤回临时预解析。运行器保留原工作树指纹。 | 1 | 2 |
| `/root/lp03_r1_tests` | 显式 `gpt-6.1-terra` / `high`。独占 `tests/LP/test_screening_v2.py`，交付科研边界、错绑、失败恢复和历史回放回归。 | 1 | 2 |
| `/root/lp03_r1_review` | 显式 `gpt-6.1-terra` / `high`。只读初审和同席定向复验。 | 1 | 1 |

子席位新启 3 次、续派 5 次。后端实测模型元数据、输入输出 Token、缓存命中和席位耗时未提供。已记录实测测试时间。独立初审 64 项、同席复验 12 项通过，结论单独归档。 [独立审核](independent_review.md#补充送验独立审核)

## 三维默认入口条件验收复验

2026-12-07 · 用户条件验收 LP-03-R1 并要求后续默认三维 V2。`freeze_doi` 和 `run_screening` 默认选择 `lp-screening-2.0`，显式 `lp-screening-1.0` 保留四维能力。`lp04_sampling` 的历史清单明确绑定 V1，核对旧清单时保留原抽样实现指纹并比较所有重建内容。新生成清单记录当前实现指纹。已完成用户所提默认切换条件。 [用户决定](../../../docs/decision_log.md#lp-03-r1-用户条件验收与默认版本调整)

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync pytest -q tests/LP/test_screening.py tests/LP/test_screening_v2.py tests/LP/test_lp04_sampling.py
uv run --offline --locked --no-sync pytest -q
uv run --offline --locked --no-sync python -m catalystkb.lp04_sampling verify --registry .catalystkb/literature/registry.sqlite3 --manifest .catalystkb/lp04/manifest-v2.json
git diff --check
```

定向 67 项通过（2.37 秒），全量 173 项通过（15.01 秒），锁检查通过。历史清单逐字节重放 SHA-256 `3fc25a1833dbecdda57d0f80ca904ae26f643cfd51902c936dd1302a6bba113e`，2,175 个 DOI 和旧三组指纹一致。合成测试覆盖旧指纹重放和清单篡改拒绝、默认 V2、显式 V1 与历史库回放。独立审核的回归缺口已补齐并由同席复验。真实题录模型和运行端 API 调用 0。解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，uv 0.10.12，锁 SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。

本轮主会话运行模型为 `gpt-6.1-terra`，与项目所列 Sol High 配置不同，推理档位未提供。续派原独立审核席 2 次，新启 0 次。Token、缓存命中和席位耗时未提供。

| 当前文件 | SHA-256 |
|---|---|
| `src/catalystkb/screening.py` | `2a9e3c955e81e7081a361e896ac2bc2950be6e8e5283f652e05fff27823d39f6` |
| `src/catalystkb/screening_run.py` | `943a0545a5bcb22431ac239dbeeb925d04125236b0fb2a75d1925c2c51b9732a` |
| `src/catalystkb/lp04_sampling.py` | `c8239e7030158337087f58c7e47f2a671d81bdb6a22c16696de966eec79c0814` |
| `tests/LP/test_screening.py` | `cbdfd23f697bfc2d60517235d179541cf459d20f32eaaa4f0ddac236de907634` |
| `tests/LP/test_screening_v2.py` | `672808aea0b48e8c635a28cc43b3e9774e813b4ac67892aff583156bd020261e` |
| `tests/LP/test_lp04_sampling.py` | `9ffe7439cd8bec488eb503d43947c8ea2dde8fa763764e5126e748c3c38102de` |
