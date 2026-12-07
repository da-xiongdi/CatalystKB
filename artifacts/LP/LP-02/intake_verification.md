# LP-02 本地文献池导入送验

2026-12-04 16:19:09（上海时间），主 Agent 将冻结 Scopus CSV 导入现有 `.catalystkb/literature/registry.sqlite3`。任务状态为 `in_review`。批次键为原始字节 SHA-256 `7c98b8459501cc2424c1556d8fe76486c31c3c9f286a30fd7c1c248fb50acfea`，采用协议 `lp-intake-1.0`，SQLite 登记库版本由 0 增至 1。批次登记、原始行、候选 DOI 和来源关联在同一个 `BEGIN IMMEDIATE` 事务提交。检索式、2026-12-04 检索日期和无额外过滤条件来自 LP-01 补登，导出时间仍无已确认值。 [导入回执](import_receipt.json) · [批次来源依据](scopus_provenance.json)

## 对账

| 项目 | LP-01 基线 | 正式库回读 |
|---|---:|---:|
| 原始 CSV 记录 | 2,411 | 2,411 |
| 无 DOI，`NO_DOI` | 132 | 132 |
| DOI 非空、类型排除，`DOCUMENT_TYPE_OUT_OF_SCOPE` | 101 | 101 |
| 合格题录与 DOI 来源映射 | 2,178 | 2,178 |
| 唯一 DOI | 2,175 | 2,175 |
| Article DOI | 2,075 | 2,075 |
| Review DOI | 100 | 100 |
| 合格题录中 DOI 形态异常 | 0 | 0 |

逐行比对 2,411 条数据库记录与 CSV 中的所有原字段值，匹配 2,411 条。DOI 缺失优先于类型排除。CSV 为 UTF-8 BOM，7,941,783 字节。三组 DOI 都各保留两条来源，行号按 CSV 逻辑记录从 1 起算。 [冻结基线复算](preflight_baseline.json) · [正式回读](applied_verification.json)

| DOI | 来源行号 | 当前处置 |
|---|---|---|
| `10.1039/b105235g` | 2144、2213 | 一个 DOI，`pending_confirmation`，原因 `METADATA_CONFLICT`，主题录为空 |
| `10.3866/pku.whxb202007089` | 1164、1401 | 优先回查英文题录 1164 |
| `10.3866/pku.whxb202009101` | 1201、1478 | 作者、年份、文章编号和摘要一致，两条来源语种均为 Chinese，按行号选 1201 |

后两组的主版本选择只适用于此批次，依据及行号随批次固存。新增批次出现题录或 Article/Review 差异时，跨批视图保留旧记录并标待确认。按批次回查可以重放原处置。 [等价组依据](scopus_provenance.json) · [回归](../../../tests/K1/test_literature_pool.py)

## 写入验证与 K1 回查

- 正式导入前校验 CSV 原始字节，并核对登记库原文件 SHA-256 `87d48a6368abbcac7dc3de4b0c27e093f16e439e6aab9a21e6823bf5996757a9`。隔离库使用 SQLite backup 从该登记库复制。预览及迁移后注入失败均保持隔离库原字节和版本 0。正常应用后为版本 1，同批再应用维持文件字节、批次和回执。不同批次增量、类型冲突以及原批重放由合成夹具覆盖。 [隔离库实测](isolated_verification.json)
- 正式库回读 SHA-256 为 `56f5a566816087a7fc7510248a2ded831a9714578bda6e0474852887cf24f60f`。`integrity_check` 返回 `ok`，`foreign_key_check` 返回 0 项。K1 原表逻辑指纹前后均为 `5fee54f41535bd023bb792e3170da1e5e9079566c994d7a8cc3b7964f3b834c6`。9 条修订 ID 均查得，9 条观察、5 个获准资产可读取，5 项历史资产修订经旧入口回查及验证字节指纹。 [正式回读](applied_verification.json)
- 4 个 K1 来源 DOI 中 3 个与本批合格行相同，已按规范化 DOI 关联原 `SourceVersion` 修订。匹配只记录来源线索。正文、SI 和许可继续绑定 K1 原有独立修订。 [导入回执](import_receipt.json)
- 独立审核发现正式入口可省略 K1 基线参数。已整改为正式写入必填，并由原审核人复验。缺失指纹在读输入和连接库前拒绝，错误指纹在写入事务内拒绝。审核人随后只读复核正式库分母、重复组、冲突和 K1 逻辑指纹。 [独立审核](independent_review.md)

## 复验命令与版本

在项目根目录以 PowerShell 运行。隔离实测命令使用正式导入前的版本 0 基线库。正式库应用后，使用 `applied` 模式只读复核。

```powershell
uv run --offline --locked --no-sync python artifacts/LP/LP-01/verify_scopus.py
uv run --offline --locked --no-sync python artifacts/LP/LP-02/verify_intake.py isolated --output artifacts/LP/LP-02/isolated_verification.json
uv run --offline --locked --no-sync pytest -q
$lp = Get-Content -Raw -Encoding UTF8 artifacts/LP/LP-02/preflight_baseline.json | ConvertFrom-Json
$verified = Get-Content -Raw -Encoding UTF8 artifacts/LP/LP-02/isolated_verification.json | ConvertFrom-Json
uv run --offline --locked --no-sync catalystkb literature scopus-intake $lp.csv_recomputed.input_path --sha256 $lp.csv_recomputed.input_sha256 --provenance artifacts/LP/LP-02/scopus_provenance.json --expect-k1-sha256 $verified.registry_legacy_snapshot.sha256 --apply
uv run --offline --locked --no-sync python artifacts/LP/LP-02/verify_intake.py applied --output artifacts/LP/LP-02/applied_verification.json
uv run --offline --locked --no-sync catalystkb literature scopus-doi 10.1039/b105235g --batch $lp.csv_recomputed.input_sha256
```

全量离线回归 **90 passed**（4.80 秒），`git diff --check` 通过。执行解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12，`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。代码为 Git `16ba48ee45b79eb0dd01c0a15135600b5c4ad440` 上的本地工作树差异，启动前已有其他任务差异。LP 导入模块 SHA-256 为 `7eea2f68539d07d2c7b93f484a916dc65580c01e156b1cc946b3d760c5aaab5b`，CSV 模块为 `dccc259339a8b34b95150c8c6825ce6b60de35942d767e83b7e445b40b94d9ed`。

## 分工和待确认项

| 席位 | 配置 | 工作 |
|---|---|---|
| 主 Agent | 项目记录 Sol High | 共享契约与 CLI 集成、隔离复验、单写者导入、正式回读和送验 |
| `/root/csv` | `gpt-6.1-terra` / `high` | CSV 解析，一个续派编写合成回归 |
| `/root/baseline` | `gpt-6.1-terra` / `high` | LP-01 全字段复算与正式库只读预检 |
| `/root/review` | `gpt-6.1-terra` / `high` | 独立只读审核、整改复验，一个续派复核正式库 |

子 Agent 新启 3 次、续派 2 次。后端 Token、缓存命中及席位耗时未提供。从首次记录的本机时间 16:08:53 至正式导入 16:19:09 约 10 分钟。

`10.1039/b105235g` 正确题录归属待后续授权核验。本轮项目运行端 API 调用为 0。AI 筛选、外部 DOI 核验、全文获取、题录外传和科研发布资格变更均按各自授权另行办理。LP-02 由用户验收。
