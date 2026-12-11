# LP-04 本地抽样与评价准备

2026-12-07 · LP-03 `lp-screening-1.0` 已由用户验收。LP-04 获准本地准备，整体 `doing`，质量门禁 `LP_SCREENING_QUALITY` 为 `pending`。 [LP-03 验收](../../../../../docs/decision_log.md#lp-03-用户验收) · [LP-04 授权](../../../../../docs/decision_log.md#lp-04-本地准备授权) · [任务台账](../../../../../docs/tasks.yaml)

## 抽样结果

按预登记的 `lp04-sampling-1.0` 从 LP-02 已验收批次只读建框。2,411 个原始行中，132 行 `NO_DOI`，101 行 `DOCUMENT_TYPE_OUT_OF_SCOPE`，2,178 行合格，形成 2,175 个规范化 DOI。原始行处置及版本依据可回查，三个双版本 DOI 均保留两行来源。 [抽样框、种子、配额与顺序](../../sampling_preregistration.md) · [LP-02 回执](../../../LP-02/import_receipt.json)

| 集合 | DOI | Article | Review | 抽取方式 |
|---|---:|---:|---:|---|
| 开发 | 50 | 40 | 10 | 13 个元数据候选规则按序取足配额 |
| 概率评价 | 400 | 384 | 16 | 开发剔除后的单层无放回抽样，400/2,125 |
| 定向挑战候选 | 33 | 29 | 4 | 概率样本剔除后的定向配额，共 11 类各 3 个 |
| 未抽中 | 1,692 | 1,622 | 70 | 冻结框保留 |

三组两两交集为 0。框内 `registry_pending` 仅 1 个，`abstract_missing` 仅 3 个，均在先行开发抽样进入开发集，挑战配额分别短缺 3 个。挑战短缺按预登记保留。独立评价中的科学边界标记为 `pending_verification`，匹配题录线索只用于分配。合成反例覆盖版本冲突、证据错拼和技术失败。带伪指令摘要的合成夹具复验通过，抽样脚本只按预登记规则处理，输出继续标记待核验，清单保留指纹。真实模型面对伪指令的表现待获准后验证。 [抽样预登记](../../sampling_preregistration.md) · [LP-03 合成反例](../../../../../tests/LP/test_screening.py)

## 本地清单与指纹

唯一送审清单为项目私有 `.catalystkb/lp04/manifest-v2.json`，位于 Git 忽略目录。它保留规范化 DOI、来源行及版本指纹、LP-03 输入指纹、原始缺失语义、冲突及处置、分配规则和顺序。标题、摘要及其它完整原字段由登记库保存。首次清单 `.catalystkb/lp04/manifest.json` 私有留存，SHA-256 为 `2a9a8cc6005513bb046285c980479321730aaeb3e5119d5fff44a1a0ee50af85`。第二版删除首次清单复制的标题及摘要，补全 K1 来源关联和批次指纹。三组成员及顺序逐项一致。

| 对象 | SHA-256 |
|---|---|
| 送审清单文件 | `3fc25a1833dbecdda57d0f80ca904ae26f643cfd51902c936dd1302a6bba113e` |
| LP-02 原始导入批次 | `7c98b8459501cc2424c1556d8fe76486c31c3c9f286a30fd7c1c248fb50acfea` |
| 登记的批次 manifest | `8a1c09ebb789a8569ce9241e63fe47e7ad099f44d17c91366098749a79e25746` |
| 批次全部行内容与处置 | `379c440ec9f59aa911a292554bf1a2ed531a99bcef10e7e92b41c1f08f78bd85` |
| 抽样框及逐 DOI 来源版本 | `9eefcbbc5d05dc6aeff4e9a1601792e94813dc4ca7890dceb1b84ec5a54fad29` |
| 开发序列 | `be9d5a8d3d8aa92fcf38f37a4a6e0c0907842dae659dd271abdf6234fd521da2` |
| 概率评价序列 | `e4e0ac8f6d7082b6a9f254f36be76bd1474c44d7958c9850f62e4dabb9911612` |
| 挑战候选序列 | `86867e88ebcb40104adbff0001b9044af08bfd9c8734b3af5a93e484c7f0b606` |
| 预登记文件 | `f9f5405ce63911785dffd90c79d3fe270eca872ae7629ce5ad20cd59571aa289` |

## 离线复验

在 `D:\work\CatalystKB` 使用 PowerShell。重放对照正式库的同一只读事务快照，重新计算预登记排序并逐字节比对清单。`freeze` 同参数可生成新的本地文件，目标文件须尚不存在。

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync python -m catalystkb.lp04_sampling verify --registry .catalystkb/literature/registry.sqlite3 --manifest .catalystkb/lp04/manifest-v2.json
uv run --offline --locked --no-sync pytest tests/LP/test_lp04_sampling.py tests/LP/test_lp04_evaluation.py -q
uv run --offline --locked --no-sync pytest tests/LP -q
uv run --offline --locked --no-sync pytest -q
git diff --check
```

解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12。uv 锁与环境核查通过，12 个包与锁一致。`uv.lock` 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。工作树基点 `16ba48ee45b79eb0dd01c0a15135600b5c4ad440`，保留已有差异。正式登记库复验前后均为 `56f5a566816087a7fc7510248a2ded831a9714578bda6e0474852887cf24f60f`。

| 检查 | 结果 |
|---|---|
| 正式清单只读重放 | 文件、抽样框和三组序列指纹一致，三处交集为 0 |
| LP-04 合成定向 | 16 项通过，0.18 秒 |
| 文献池离线定向 | 38 项通过，0.70 秒 |
| 全量离线 | 128 项通过，4.81 秒 |
| Git 与文件权限范围 | `git diff --check` 通过，清单位于忽略目录 |

[抽样实现](../../../../../src/catalystkb/lp04_sampling.py) · [评分实现](../../../../../src/catalystkb/lp04_evaluation.py) · [抽样合成测试](../../../../../tests/LP/test_lp04_sampling.py) · [评分合成测试](../../../../../tests/LP/test_lp04_evaluation.py)

### 整改与独立审核

- 初版抽样清单复制了题录内容且省略 K1 匹配。送审版用来源行、摘要缺失状态及 LP-03 载荷指纹替代复制内容，补全 K1 关系与批次全行指纹。合成 SQLite 复验覆盖同 DOI 的合格及被过滤版本、冲突独立版本、库字节不变、清单拒绝覆盖及篡改、源行变更拒绝。
- 初版评分只比对两份输入，可能遗漏双方同时缺失的样本。修订版引入独立成员账，绑定原始字节指纹、逐 DOI 版本及配置，同步缺行和双方同步更改配置均拒绝。科学边界由参考裁定提供，预测独立封存，按边界报告误排和误纳分母并保留零覆盖项目。
- 独立审核重放正式清单并用合成数据挑战失败、参考不可判、边界分母及预测侧参考字段。成员账的来源真实性、遮盲和隔离访问需托管人在实际评阅时独立核验。已获准的题录本身可能显示文献身份，遮盲对象为模型结果和其他参考判断。 [独立审核](independent_review.md)

### 执行记录

主 Agent 按项目记录采用 Sol High，负责预登记、范围登记、集成、整改与复验。`/root/lp04_sampling` 负责抽样和 SQLite 夹具，`/root/lp04_evaluation` 负责评分和盲评草案，`/root/lp04_review` 独立审核。三者均显式请求 `gpt-6.1-terra` / `high`，使用最小上下文交接。启动 3 个线程，分别续派抽样整改、评分整改及审核复验各 1 次。后端 Token、缓存命中和席位耗时均未提供。从预登记写入到主 Agent 最终离线复跑约 14 分钟，按项目文件和会话时钟的观察范围记录。

## 本地准备送审时的范围

拟由独立参考员分别在遮盲条件下判断相关、不相关或证据不可判，独立裁定分歧并在结果揭盲前封存。评分采用 DOI 级最终状态，记录相关召回、可判精确率、保守精确率、保留召回率、未决率、失败率和关键边界处置。概率样本与挑战集分别报告。拟议召回率 ≥95%、精确率 ≥90%，最低分母、置信区间下限判法、参考角色与正式执行条件等待批准。 [盲评与评分口径](../../protocol/blind_evaluation_protocol.md)

评分器验证托管成员账、参考、预测的版本和成员一致性。后续实际盲标识生成、成员账与私有 DOI 清单的一对一映射、隔离访问和封存由获准托管人执行并留证。当前合成验证覆盖评分与输入校验。

本轮实际人工参考采集、真实题录发送给模型、项目运行端 API、实际论文筛选、外部 DOI 核验、LP-05 全量筛选及远程推送均为 0。后续批准真实筛选后，Codex 席位显式请求 `model=gpt-6-luna`、`reasoning_effort=high`，同时冻结输入、提示词、schema、判定实现、模型配置、重试和权限。参考资料范围、评阅责任、门槛、模型端处理许可与预算按批准范围执行。 [模型选型](../../../../../docs/decision_log.md#lp-论文-ai-筛选模型选型)

## 2026-12-07 本地人工盲评交付

本地抽样与评价准备已由用户验收。人工盲评授权和质量判法分别登记。LP-04 整体为 `doing`，质量门禁 `LP_SCREENING_QUALITY` 为 `pending`。概率样本相关召回率和可判精确率分别要求分母 ≥100，双侧 95% Wilson 区间下限分别达到 95% 和 90%。挑战集按获准边界分母单列描述。 [本地准备验收](../../../../../docs/decision_log.md#lp-04-本地准备验收) · [本地人工盲评授权](../../../../../docs/decision_log.md#lp-04-本地人工盲评授权) · [获准质量判法](../../../../../docs/decision_log.md#lp-04-质量判法批准)

### 只读重放与材料

`manifest-v2.json` 与送审文件逐字节一致。首版与送审版三组成员和顺序完全相同。开发 50、概率 400、挑战 33，三处交集为 0。挑战缺摘要和登记待确认各缺 3。登记框中有 3 个双来源行 DOI，其中 1 个在开发集并冻结两套筛选输入，另 2 个未抽中且各保留两条来源证据和一套筛选输入。评阅包内 433 个 DOI 各一条来源版本。合成测试单独核对一 DOI 两版本使用同一盲 ID 并可引用第二版本。登记库及清单 SHA-256 与前表一致。

回收版本 `lp04-human-reference-1.0` 写入私有且被 Git 忽略的目录 `.catalystkb/lp04/blind-v1`。`reviewer-A` 和 `reviewer-B` 各有题录页、独立回收模板和填写规则。盲 ID 用系统随机数生成，按盲 ID 排序。两份独立模板的逐行绑定值包含角色和 DOI 版本摘要。受托人保管的 `custody/manifest.dpapi` 使用 Windows 当前账号 DPAPI 加密，记录 DOI、组别、抽样分配、候选指示、版本指纹及原来源行定位。参考员通过盲 ID 和 V1 等版本编号定位字段。盲裁模板由两份真实回件封存后按争议项生成。

| 相对包路径 | SHA-256 |
|---|---|
| `custody/manifest.dpapi` | `025cde895faee3381dcebeaceda373d6655fa1019dfeea44a133358c46445f6f` |
| 两目录的 `catalogue.html` | `c63b4542423dbbe84cd50d974767a9630f7be3bdd086659545e732526b97efe9` |
| 两目录的 `instructions.md` | `003288520bb8278bf1f12b5a4d91703b1df2720dac57d9d51a11f3f2170c5fe3` |
| `reviewer-A/return.csv` | `540bbd006dc2c854d201c0d47062bc21400f5e53de65bc3396582987a2c34359` |
| `reviewer-B/return.csv` | `0a509025bfb831e8de28e52727870b6f0027cb1488a6656f1b4f5dc155e4dd90` |

### 复验与独立审核

使用原项目 `.venv\Scripts\python.exe`、Python 3.12.13、SQLite 3.50.4、uv 0.10.12。`uv.lock` 使用前表所列冻结指纹。锁和同步离线检查通过。Git 基点为 `16ba48ee45b79eb0dd01c0a15135600b5c4ad440`，保留既有工作树差异。以下命令从仓库根目录执行。`prepare` 已执行一次，新盲 ID 会改变物料，本轮以 `verify` 重放。

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync python -m catalystkb.lp04_sampling verify --registry .catalystkb/literature/registry.sqlite3 --manifest .catalystkb/lp04/manifest-v2.json
uv run --offline --locked --no-sync python -m catalystkb.lp04_blind verify
uv run --offline --locked --no-sync pytest tests/LP/test_lp04_sampling.py tests/LP/test_lp04_evaluation.py tests/LP/test_lp04_blind.py -q
uv run --offline --locked --no-sync pytest tests/LP -q
uv run --offline --locked --no-sync pytest -q
git diff --check
```

定向测试 18 项通过，4.09 秒。LP 套件 40 项通过，5.00 秒。全量离线 130 项通过，9.47 秒。实际包生成及只读回读均核对 433 个盲 ID、两套回收模板、托管清单、批准题录字段和版本。Git 忽略检查通过。

源码 SHA-256 为 `36e9a58ad1a8a9e41c1f0bd9e4b01bf3452c0a76057fdf2835f8e7c3b1640ab6`，合成测试文件为 `8763433c97a62cf1464c03721aa621cdebc00415131e4c9f4da5d5f6366f5bd9`。合成复验覆盖重复回件行、漏项、错绑角色和版本、跨组 DOI、未裁定分歧、原始回件重复导入及篡改。独立审核提出缺失证据和评分绑定问题。复审确认补上明确标签的缺失证据校验、C 对两份原始回件的绑定，并注明一致条目保留两份原始证据和将来绑定评分输入的步骤。 [独立审核](blind_custody_independent_review.md) · [回收实现](../../../../../src/catalystkb/lp04_blind.py)

主 Agent 按项目配置使用 Sol High。上一轮 Terra High 审核线程在当前树不可用，本轮新建 1 个 Terra High 审核线程，启动后发送 2 次阶段交接，独立合成复验 3.95 秒。后端 Token、缓存命中和席位总耗时未提供。

### 待回收与授权

首次交付时人工回件为 0。实际 AI 筛选及质量评价仍待授权和运行配置冻结。首次交付的真实题录模型发送、API、外部 DOI 核验、LP-05 全量筛选及远程推送均为 0。 [托管与回收说明](blind_return_instructions.md)

### 2026-12-07 A、B 回收与对账

托管本地执行席在原角色目录发现两份回件。角色与版本校验通过后按原字节移入 `.catalystkb/lp04/inbox/A.csv` 和 `B.csv`。原始评阅包的六个文件均与冻结指纹一致。两份回件在 11:23:55（UTC+08:00）由 Windows 当前账号 DPAPI 封存，回读确认原件指纹一致。复用 `lp04-human-reference-1.0`、原冻结样本及 `uv.lock`，离线锁和环境检查通过。

| 角色 | 行数 | 原始回件 SHA-256 | 加密封存 SHA-256 |
|---|---:|---|---|
| A | 433 | `c684728b791d938098fdcabae077ebd28015845b06b212f33147f34d261b392b` | `89e6abf69df048daba94111f98c2de4353ac130f602c5848ab474804ea115c77` |
| B | 433 | `ab085c5bd546834bdf2eb831d651b5e97c82466c4ba7d213ec436a6899b40e9c` | `9d1c68d2c263bf1a43f0eda9586e4c2bf11586cb078c32c82dff3a71f83d04af` |

对账得到 182 条标签及边界集合一致，251 条进入盲裁。仅标签分歧 30 条，仅边界分歧 177 条，两者均分歧 44 条。树内私有目录 `.catalystkb/lp04/blind-v1/adjudicator` 已生成，仅含争议条目，模板绑定两份已封存回件。盲裁材料重放指纹一致，模板有 251 行。

| 盲裁材料 | SHA-256 |
|---|---|
| `catalogue.html` | `071360a08373181bc072cafb23ffe7695bc5526e6ec5bf0b54b0136a9174e4c0` |
| `instructions.md` | `003288520bb8278bf1f12b5a4d91703b1df2720dac57d9d51a11f3f2170c5fe3` |
| `return.csv` | `f627a1bb7750104adb27f03abd819e0928c19c560147e438d8fe0cdd97e26aac` |

回收执行说明中的 `verify`、两次 `receive` 和 `adjudicate` 均通过，`adjudicate` 重放通过。Git 忽略及 `git diff --check` 通过。待托管人将盲裁包交给获准的独立盲裁员并记录交接和权限，收到 `C.csv` 后执行 `receive --role C` 及 `finalize`。当前未生成最终参考。LP-04 为 `doing`，质量门禁为 `pending`。 [回收命令](blind_return_instructions.md)

### 2026-12-07 模型盲裁材料复验

本地只读复验采用 `lp04-human-reference-1.0`、Python 3.12.13（`D:\work\CatalystKB\.venv\Scripts\python.exe`）、前表所列 `uv.lock` SHA-256 及工作树基点 `16ba48ee45b79eb0dd01c0a15135600b5c4ad440`。`uv lock --offline --check` 和 `uv sync --offline --locked --check` 均通过。文件核对通过 `uv run --offline --locked --no-sync python -` 执行本地校验。复用 `lp04_blind.verify` 和 `compare` 复验冻结样本、题录版本、角色回件原始字节及其封存，复用 `packet_html` 和 `template` 在内存中重放材料，逐字节比较现有包。程序输出限计数、指纹和诊断。

- A、B 各 433 行，私有回件和 DPAPI 封存回读的原始 SHA-256 均与回收表一致。托管 manifest、冻结样本和盲裁包三份材料 SHA-256 均与前表一致。
- 182 条一致，251 条争议。仅标签、仅边界和两者均分歧分别为 30、177 和 44 条。原表头与争议成员集合、顺序相符，遗漏及重复均为 0。251 个绑定值逐条校验通过，覆盖轮次、角色、题录版本摘要及 A、B 两份回件 SHA-256。
- `uv run --offline --locked --no-sync pytest tests/LP/test_lp04_blind.py -q` 的 2 项合成测试通过。`git check-ignore` 确认目标回件路径位于 Git 忽略范围内。
- 用户指定 `gpt-6-terra` / `high`，且真实题录仅限获准 Luna 席位读取。当前 Codex 的 Terra 标识为 `gpt-6.1-terra`。本轮模型盲裁调用、题录正文进入模型上下文及完成裁定均为 0，实际裁定模型和推理档位待确认。`C-ai.csv` 尚未生成，无回件指纹或裁定证据位置可校验。
- 当前 `receive --role C` 与 `finalize` 只记录 C 角色和裁定处置，缺少模型来源字段。模型回件生成后待支持模型来源的封存流程。A、B 原件保留，C 封存与最终参考均未生成。LP-04 为 `doing`，质量门禁为 `pending`。 [限定授权](../../../../../docs/decision_log.md#lp-04-模型盲裁限定授权)

### 2026-12-07 Luna High 盲裁执行

用户确认席位后再次以同一冻结抽样、题录版本、A/B 回件与封存件指纹逐字节重放三份盲裁材料。A、B 各 433 行，251 条争议及模板绑定通过。项目 `uv.lock` 和环境核查通过，盲评合成测试 2 项通过。

使用 ChatGPT 登录的 Codex CLI `0.174.0-alpha.17`，明确传入 `--model gpt-6-luna` 和 `-c model_reasoning_effort=high`。直连合成探针曾超时，采用本机已启用的代理后，合成请求成功返回，CLI 启动信息显示指定模型及档位。实际盲裁以 `--ephemeral` 会话、标准输入和结构化返回执行，禁用联网检索、Shell 和应用工具。本地封装从盲裁包提取逐条字段位置、版本、两份意见和行序，按批送给 Luna。临时响应在进程内解析，已校验分批记录及执行回执位于 Git 忽略目录 `.catalystkb/lp04/model-adjudication-v1`。工具输出为计数、指纹和诊断。初始 8 行试运行的本地边界枚举类型检查报错，修正后使用合成正反例复验，并重新提交该批。

执行命令为 `uv run --offline --locked --no-sync python .catalystkb/lp04/model-adjudication-v1/adjudicate.py --workers 4`。校验复用 `lp04_blind.parse_return`，逐条读取标签、理由、字段位置和边界枚举，复算 251 个原始绑定并回读输出。 [执行授权](../../../../../docs/decision_log.md#lp-04-模型盲裁限定授权)

回件 `.catalystkb/lp04/inbox/C-ai.csv` 为 UTF-8 CSV，251 条裁定中 `relevant` 152、`irrelevant` 51、`unjudgeable` 48。原表头、行序、盲 ID 及绑定逐条一致，遗漏、重复、错绑和无效证据位置均为 0。236 行登记边界且均有有效证据栏，理由中的定位另见下方回件复核。复验发现 1 行理由引用了同条题录中有效但 `evidence` 漏列的字段，已将该引用补入 `evidence` 并重新通过回读校验。以原批次重放合并时无需模型调用，回件字节一致。

| 对象 | SHA-256 |
|---|---|
| 模型回件 `C-ai.csv` | `a44ccbc35509895f49707890fda813b116d6a17df78268bd7626140b121cd3c3` |
| 私有模型执行回执 `model-adjudication-v1/execution.json` | `6d72399d3475f6926f13345a7c11c992d03cb32630fa7d58088bccf0c33010e3` |
| 补齐证据前的模型回件 | `73fcdac40316354e4c71895387235c388003dc0f6cd022c933b0b8068fa5c009` |

实际 `gpt-6-luna` / `high` 盲裁为 16 个有效批次及 2 次初始试运行调用。有效批次约 482 秒墙钟时间，CLI 报告输入 399,058 Token（缓存命中 53,248），输出 64,469 Token（推理输出 26,712）。两次试运行的用量未汇总。A、B 原件和封存件的 SHA-256 复验一致。现有 `receive --role C` 及 `finalize` 缺少模型来源标识，模型回件和回执待支持模型来源的封存入口。LP-04 保持 `doing`，质量门禁保持 `pending`。

### 2026-12-07 模型回件复核

使用冻结项目环境进行只读复验。调用 `lp04_blind.verify`、`compare`、`template`、`packet_html` 和 `parse_return`，重算原样本与版本、A/B 原件及封存绑定、三份盲裁材料和模型回件的结构及指纹。251 条模型回件结构校验通过。模型执行回执记录 `gpt-6-luna` / `high`，与 16 份保存的有效批次记录一致。以批次记录独立重建补齐字段前后两份 CSV，SHA-256 均与上表一致，最终字节与私有回件一致。模型来源核查基于本地回执及保存批次。项目锁及环境检查通过。执行 `uv run --offline --locked --no-sync pytest tests/LP/test_lp04_blind.py tests/LP/test_lp04_evaluation.py tests/LP/test_lp04_sampling.py -q`，18 项通过。

执行记录原称 236 条带边界的理由均包含题录字段位置。复验确认 236 条均有有效的 `evidence` 字段位置，但仅 194 条的 `reason` 匹配至少一个 `Vn/字段` 格式定位，另 42 条未匹配。已更正报告表述，保留原回件和执行回执字节。该检查只核对引用格式和字段存在性，逐个边界的证据归属及科学支撑仍待复核。`C-ai.csv` 仍为模型回件，支持明确记录模型来源的封存流程待就绪。人工 C 和最终参考封存均未生成。

### 2026-12-07 边界证据复核与模型来源封存

读取已批准的 42 条定位缺口前，以只读方式重放 433 条冻结输入、A/B DPAPI 原件及 251 条争议的三份盲裁材料，核对 16 个已保存模型批次及执行回执。重放匹配原始 `C-ai.csv` 和补齐证据前的版本。A/B 一致 182 条。争议中仅标签、仅边界和两者均分歧分别为 30、177、44 条。236 条模型回件带边界，其中 194 条的原理由含 `Vn/字段` 格式定位。其余 42 条共 87 个原边界标签，与登记范围一致。其余 209 条模型裁定仅全量做结构、绑定、标签与位置检查，边界语义沿用原判断。 [本轮授权](../../../../../docs/decision_log.md#lp-04-边界证据复核与模型来源封存授权)

以 ChatGPT 登录的 Codex CLI `0.174.0-alpha.17` 运行 `gpt-6-luna` / `high`。只发送获准条目的包内题录和 A/B 判断，并附待复核的原边界代码、原相关性标签及填写口径。独立临时目录中运行一次性会话，关闭联网检索、Shell 和应用工具。进程输出捕获在本地，只汇报计数、指纹和诊断。批次结构或定位校验失败时保留已通过结果，重新提交未通过批次，最后把剩余未通过批次拆为单条复核。模型与推理档位的来源为 CLI 显式配置及本地执行记录，未取得独立后端遥测。

使用 `lp04-boundary-review-1.0` 记录逐边界判断。修订 CSV 逐条追加具体边界的 `Vn/字段`，并同步证据栏。移除证据不足的边界时保留原理由与原回件，修订理由附移除原因。相关性疑点独立登记，原标签继续保留。模型封存协议为 `lp04-model-reference-1.0`，以原执行回执的登记指纹固定版本，盲裁说明与 A/B 封存指纹比对。封存逐条标注人工一致或模型裁定，模型裁定另记录该行是否属本轮证据复核。原人工封存入口保留。

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync python .catalystkb/lp04/review_boundary_gaps.py
uv run --offline --locked --no-sync python .catalystkb/lp04/review_boundary_gaps.py --execute
uv run --offline --locked --no-sync python .catalystkb/lp04/review_boundary_gaps.py --execute --single-for-missing
uv run --offline --locked --no-sync pytest tests/LP/test_lp04_blind.py tests/LP/test_lp04_evaluation.py tests/LP/test_lp04_sampling.py -q
uv run --offline --locked --no-sync pytest -q
git diff --check
```

使用 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12，工作树基点 `16ba48ee45b79eb0dd01c0a15135600b5c4ad440`。`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`，锁及 12 个包核查通过。定向 19 项通过，全量离线 131 项通过。Terra `gpt-6.1-terra` / `high` 合成夹具独立审核启动一次、复验续派一次，整改复验通过，合成测试 3 项通过。Agent 的 Token、缓存和耗时遥测未提供。 [封存命令](blind_return_instructions.md) · [独立审核](model_custody_independent_review.md)

#### 复核及封存结果

- 42 条均完成逐边界复核。87 个边界中 70 个有定位和题录支撑，17 个证据不足，涉及 15 条边界集合变更。6 条相关性疑点均包含字段定位，记录于私有复核回执及封存的 `pending_readjudication`，待后续复裁。
- `C-ai-v2.csv` 回读核对 251 条的成员、顺序、盲 ID、绑定、原相关性标签和题录字段位置。`relevant` 152、`irrelevant` 51、`unjudgeable` 48。修订仅发生于 42 条，另 209 条各列一致。对 42 条逐项核对修订理由和 `evidence` 的定位，以及单个边界的保留集合。A/B 原件、加密封存及 16 个原执行批次通过重放核对。登记库 SHA-256 仍为 `56f5a566816087a7fc7510248a2ded831a9714578bda6e0474852887cf24f60f`。
- Windows 当前用户 DPAPI 封存回读通过，433 条由 182 条人工一致和 251 条模型裁定构成。相同输入重放得到同一封存指纹。封存绑定 A/B 原始字节与封存指纹、盲裁材料、两次模型执行的保存批次及回执和两版模型回件。私有路径通过 Git 忽略检查。
- 本轮 Luna High 共 22 次调用，12 个有效批次。已保存有效批次的 14 次调用遥测合计输入 246,912 Token，缓存命中 19,328，输出 16,898，含推理输出 9,162。其余 8 次为未获接收的批次尝试，用量覆盖不完整。最后一轮拆分补跑及回读 98.39 秒，全程累计墙钟时间未单独记录。项目运行端 API 调用 0。

| 对象 | SHA-256 |
|---|---|
| 原始 `inbox/C-ai.csv` | `a44ccbc35509895f49707890fda813b116d6a17df78268bd7626140b121cd3c3` |
| 原始 `model-adjudication-v1/execution.json` | `6d72399d3475f6926f13345a7c11c992d03cb32630fa7d58088bccf0c33010e3` |
| 修订 `inbox/C-ai-v2.csv` | `b3c07590865241aef71b6cd1cb674909d0898a28103d74bb0ac7a429af6e895e` |
| 复核 `boundary-review-v2/review.json` | `7555dae6759f9971e8b765c962b070608825f73dc109679f221f110ea80117e8` |
| 封存 `blind-v1/custody/model-reference.dpapi` | `b97340469655f154a7fed1598a007e94b9349d891e41d464c561da956c739117` |

LP-04 为 `doing`，`LP_SCREENING_QUALITY` 为 `pending`。参考用于主评或敏感性分析待用户确认。相关性疑点待获准后复裁。实际 AI 筛选、项目运行端 API、外部 DOI 核验、LP-05 和远程推送待分别授权。

### 2026-12-07 Terra High 独立盲裁复跑

使用同一份 251 条争议的盲裁包。运行前按冻结样本重放 A/B 封存、题录目录和空模板，核对两份原始回件和三份盲裁材料的指纹。Terra 执行页只接收包内题录、A/B 判断和填写说明。选用 Codex CLI `0.174.0-alpha.17`，经合成探针成功核对 `gpt-6.1-terra` / `high` 调用。真实批次采用独立临时目录的一次性会话，关闭联网检索、Shell 和应用工具。沿用同一判定口径，结构化回件为每个保留边界单独提交位置与理由，经确定性检查后并入 CSV `reason` 和 `evidence`。 [复跑授权](../../../../../docs/decision_log.md#lp-04-terra-high-盲裁复跑授权)

```powershell
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync python .catalystkb/lp04/terra_adjudicate.py --verify-only
uv run --offline --locked --no-sync python .catalystkb/lp04/terra_adjudicate.py --workers 4
uv run --offline --locked --no-sync python .catalystkb/lp04/terra_adjudicate.py --replay
uv run --offline --locked --no-sync pytest tests/LP/test_lp04_blind.py tests/LP/test_lp04_evaluation.py tests/LP/test_lp04_sampling.py -q
uv run --offline --locked --no-sync pytest -q
```

解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。锁与项目环境检查通过。填充边界定位和拒收以空字段支持理论边界的两项合成检查通过。定向 19 项和全量离线 131 项通过。

Terra 裁定 251 条，其中相关 148 条、不相关 35 条、证据不可判 68 条。220 条登记边界，共 436 个标签，逐边界位置均可回查并与 `reason`、`evidence` 一致。缺行、重复、错绑、无效字段位置均为 0。回件成员、顺序、盲 ID 和绑定与盲裁模板一致。17 个批次全部通过，真实盲裁调用 17 次，失败 0 次，墙钟耗时 423.22 秒。CLI 报告输入 400,062 Token，其中缓存命中 142,592，输出 49,676，其中推理输出 3,478。合成探针 1 次，其用量单独未统计。模型与推理档位由 CLI 显式参数及本地回执记录，后端独立遥测未取得。

17 个保存批次离线重放通过，回件字节、回执及模型配置一致。A/B 原件及封存、Luna 回件和修订、原执行回执、现有模型参考封存和登记库均核对原指纹。Terra 回件与 Luna 修订版按同一盲 ID 对账，相关性标签一致 226 条，分歧 25 条，其中概率组 20 条、挑战组 5 条。边界集合一致 132 条，分歧 119 条。交叉计数为两项均一致 116 条、仅边界分歧 110 条、仅相关性分歧 16 条、两项均分歧 9 条。逐行比较两份 CSV 的边界集合后更正原汇总中边界一致及分歧的误计。分歧统计衡量两次盲裁的一致性。

| 私有对象 | SHA-256 |
|---|---|
| `inbox/C-terra.csv` | `1da44f8d173b978aaab442dafd435b09bda4b7fa7d2a52dfd02a1a4da3b4e611` |
| `model-adjudication-terra-v1/execution.json` | `f09927d5222074ac42ca8942ed23936a946f84bcd72987a5c3dfa3e9e2a4a2ab` |
| `model-adjudication-terra-v1/provenance.json` | `ec9a8150d54a1b8b9ed2a1e72cf4f63424218ae24727fc5d87af78e278acf9e4` |

Terra 作为单独的模型裁定回件保存在 Git 忽略目录。评价用途待用户确认。LP-04 为 `doing`，质量门禁为 `pending`，项目运行端 API 与实际筛选调用均为 0。

#### 按最终相关性标签对账

按获准的评分口径，主指标比较 DOI 的最终相关性参考和最终筛选处置，边界标签用于分析误排与误纳。对现有参考回件按最终相关性重算，A/B 在 433 条中一致 359 条、分歧 74 条，其中 400 条概率样本分歧 68 条，33 条挑战样本分歧 6 条。

在 251 条共同盲裁中，Luna 修订版与 Terra 的最终标签一致 226 条、分歧 25 条。其中仅边界分歧 110 条，最终标签及边界均分歧 9 条。最终标签分歧中，3 条从 Luna 的不相关变为 Terra 的相关，另 22 条涉及证据不可判，其中 21 条为 Terra 判证据不可判，1 条为 Luna 判证据不可判。概率组最终标签分歧 20 条，挑战组 5 条。CO 中间体标签分歧 63 条，其中 61 条的最终相关性一致。以上为参考回件之间的对账，真实筛选预测和质量指标待获准运行后产生。

#### 用户摘要回查

2026-12-07 从 A/B 最终相关性分歧条目中选取 5 篇作为人工回查样例。用户看过 A/B 分歧说明后，仅依摘要回查 4 篇，明确判相关 3 篇，另 1 篇给出直接路线判断，余 1 篇未填写。私有补充记录 `.catalystkb/lp04/human-abstract-review-examples-v1.json` 保留逐篇判读及原文意见，SHA-256 `7bd90e255e54aad2927b18a1406f99b688eca994dbf8f0a00c0c5b227e1490bd`。A/B 封存、现有模型参考封存和 Terra 回件指纹复验通过。此次为已知分歧后的人工样例回查。

#### 从摘要回查提炼开发验证场景

按同一研究部分的四项纳入条件，将样例提炼为可在开发集验证的情形。每组检查最终纳入、排除或待确认是否随相关证据改变，并保留触发决定的证据位置。

| 场景 | 开发验证的证据差别 |
|---|---|
| 微观路径与宏观工艺 | 摘要把中间产物写在同一制甲醇反应路径中时，按宏观路线证据判定。题录明确将制取该中间产物与以其为后续进料组织为两个工艺步骤时，按间接路线判定，即使两阶段同置一器。工艺组织说不清时保留待确认。 |
| 富 CO₂ 合成气及混合进料 | 摘要明确研究 CO₂ 在该体系中直接制甲醇时，可为目标反应和路线提供证据。CO₂ 仅见于进料组成、研究结果只陈述 CO 转化且未交代 CO₂ 路径时，保留待确认。 |
| 甲醇与其他产物共存 | 判断论文是否明确研究甲醇生成。甲醇产量或选择性居次的正例仍应正确纳入。反例为仅将甲醇作为背景或偶然检出而未研究其生成，并有充分的范围证据。 |
| 综述与多体系 | 有可定位证据表明综述覆盖一个符合四项条件的体系时，可以纳入相关文献池。跨章节和体系的各条证据分别归属。能够确认主题、体系归属仍不清时，保留待确认。 |

使用与原记录相同的 uv 锁定环境，以 `lp04_blind.compare` 对 74 条 A/B 最终相关性分歧作只读扫描。A/B 原始回件指纹通过复核。合并每条两侧的理由及边界标签，按上述类型的显式关键词和对应边界代码标记核查线索。混合进料 27 条、多体系 24 条、综述 9 条、主次产物 7 条、工艺分段 5 条，五类并集 54 条。另检出铜角色或非铜线索 23 条、热催化边界线索 3 条。类别可重叠，关键词可命中用于否定边界的语句。计数为潜在核查范围，判定实际分歧原因仍需逐条对照观点及题录。场景为开发验证候选，现有参考及筛选版本的指纹和批准状态按已登记记录管理。

#### A/B 最终判断分歧逐条复核

对相关性分歧的 74 条逐条复核。基于冻结盲裁包的题录与 A/B 意见，沿用四项纳入条件并应用人工样例提炼的判据。Codex `gpt-6-luna` / `high` 只接收对应包内材料和判据。模型逐研究部分描述四项证据并引用实际字段。程序按同一部分四项均支持判相关，范围完整且每个部分有硬反证判不相关，其余保留证据不可判。已给出的 3 条完整人工判断优先列示，部分路线观察单独记录。模型结果和理由为补充参考候选。 [授权与范围](../../../../../docs/decision_log.md#lp-04-ab-最终判断复核)

| 样本组 | 有当前建议判断 | 仍需补证或核对 |
|---|---:|---:|
| 概率样本 | 20 | 48 |
| 挑战样本 | 4 | 2 |
| 合计 | 24 | 50 |

24 条中，8 条建议相关（3 条来自用户完整判读，5 条为模型候选），16 条建议不相关（均为模型候选）。模型对 3 条人工明确判相关的记录中有 1 条同判、2 条判证据不可判，均保留人工结论。另 1 条人工路线观察与模型路线反证冲突，单列待核对。50 条待核对记录以甲醇研究对象 16 条、铜角色 13 条、综述或多体系归属 8 条、混合进料 6 条、工艺分段 4 条和热催化 3 条为各条报告的首要问题。

`uv run --offline --locked --no-sync python .catalystkb/lp04/review_ab_outcomes.py` 执行，`--replay` 只读重放 10 个保存批次并复核导出字节。CLI `0.174.0-alpha.17`，11 次调用，1 次失败后拆批恢复，实际墙钟 359.41 秒。CLI 报告输入 201,341 Token，其中缓存命中 8,576，输出 40,230，其中推理输出 12,694。使用 Python 3.12.13 及原登记 uv 锁，合成判定检查 7 项、定向 38 项及全量离线 131 项均通过。A/B DPAPI 封存、Luna 模型封存和 Terra 回件原指纹复验通过。

| 私有文件（`.catalystkb/lp04/ab-outcome-review-v1/`） | SHA-256 |
|---|---|
| `resolvable.csv` · 24 条可给出建议判断 | `5e32853a6fd1088ae658b196ddae74ff7226d0f0577945163ecd0ba31076592c` |
| `outcomes.csv` · 74 条全量复核 | `88a344a52f73f7ba9385331a8dac6f4442894145ccbabe022d7fc11f58077134` |
| `execution.json` · 来源、保存批次与校验回执 | `89973d452c1f6ab3ba8223fd06d8aaf74e0321f6c2dc18dec4a4331600946ca7` |

LP-04 为 `doing`，质量门禁为 `pending`。现有模型参考的评价用途仍待用户确认。
