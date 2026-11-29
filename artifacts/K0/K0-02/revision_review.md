# K0-02 修订候选复验说明

状态：供独立复验的合成契约候选，未冻结、未验收。旧 proposal 和旧报告保留供审阅；本报告对应 `revision/`。不支持真实科研发布或实际权限验证。

## 工程接入边界

`revision/src/catalystkb/contracts/__init__.py` 提供 `Ref`、`IR`、`Candidate`、`Member`、`Manifest`、`validate_candidate`、`validate_closure`、`design_eligible` 和 `claim_sources_allowed`。工程包应安装同一源码并调用这些 API，不复制校验逻辑；项目正常安装与 CLI 由 K0-03 验证。`validate_closure` 是合成子集结构与数值检查，不是正式发布验证或审核接受。仅支持 `authorized_resolver` 合成资产，metadata/reachable 布尔值是模拟；`synthetic_fixture` 哈希是合成标记，不证明实际原件或许可。正式发布还需可验证来源、权限与人审。

`MEMBER_FILES` 是规划逻辑文件名映射：Source/SourceVersion → `sources.jsonl`，Asset → `assets.jsonl`，Sample/SampleState → `materials.jsonl`，ReactionTest/ConditionPoint → `experiments.jsonl`，MetricDefinition → `metrics.jsonl`，Observation/Derivation → `observations.jsonl`，Claim/ClaimEvidence → `claims.jsonl`，Evidence/FieldEvidence → `evidence.jsonl`，SourceDependency → `provenance.jsonl`。测试 `members.jsonl` 是集中索引，并非工程输出格式；工程应按映射拆分并为每个文件计算哈希、行数及字节数。本子集未实现独立 DerivationInput 关系，使用嵌套 `inputs`；这是与规划关系格式的差异，冻结前须主 Agent 裁定及审查，不能暗示正式跨项目合同已变更。词表测试文件为 `vocab.json`；工程包应放 `vocab/` 并记录实际名称、哈希和版本，尚无正式词表快照。

测试 manifest 包含 `release_id`、`purpose`/`scope`（均 `synthetic_only`）、`generated_at`（合成固定日期 `2026-11-29`）、`contract_version`、`vocabulary_version` 和 `files`（path、sha256、bytes、lines）。这些字段和限制仅用于夹具，不改变正式 manifest 语义。测试显式核对成员文件字节、行数和哈希，工程仍须实现路径安全、全文件覆盖和 manifest 验证。

IR 由工程构造固定 SourceVersion 引用，逐个分配 Evidence ID、Asset 修订和哈希、定位版本及有序物理页片段；候选保存相同 SourceVersion 与证据 ID，`validate_candidate` 检验存在与来源 ID 相同，不校验 IR 资产实际内容或 Asset 的来源归属。实验候选的人工审核与映射至少需形成 Observation、MetricDefinition、ConditionPoint 及其上游关系、Evidence 与 FieldEvidence；知识候选需形成 Claim、ClaimEvidence、Evidence 和来源依赖。候选不能自动视为接受，当前未提供候选到 Member 的自动转换，也不完成真实资产与来源核验。

稳定 ID 应按来源内对象身份分配并跨修订保持；修订 ID 每次内容变更独立分配，引用包含类型、稳定 ID、修订 ID，旧修订可作 dependency_only 被实际引用。同配方/同名不同来源锚点或未知批不自动合并。夹具仅为可重现测试使用 UUIDv5 和合成命名空间，非真实 ID 生成政策；真实身份歧义须人工处置并保留。

## 复验与限制

解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，Pydantic 2.14.4，pytest 9.2.0；锁 SHA256 `aae7fdc95c11a81673fedaedc0d6dfba352384dc1a14fff20af559f9f9e3d517`。命令：

```powershell
$env:PYTHONPATH='artifacts/K0/K0-02/revision/src'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider artifacts/K0/K0-02/revision/tests/K0
```

结果 `9 passed in 0.13s`。所有源码、夹具验证为 UTF-8 无 BOM。覆盖 20% × 50% = 10% 的 Decimal 碳收率，同点、窗口、分母校验及反例；独立计划温度 K 派生与时点拒绝；字段和论断边缺失、转引来源缺失、越界、可再分发模式拒绝、受限资产不可达、真正引用旧修订，以及同名异锚与精确条件匹配。SQLite 查询使用同一已验证夹具。原始独立审核的五项挑战在修订测试中针对对应语义覆盖，仍须独立复验。

条件匹配只支持显式条件文本严格相等，unknown、描述性与不适用均不返回匹配；不支持条件轴、数值范围或 AND/OR。模型未完整表达所有科学字段与字段级时间，未实现多跳所有类型来源依赖、完整单位/基准、来源访问与审核证明、正式分类型包、发布权限和 Cat_AI 联调；不能声称 S6/S7/S8 完整实现。`design_eligible` 不替代完整视图治理。初始报告其他列明的非本次修复缺口仍有效。

| 文件 | SHA256 |
|---|---|
| `revision/src/catalystkb/contracts/__init__.py` | `231f304b208b37170094f0b4ea8c65cb6cfb6f2b52cc290db8f428072d024459` |
| `revision/tests/K0/create_fixtures.py` | `ecb605383563daed356f77f4b79104284cdbcb85effb74b8b093cee2dc70c61f` |
| `revision/tests/K0/test_contracts.py` | `34f5b724595f93e4a324d493ab94468ba48a98c6cc6d50ac07e82ba2eefb1253` |
| `revision/tests/K0/fixtures/manifest.json` | `9536b663251e1f7bad587df2cc389962aec552760c5ea48c14fa9ea91d2370f8` |
| `revision/tests/K0/fixtures/members.jsonl` | `491c3c67f84366fa5189549270765bac1eb9a2de2ca7f71752f4e5d8b4395396` |
| `revision/tests/K0/fixtures/vocab.json` | `d2f16c826d395adc64bb425a5d1b75e2e1ed1330e252933095fcd13252465c57` |
