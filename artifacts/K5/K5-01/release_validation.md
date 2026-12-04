# K5-01 本地查询与版本包验证

2026-12-03 · 用户验收 `done` · `0.2-local` · 用途 `local_exploration`，范围 `m3-a01-a03-local`。 [验收记录](../../../docs/decision_log.md#k5-01-验收与-k5-02-本地执行授权) · [本地交换契约](../../../docs/exchange_contract.md#k5-01-本地查询与只读快照)

## 已验证的本地快照

| 项目 | 实测 |
|---|---|
| `release_id` | `0ecb6788-7850-5caa-9c21-354415ea4f80` |
| 文件位置 | `.catalystkb/k5-01/releases/0ecb6788-7850-5caa-9c21-354415ea4f80` |
| manifest SHA-256 | `2bd0745a103e54bb28fd186ac57a7a65bfcc8df0d30f7f687757d5df95370f4c` |
| 研究记录 | K2 32 条，其中 A01 实测 12 条与预测 12 条、A03 表征比值 8 条。K3 19 条。 |
| 包成员 | 546 条，包含源版本、资产、证据、字段证据及核验摘要 |
| 冻结投影 SHA-256 | `53ab152819cb72cf731b6439b6cc6596d8546ff67397e38194a478d7947317c0` |
| 旧包重放 | K0 `0.1`，`528f80c4-a645-52c3-a44e-33f80b5e2c19`，37 个合成成员通过旧校验器 |

正常入口为 `release build`、`release validate`、`release query` 和 `release resolve`。构建按固定输入和方法生成内容寻址 ID，原子移入本地版本目录。重建相同内容时复用相同目录。核验摘要绑定已发布的 payload、精确证据引用和上游核验组件。K2 重放历史门禁，K3 遵循已封存匹配与收窄后的核验修订。重放以此固定投影校验全部包成员、身份、文件指纹和引用闭包。 [投影实现](../../../src/catalystkb/release_inputs.py) · [发布实现](../../../src/catalystkb/release_local.py)

## 查询与失败用例

| 输入或扰动 | 实际结果 |
|---|---|
| A01 实测 XCO₂，593 K、5 MPa、H₂/CO₂ 为 4、GHSV 为 24,000 cm³ h⁻¹ gcat⁻¹ | 命中 `A01-r6-c1`，原报值为 6.4% |
| 保持上述工况，仅改为 594 K | 0 条 |
| 对 A03 的 XPS 方法描述按主体和条件字面查询 | 命中 5 条，含已批准的 `EXT-A03-04` |
| 检索冻结未决记录的来源锚点 | 该锚点未进入包，旧门禁可重放为隔离 |
| 按证据 ID 解析 A01 量值位置 | 核验登记原件和 IR 后返回物理 p11、表块、原生行列及页框 |
| 内容或核验目标修订被改写，重算文件哈希及发布 ID | 两项均拒绝 |
| 证据文件缺失、未登记文件混入、原件不可达、构建前投影字段改变 | 四项均拒绝 |
| 模拟发布前写入中断 | 未留下半成品包或暂存目录 |

正反例由同一 CLI 入口执行，结果位于 `.catalystkb/k5-01/verifications/0ecb6788-7850-5caa-9c21-354415ea4f80.json`。重复构建及查询核验期间 manifest 内容一致。 [验证脚本](verify_release.py) · [独立工程复核](independent_review.md)

本轮验证完整条件及字段字面的精确匹配。A01 原生行列和值的科学绑定沿用 K4 锁定布局及原文复检，本次复核边界框所在页和 IR 块。K3 论断有字段级证据边，主体、条件和归属随同一记录的核验链保存。重放依赖本机可达的登记原件、Document IR 和冻结输入。后续 Cat_AI 实际导入、语义或单位换算查询、增量更正及对外发布按台账另行验证。 [任务台账](../../../docs/tasks.yaml)

## 重放命令与环境

```powershell
uv run --locked --offline catalystkb release build
uv run --locked --offline catalystkb release validate .catalystkb/k5-01/releases/0ecb6788-7850-5caa-9c21-354415ea4f80
uv run --locked --offline catalystkb release query .catalystkb/k5-01/releases/0ecb6788-7850-5caa-9c21-354415ea4f80 --channel K2 --family A01 --source-key A01-r6-c1
uv run --locked --offline catalystkb release validate artifacts/K0/K0-03/preview-final/package
uv run --locked --offline python -X utf8 artifacts/K5/K5-01/verify_release.py
uv run --locked --offline pytest -q
uv lock --check --offline
```

Git 基线 `a621123cda80d1e73be5e27379aeb380ea4d5f16` 及本地工作树。Python `D:/work/CatalystKB/.venv/Scripts/python.exe` 3.12.13，uv 0.10.12，`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。项目回归 88 项及离线锁校验通过，项目 API 调用 0。主 Agent 使用项目登记的 Sol High，两位工程子席位使用 GPT-6.1 Terra High，分别负责冻结投影和只读审核。审核首次调度受席位额度中断，续派完成两轮复核。席位 Token、缓存和费用遥测未提供。
