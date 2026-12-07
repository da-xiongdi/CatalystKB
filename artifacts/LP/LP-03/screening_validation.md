# LP-03 文献相关性筛选离线送验

2026-12-04 · 契约 `lp-screening-1.0`，运行库格式 `1`。以 LP-02 已验收的 DOI、来源批次及题录版本为输入契约，用独立临时登记库中的合成数据跑通。项目运行端 API 调用与真实题录模型筛选均为 0。 [LP-02 验收](../../../docs/decision_log.md#lp-02-用户验收) · [LP-03 授权](../../../docs/decision_log.md#lp-03-离线执行授权)

## 冻结接口

| 接口 | 版本与用途 |
|---|---|
| `ScopusIntake.doi(doi, batch=..., details=True)` → `freeze_doi(record)` | LP-02 只读输入。保留规范化 DOI、批次 SHA-256、逻辑行号、原行内容指纹、题录载荷指纹、原始 Title/Abstract/Document Type/Source title/Year、缺摘要语义和 K1 来源修订映射。普通 DOI 采用 LP-02 指定的主版本，保留其它来源映射。待确认 DOI 冻结所有合格版本。 |
| `judge(version, raw)` → `aggregate(input, results)` | `lp-screening-1.0`。校验输出结构、身份及引文，然后分别判定题录版本及 DOI。保留原建议、理由、不确定项及程序判定。 |
| `run_screening(path, inputs, MockProvider(...), max_attempts=2)` | 本地模拟入口。运行 ID 为规范 JSON 快照的 SHA-256，绑定 DOI 排序后的输入、提示词、输出 schema、契约版本、两份代码指纹、模拟配置与夹具、重试上限及本地权限范围。 |
| `replay_screening(path, run_id)` | 按运行 ID 只读回放固存输入、配置、尝试和已提交结果，复核快照及原始响应指纹。中断运行显示进行中及尝试记录，完整结果在 DOI 对账后一次提交。 |

[输入 JSON Schema](screening_input.schema.json) · [输出 JSON Schema](screening_response.schema.json) · [完整提示词](screening_prompt.txt) · [判定实现](../../../src/catalystkb/screening.py) · [运行与重放](../../../src/catalystkb/screening_run.py)

四个硬维度采用同一研究部分的证据。每个证据回显题录身份和研究部分，指向 Title 或 Abstract 的零基、左闭右开 Unicode 字符区间。引文须与原始切片一致，并包含在该研究部分的范围内，各部分的范围在同字段内互不重叠。强结论需要引文，无法定位的维度记录不确定原因。引文能否支持科学语义及题录是否真实覆盖研究范围，留给 LP-04 独立评价。

纳入要求同一部分四维齐备。自动排除要求有可用摘要、研究范围完整且每个部分都有带证据的硬性排除条件。缺摘要但标题证据充分时可纳入。Review 的 K2 强制 `not_allowed`，Article 的 K2 候选要求在同一合格部分有实测价值证据。题录冲突和未核实 DOI 格式优先保持 DOI 待确认，各合格版本各自保留引文和处置。受类型过滤的来源仅保留映射。

本地运行库存放于独立 SQLite 文件。单个规范路径使用文件锁串行化写入。尝试先登记再调用，响应及通过校验的版本结果在同一事务写入。遗留尝试在续跑时记为中断并计入额度。技术失败与科学处置分开，耗尽重试后仅影响当前版本和运行。已完成运行按同配置复用，修改配置产生新运行，并可按旧 ID 回放历史结果。

## 复验

在 `D:\work\CatalystKB` 用 PowerShell 运行。

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync pytest tests/LP/test_screening.py -q
uv run --offline --locked --no-sync pytest -q
git diff --check
git status --short --branch
Get-FileHash uv.lock,.catalystkb/literature/registry.sqlite3,src/catalystkb/screening.py,src/catalystkb/screening_run.py,artifacts/LP/LP-03/*.schema.json,artifacts/LP/LP-03/screening_prompt.txt
```

| 检查 | 结果 |
|---|---|
| 合成 CSV → LP-02 登记 → 冻结 → 模拟筛选 → 回放 | 22 项通过。覆盖 Unicode 引文、来源/字段/偏移/研究部分错绑、四维拼接与硬性反例、综述 K2、无实测 K2、缺摘要、同 DOI 实质及类型冲突、过滤来源映射、提示词与 schema 固定。 |
| 运行恢复 | 合成响应覆盖非法及重复 JSON 键、provider 异常、有限重试、断点恢复、已接收结果跳过、同配置幂等、配置变更与旧结果回放。 |
| 全量回归 | 112 项通过。 |
| 环境核查 | 锁文件检查通过，项目环境 12 个包与锁一致。 |
| Git 与正式库 | `git diff --check` 通过。以 `16ba48ee45b79eb0dd01c0a15135600b5c4ad440` 为基点，保留既有本地差异。正式登记库 SHA-256 仍为 `56f5a566816087a7fc7510248a2ded831a9714578bda6e0474852887cf24f60f`。 |

| 文件 | SHA-256 |
|---|---|
| `uv.lock` | `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2` |
| `screening.py` | `b4ef6dd69a2e70e47477240b5d91ab312afc5c37f06630c9e973b7b93ac5f921` |
| `screening_run.py` | `2e63b88c9069c450071df6545768117419400faea0deef6eb2d3f3741ef95ed0` |
| `screening_input.schema.json` | `1e242c3908e436856258943a8b6da5a7ce349a9504a093b530ba0f3779539400` |
| `screening_response.schema.json` | `19db8f5bdae6cdec88d233c54bb3daf98e38d0ed000411d2562242d8f444328f` |
| `screening_prompt.txt` | `2c2009ac5ab096e2e5c8d344cd32dc953a3603e47f7a8689bcea1b71785f45ff` |

解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12。定向回归 0.70 秒，全量回归 4.59 秒，以 pytest 输出为准。 [合成测试](../../../tests/LP/test_screening.py)

## 分工与独立审核

| 席位 | 配置 | 任务与文件所有权 |
|---|---|---|
| 主 Agent | 项目记录 Sol High | LP-02 复核与验收登记、LP-03 契约和判定、运行集成及阶段复验。 |
| `/root/screening_runner` | 显式请求 `gpt-6.1-terra` / `high` | 离线运行、SQLite 尝试记录与回放实现。 |
| `/root/screening_tests` | 显式请求 `gpt-6.1-terra` / `high` | 合成测试、筛选反例及运行恢复验证。 |
| `/root/screening_review` | 显式请求 `gpt-6.1-terra` / `high` | 集成代码独立只读审核，审核结论单独记录。 |

子 Agent 新启 3 次，续派独立审核 1 次。从 16:30 登记授权至 16:43 主 Agent 集成复验约 13 分钟（上海时间）。回执未提供后端 Token、缓存命中或席位耗时。

独立审核发现 Windows 长时间锁竞争可能导致等待者退出。整改后用两个本机进程和临时锁文件复验，首进程持锁 12 秒，第二个进程在 12.1 秒成功取得锁。端到端恢复使用合成的 Python 中断，锁级复验与恢复测试各有记录。 [独立审核](independent_review.md)

## 待确认

- LP-04 需单独批准题录处理权限、开发样本及独立评价、真实模型运行条件与质量门禁。LP-05 实际全量筛选需另行批准。两阶段真实论文筛选采用 GPT-6 Luna High，Codex 席位显式请求 `model=gpt-6-luna`、`reasoning_effort=high`。 [模型选型](../../../docs/decision_log.md#lp-论文-ai-筛选模型选型)
- `10.1039/b105235g` 的正确题录归属仍待另获许可的来源核验。正式运行配置、题录快照、相关性质量及正式文献池准入继续依相应阶段验收。 [实施计划](../../../docs/plans/LP_implementation_plan.md)
