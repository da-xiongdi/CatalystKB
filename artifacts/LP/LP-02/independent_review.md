# LP-02 独立只读审核

2026-12-04。范围：Scopus 解析、增量登记、K1 历史关联、CLI 和批次 provenance；未进行外部请求，未写实际登记库。审核时工作树为进行中状态，结论仅对应当时文件。

## 发现

- 中：正式写入入口未强制迁移前 K1 基线。`ScopusIntake.register` 的 `expected_k1_sha256` 默认为 `None`，`--expect-k1-sha256` 亦非必填，故 `--apply` 不带基线可提交。LP-02 执行指令第 2 项要求正式写入前校验迁移前基线。建议强制 apply 提供预期基线并回归测试；主 Agent 已收到此项。

## 复核与限制

静态检查显示事务内先计算 K1 快照、迁移和插入、再对比快照及外键；异常通过事务上下文回滚。原始行、处置及规范 DOI 分别保存；同批摘要及 provenance 不一致时拒绝，按批读取使用固存数据和匹配记录。跨批当前查询重新计算冲突，指定批次查询不受后续批次影响。对原始 DOI 包装、大小写和后缀保留的实现与冻结协议一致；形态异常标待确认。同批等价判断依赖所列证据，并非外部 DOI 核验。K1 按同规范 DOI 匹配既有来源修订，匹配是线索而非来源及资产身份合并。

使用项目环境执行 `uv run --locked pytest tests/K1/test_literature_pool.py -q`：2 passed。该合成测试覆盖预览、事务注入回滚、基线不匹配、K1 指纹、幂等、增量冲突和批次重放。此审核未在真实登记库执行写入或独立重算完整真实批次；这些验收证据须由主 Agent 补充。批次查询可重放是当前接口和存储行为，不代表数据库防止拥有文件写权限者直接修改。

## 整改复验

主 Agent 增加 `apply` 缺少 K1 指纹时的前置拒绝。独立以 `ScopusIntake(None).register(Path('missing'), expected_sha256='0'*64, provenance=None, apply=True)` 探测，得到 `ValueError: applying Scopus intake requires the verified K1 registry SHA-256`，发生在读输入和打开登记库之前。错误指纹仍在写事务内与当前快照比较；此前合成测试已覆盖不匹配拒绝。上述中等发现已解决。其余结论与限制不变。

## 正式本地导入后独立只读复核

2026-12-04，使用项目 `uv run --locked python -`，SQLite URI `mode=ro` 打开 `.catalystkb/literature/registry.sqlite3`，直接 SQL 统计并通过只读 DOI 接口核对。2411 行：无 DOI 132、类型排除 101、合格 2178；2175 个唯一候选 DOI，Article 2075、Review 100。三组重复及行号分别为 `10.1039/b105235g` 2144/2213、`10.3866/pku.whxb202007089` 1164/1401、`10.3866/pku.whxb202009101` 1201/1478；六行均保留。第一组 `pending_confirmation / METADATA_CONFLICT`，另两组 `registered`，各 DOI 均返回两条来源。

同一只读连接计算 K1 逻辑指纹 `5fee54f41535bd023bb792e3170da1e5e9079566c994d7a8cc3b7964f3b834c6`，与 `isolated_verification.json` 和 `applied_verification.json` 的记录一致；旧表计数为 revisions 9、observations 9、latest 9、scope_versions 1。`PRAGMA integrity_check` 返回 `ok`，`foreign_key_check` 零项。本次仅查询，未修改登记库。
