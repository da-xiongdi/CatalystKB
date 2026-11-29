# K0-02 契约候选与审核记录

状态：候选快照，待独立审核与主 Agent 处置；未冻结、未声明任务 done。全部输入是合成测试数据，不构成真实科研接受、正式发布或 Cat_AI 联调。受支持类型是 P0 纵向子集，并非完整生产契约。

## API 与使用

`proposal/src/catalystkb/contracts/__init__.py` 导出 Pydantic 模型 `Ref`, `Quantity`, `Fragment`, `IREvidence`, `IR`, `Candidate`, `Member`, `Manifest` 及其载荷模型。`Ref` 用类型、UUID ID、UUID 修订构成固定三元组；`Member` 根据 `record_type` 验证受支持载荷，拒绝未知字段和类型。`validate_candidate(ir, candidate)` 绑定来源修订和 IR 证据 ID；一个证据可包含多个物理页片段。`validate_closure(members)` 从验证后载荷递归提取引用，拒绝缺失修订、多 current、资产哈希不一致、受限资产元数据无权或不可达。`design_eligible(members, observation_ref, allowed_sources, cutoff)` 为合成子集执行保守资格检查：派生输入引用与字段路径、窗口、时点、来源证据、间接来源和日期；未知或测后输入拒绝。它不计算衍生数值，不代表完整科研发布或训练资格检查。可运行的 JSONL/manifest/词表在 `proposal/tests/K0/fixtures/`，生成器只生成确定性合成值。

支持的关系为 Source → SourceVersion → Asset → Evidence；Sample → SampleState → ReactionTest → ConditionPoint；MetricDefinition、Observation、Derivation 与固定输入；Claim、ClaimEvidence、FieldEvidence 和 SourceDependency。`field_availability` 分别标记计划与实测温度，缺标记为不可用；未知批保留缺失原因。Claim 的条件状态、上下文、陈述性质及支持/反对证据分开存储，未知条件不视为自动成立。

## 验证与指纹

2026-11-29，解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13、Pydantic 2.14.4、pytest 9.2.0、SQLite 3.50.4。`uv.lock` SHA256 `aae7fdc95c11a81673fedaedc0d6dfba352384dc1a14fff20af559f9f9e3d517`；依赖变动后须重新核对。PowerShell：

```powershell
$env:PYTHONPATH='artifacts/K0/K0-02/proposal/src'
.\.venv\Scripts\python.exe -m pytest -q artifacts/K0/K0-02/proposal/tests/K0
```

结果 `6 passed in 0.10s`。SQLite 查询直接导入经 `Member` 验证的同一 JSONL：同配方两批及未知批、同工况多指标、无分母 STY、未知条件的支持反对、测后阶段。其他测试核对零与缺失/范围/检测限、跨页 SI、错误来源类型与候选定位、修订缺失/历史、授权可达与不可达、间接来源、日期截止、字段可得性、派生循环/缺失输入/窗口。

| 文件 | SHA256 |
|---|---|
| `proposal/src/catalystkb/contracts/__init__.py` | `08c41e8ddeeb8b742969011a7689fb8a36b2154063244025dce08c0f0d1b3f31` |
| `proposal/tests/K0/create_fixtures.py` | `58d57c300683051a09b139dead8174083d65970bf92ea44a9c807813ba40eb15` |
| `proposal/tests/K0/test_contracts.py` | `fec92bce8f68d0c1c424126419466d63bb730ba38c73b6b329109b335e735c29` |
| `proposal/tests/K0/fixtures/manifest.json` | `16daf377cdc4fa6f3bda5da1bbbb505547206f3c84694b2c3d691df840cedf59` |
| `proposal/tests/K0/fixtures/members.jsonl` | `df57b691fc780e31892875ff759093cc44f850af52a3eb7a847405b2e96fb410` |
| `proposal/tests/K0/fixtures/vocab.json` | `d2f16c826d395adc64bb425a5d1b75e2e1ed1330e252933095fcd13252465c57` |

## 明确差异与待审核事项

- 载荷是有限子集，未覆盖规划字典的完整合成协议、组分、表征、测量窗口、粒度、复测和状态谱系；不可认为已支持任意记录类型。完整字段、迁移、词表治理和 JSON Schema 发布待后续设计。
- `Quantity` 尚缺上下界开闭、不确定度、规范单位和转换规则完整表达；测试不实现科学单位换算、STY 数值计算及量纲/分母相容性推导。SQL 只检查多指标和窗口成员及缺分母，不证明性能派生公式。
- 字段证据目前仅检查顶层 JSON Pointer；未实现完整字段路径解析、所有关键字段证据与最终人工审核摘要。检测限方向和不可识别阈值的完整治理待补充。
- `design_eligible` 是示例白名单 gate，非通用完整来源/许可检查：来源可用日期只支持完整 ISO 日期，未处理精度、时间戳、可得日期及字段级来源全链，未实现知识论断适用性匹配和盲评隔离。可达性是夹具布尔模拟，不是实际权限或原文探测。
- manifest 文件哈希由测试显式验证，模型本身不执行文件访问/路径安全检查；JSONL 未拆成规划的各成员文件，词表仅合成快照。无正式包生成、历史包重放、故障恢复、发布审批或 Cat_AI 实际消费。候选和 schema 测试不等于人工核验。
- 受支持引用从模型字段提取，不接受调用方声明的额外自由引用；任意 payload、未知记录、未知字段被拒绝。引用语义和严格字段约束需独立审查；代码为待评审草稿，格式与模块组织尚需工程化。

未访问真实文献、旧库或生产数据库，未调用真实 API 或远程推送。范围与契约冻结由主 Agent 汇总评审；后续科学或跨项目变更须依规划另行批准。
