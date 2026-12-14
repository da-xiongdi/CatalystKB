# LP-07 文献池工作台验收

2026-12-14 · 用户限定验收现有本地 `literature pool-versions`、`pool-overview`、`pool-query` 工作台。查询结果标记 `local_read_only`，每条结果带 `{version, doi}` 扩展锚点。DOI 详情按快照内容返回来源定位、证据、复核和生产决定。结果页默认 50 条、最多 500 条，支持 offset。

## 实施范围

- 版本列表、指定版本概览与统计。
- DOI、标题子串、年份、文献类型、原始/有效处置、K2/K3 候选（同时指定时按交集）、未决和已复核过滤。
- DOI 详情保留来源、证据及复核字段；普通列表投影仅包含题录、处置和资格。
- 查询严格使用 `LiteratureRegistry` 和 `lp_pool_snapshot` 只读接口，不增加同步、筛选或复核行为。

## 已执行检查

命令：`uv run --offline --locked --no-sync pytest -q tests/LP/test_lp_pool_workbench.py`

5 项通过（0.09 秒）。使用项目 uv 锁定环境。固定夹具覆盖版本概览、组合查询、K2/K3 交集、题录隐私投影、DOI 证据定位、已复核及未决查询和分页边界。

## 同版集成验收证据

通过 `pool-versions`、`pool-overview`、`pool-query` 实际入口核验。V1.0 manifest SHA-256 与隔离重建及 LP-06 同版，详细回执留存本地。

- 分页对账全部 2,175 条，逐条比对题录和原始、有效处置。DOI、题名、年份、类型和处置组合检索通过。逐条结果带有后续子池使用的版本与 DOI。
- K2 命中 1,329 篇、K3 命中 1,384 篇、交集 1,144 篇，K2 综述为零。38 篇隔离记录的任一候选命中为零。题录冲突详情可回查两条来源、两个题录指纹及阻断原因。
- 39 篇已复核记录可筛选，DOI 详情可读复核、原证据和生效决定。普通列表保留查询所需字段，测试核对摘要和复核原件的可见边界。
- 隔离副本切换 V1.0 与测试版本 1.1 通过。未知版本和超限分页拒绝。正式登记库在读取前后逐字节一致，K1 与 LP-02 原记录核对通过。

正常查询示例均在项目根目录执行。

```powershell
uv run --offline --locked --no-sync catalystkb literature pool-versions
uv run --offline --locked --no-sync catalystkb literature pool-overview --version 1.0
uv run --offline --locked --no-sync catalystkb literature pool-query --version 1.0 --document-type Article --k2
uv run --offline --locked --no-sync catalystkb literature pool-query --version 1.0 --unresolved
uv run --offline --locked --no-sync catalystkb literature pool-query --version 1.0 --reviewed
```

LP-07 实施席受线程限额未能接续复验，主控完成实际库同版联调，独立审核席完成实际库只读核验。历史切换验证使用隔离副本，验收限定本地工作台。 [LP-06 冻结报告](../LP-06/snapshot_acceptance.md) · [独立审核摘要](../LP-06/independent_review.md) · [正式验收授权](../../../docs/decision_log.md#第一阶段正式验收与归档授权)
