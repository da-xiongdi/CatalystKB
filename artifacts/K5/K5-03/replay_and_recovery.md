# K5-03 本地更正、撤回、恢复与历史重放

2026-12-03 · `done` · 用户验收 CatalystKB 本地生命周期验证。项目 API 调用 0。 [执行授权](../../../docs/decision_log.md#k5-02-验收与-k5-03-本地验证授权) · [用户验收](../../../docs/decision_log.md#k5-03-验收与-m4-本地准入评审授权) · [机器回执](verification.json) · [独立复核](independent_review.md)

## 版本与实测结果

| 版本 | release_id | manifest SHA-256 | 成员 |
|---|---|---|---:|
| K0 冻结合成包 `0.1` | `528f80c4-a645-52c3-a44e-33f80b5e2c19` | `e5b5283bf63d93cce9ed253ec915b7846f77ed291b594da4f08e00600e357322` | 37 |
| 合成更正 | `a4486d6a-8090-5225-8f16-cf7d88e73dd8` | `1c501982d217583d07739d6ddcd95251a2419ebd70d3e359243e815c9bf7c988` | 37 |
| 合成撤回 | `a5f67daa-0515-5a7c-a03f-c41fbfdb31b7` | `d925370654b0c3001b4f109719e54d5223af64e10fc065d93cad951099a80759` | 35 |
| K5-01 冻结真实包 `0.2-local` | `0ecb6788-7850-5caa-9c21-354415ea4f80` | `2bd0745a103e54bb28fd186ac57a7a65bfcc8df0d30f7f687757d5df95370f4c` | 546 |

- **更正。** 合成观测的 CO₂ 转化率由 `20%` 更正为 `22%`，选择性保持 `50%`，派生收率由 `10%` 更新为 `11%`。一次提交更新两条观测、一个派生关系、两个字段证据边和一个来源依赖。六个成员保留记录 ID 并产生新修订。增量记录旧修订和替换修订，历史版可回读原量值。合成证据用于验证结构和计算。
- **撤回。** 合成论断 `5b05f7b7-5f67-5ee9-aa13-805bd4c0a052` 及其论断证据边一并退出当前视图，源资产和证据节点仍可追溯。按版本 ID 与 manifest 哈希回读更正版和 K0 基线，撤回前记录逐项一致。
- **恢复。** 在 SQLite 插入后注入 `IntegrityError`，联调退出 1，新增 0 条，当前版本保持更正版。解除故障后用相同撤回请求重试成功。使用 SQLite 备份恢复到独立目录，按预先记录的版本 ID 和 manifest 哈希回读，35 个成员与原撤回版逐项一致。
- **重复与相容。** 同一个当前增量重复提交均返回 `reused`，最终仅有两条增量。K0 和 K5-01 均经既有 `release validate` 在验证前后重放，所有包文件的 SHA-256 前后一致。K5-01 仍可回读 32 条 K2 和 19 条 K3。

| 拒绝用例 | 实测 |
|---|---|
| 父 manifest 哈希错误 | 退出 1，拒绝过期或不符的父状态 |
| 更正遗漏依赖修订 | 退出 1，检测到悬空修订引用 |
| 派生收率改为 12% | 退出 1，现有 K0 计算校验判定不一致 |
| 复用历史修订 ID | 退出 1，要求未用过的新修订 |
| 仅撤回论断，保留指向它的证据边 | 退出 1，检测到悬空修订引用 |
| journal 插入后注入 SQL 错误 | 退出 1，回滚整笔追加 |
| 撤回后重送以前的更正请求 | 退出 1，父版本失效 |
| 目录缺失时按已记录的撤回版哈希重放 | 退出 1，未建立目录库，备份恢复后通过 |

## 执行及复验

```powershell
# D:\work\CatalystKB
uv run --locked --offline --no-sync python -X utf8 artifacts/K5/K5-03/verify_replay.py --catalog k5-03-20261203 --evidence artifacts/K5/K5-03/verification.json
uv run --locked --offline --no-sync catalystkb release lifecycle --catalog k5-03-20261203-restored replay --release-id a5f67daa-0515-5a7c-a03f-c41fbfdb31b7 --expected-manifest-sha256 d925370654b0c3001b4f109719e54d5223af64e10fc065d93cad951099a80759
uv run --locked --offline --no-sync python -m pytest -q -p no:cacheprovider
uv lock --check --offline
```

验证脚本需要新的 `--catalog` 名及 `--evidence` 路径。实测主库与恢复库分别位于 `.catalystkb/k5-03/k5-03-20261203.sqlite` 和 `.catalystkb/k5-03/k5-03-20261203-restored.sqlite`。逐次命令、退出码、完整增量、旧包文件指纹及失败详情见 [机器回执](verification.json)。 [验证脚本](verify_replay.py)

本轮仅在 CatalystKB 工作区运行增量流程，采用固定 K0 基包和 `synthetic_only`。真实 K5-01 包只读重放。灾损检测依赖外部留存的当前 manifest 哈希，恢复依赖独立备份和冻结基包。一般的当前版本查询会返回手头完整日志的最后一版。Cat_AI 新版消费、生产更正、正式发布及训练用途各自评审。

项目版本 `0.1.0`，Git 基线 `a621123cda80d1e73be5e27379aeb380ea4d5f16` 加已有工作树和本轮变更。解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12。`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。全量回归 88 项及离线锁校验通过。前两次联合脚本分别定位到测试夹具漏更新来源依赖，以及错误断言匹配了 CLI 已省略的 SQLite 底层文字。修正后完整运行 9.72 秒并保存通过回执。

主 Agent 按项目登记为 Sol High。续用一席 `gpt-6.1-terra` / `high` 处理独立审查及复审，本轮新启 0，续派 2 次。Agent 总时长、Token 与缓存命中遥测未提供。
