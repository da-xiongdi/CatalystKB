# K0-02 合成契约冻结

2026-11-29 · 主 Agent 依据用户授权，确认 **K0 合成验证契约 0.1**。独立审核从初稿的五项误接收复现到补丁后的拒绝回归。主 Agent 复跑固定补丁测试 12 项全通过，并将对应文件按字节一致性集成到正式路径。 [初审](../K0-02-independent/review.md) · [首轮复验](../K0-02-independent/review-revision-round1.md) · [最终复验](../K0-02-independent/review-revision-next.md)

## 冻结路径及 SHA-256

```text
83d672b214f9a71913ac5850287d170396f2aac957b3b9bb5eeef76b4f5cbaf5  src/catalystkb/contracts/__init__.py
37169c224e22e87939f5eb1ed45636cb4865bc24d6c89e4b3f2a7ef006a13fa6  tests/K0/test_contracts.py
ecb605383563daed356f77f4b79104284cdbcb85effb74b8b093cee2dc70c61f  tests/K0/create_fixtures.py
9536b663251e1f7bad587df2cc389962aec552760c5ea48c14fa9ea91d2370f8  tests/K0/fixtures/manifest.json
491c3c67f84366fa5189549270765bac1eb9a2de2ca7f71752f4e5d8b4395396  tests/K0/fixtures/members.jsonl
d2f16c826d395adc64bb425a5d1b75e2e1ed1330e252933095fcd13252465c57  tests/K0/fixtures/vocab.json
```

主 Agent 实际执行 `uv run --offline --no-sync python artifacts/K0/K0-02/revision_next/run_tests.py`，退出 0，`12 passed`。使用项目 Python 3.12.13 和锁 `aae7fdc95c11a81673fedaedc0d6dfba352384dc1a14fff20af559f9f9e3d517`。集成时以 PowerShell `Copy-Item -LiteralPath` 复制指定六个文件，以 `Get-FileHash -Algorithm SHA256` 对比候选及正式路径，全部一致。

## 工程接入

安装后从 `catalystkb.contracts` 使用 `IR`、`Candidate`、`Member`、`Manifest`、`MEMBER_FILES`、`validate_candidate`、`validate_closure`、`claim_sources_allowed`、`design_eligible`。按固定修订解析引用。K0-03 验证资产登记与候选证据匹配，按 `MEMBER_FILES` 输出各 JSONL，校验 manifest 的相对路径、实际成员、指纹、行数和字节数。测试索引 `members.jsonl` 用于同一合成关系集的查询和反例，工程产物使用分文件映射。

包的 `purpose` 和 `scope` 均为 `synthetic_only`。证据通道用 `authorized_resolver` 模拟受限 SI；许可、定位与可达性用夹具表达。以来源内锚点维持样品区分，未知批次保留原因。S6 合成演示同点、窗口、碳分母且单位为百分比的精确值推导，并保留拒绝反例。S7 只验证显式条件文本的精确匹配和未知/不适用拒绝。S8 验证计划温度与实测温度、合成派生溯源及间接论断来源限制。

派生输入在 K0 子集内嵌，条件匹配限于明确文本，运行包限定支持的类型和字段。这些取舍仅用于离线技术验证。正式研究包仍按规划核实独立的派生输入成员、多轴条件、全量定义与词表、可复核许可及人审；Cat_AI 兼容由后续跨项目评审与联合实测确认。 [交换契约草案](../../../docs/exchange_contract.md)
