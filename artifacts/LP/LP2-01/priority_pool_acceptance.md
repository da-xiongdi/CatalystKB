# LP2-01 收口与首批重点科研生产候选池 V1.0 验收

2026-12-15 · 按用户指令正式收口 LP2-01，登记为 `done`。从总文献池 V1.0 的 1,556 篇纳入研究论文的既有逐篇初筛结果中，复算并冻结 79 篇。79 个 DOI 均唯一，原 K2 均为 `potential`。首批候选池冻结及本地 Zotero 资产核查提交验收。 [用户授权](../../../docs/decision_log.md#首批重点科研生产候选池-v10-冻结授权) · [任务台账](../../../docs/tasks.yaml) · [原初筛报告](prescreen_report.md)

## 成员与优先级

筛选只读取已有初筛的摘要命中。必须同时命中实验类关键词、CO₂ 转化率和甲醇选择性，并命中 STY、甲醇生成／生产速率或甲醇生产率至少一类。生产阻断沿用 LP2-01 的人工阻断字段。初筛记录有 4 篇带人工阻断，其中 0 篇同时满足摘要命中条件。总文献池 V1.0 的历史标签和成员身份通过原版 DOI、来源输入指纹及快照绑定。

| 优先级 | 篇数 | 顺序规则 |
| --- | ---: | --- |
| P1 | 23 | 摘要同时命中原创实验措辞。 |
| P2 | 44 | P1 之外且摘要命中 STY。 |
| P3 | 12 | 其余因甲醇生成／生产速率或甲醇生产率入选。 |

P1 中有 20 篇同时命中 STY。P3 中速率命中 8 篇、生产率命中 4 篇。STY 沿用原性能词中的 `STY` 和 `space-time yield` 及已有连字符、复数等写法，原规则的 `space-time productivity` 在本池中命中 0 篇。原创实验措辞是摘要的匹配信号，原创实验和科研数据归属留待按后续授权核实。 [机器可读规则](../../../scripts/lp_stage2_priority_pool_rules.json)

## 冻结文件

成员表按 P1、P2、P3 顺序排列，同组按 DOI 排序。逐篇表含总文献池版本、DOI、题名、原始输入指纹、原 K2/K3、摘要命中词和既有人工生产阻断。逐篇材料留在 Git 忽略的本地工作区。

| 文件或来源 | SHA-256 |
| --- | --- |
| [候选池 manifest](../../../.catalystkb/lp-stage2/priority-pool-v1.0/manifest.json) | `9c25e724663ad10ec4b4e972766bd6381f95df61e0dc211b036518547035c6dc` |
| [79 篇成员清单](../../../.catalystkb/lp-stage2/priority-pool-v1.0/members.csv) | `5950be8ddc33c6f1cdd1ce180a1765fd2850a2161724c740b1432a11ce9e1bec` |
| [冻结规则副本](../../../.catalystkb/lp-stage2/priority-pool-v1.0/rules.json) | `c9af7e64f2bac98a20d5ccba9f5836e3dad5c507d415b762a0c3395e8812a721` |
| LP2-01 逐篇输入 | `7c8b7ba3fe75086beb8b7ed491847dbeadea80993ac8bb838eb3e6ad8987495b` |
| 总文献池 V1.0 manifest | `22ba62015d0d016522df695b1c8350eacaef3573f948f1d6f1252148a6e29023` |
| 总文献池 V1.0 成员账 | `7dbe41a7afd46f1586b65d309e5fcb0eb927a9b2e7045567774bf45b04cb0609` |

初筛汇总 JSON 的历史复算记录中漏抄一个 `0`。两个保存目录中的文件 SHA-256 一致，已校正记录并在子池 manifest 引用实测值 `4eafdc713a8100a403beb2d895e5dfe57ea4eef6f000d02f778d325c704bca11`。 [历史初筛复算](verification.md) · [总文献池验收](../LP-06/snapshot_acceptance.md)

## 复算与回归

```powershell
uv run --offline --locked --no-sync python scripts/lp_stage2_priority_pool.py
uv run --offline --locked --no-sync python scripts/lp_stage2_priority_pool.py --out .catalystkb/lp-stage2-replay/priority-pool-v1.0
uv lock --offline --check
uv sync --offline --locked --check
uv run --offline --locked --no-sync pytest -q
```

冻结输出与隔离重放的三个文件逐字节一致。11 个合成探针通过，覆盖 P1/P2 优先顺序、P3 的速率和生产率入口、人工阻断、题名信号、摘要占位、甲醇收率及通用反应速率反例。锁及环境检查通过，全量离线回归 259 项通过，用时 41.65 秒。正式登记库运行前后文件 SHA-256 一致，均为 `7bdeab221b95ed23f934a96f0d4d51b63b434cd4347ad00067908f06f8a91e2b`。 [冻结脚本](../../../scripts/lp_stage2_priority_pool.py) · [独立审核](priority_pool_independent_review.md)

Git 基线 `8dbcb35cdc121e26adc799805d09231ed8bb75e3`。解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。

## 本地 Zotero 正文与补充材料

2026-12-15 09:44（UTC+8）核查。Zotero 本地 API 响应超时，改用当前配置指向的 Zotero 数据库，以 SQLite `mode=ro` 读取。按标准化 DOI 和完全一致的标准化题名核对 79 篇，查到 1 篇 DOI 精确匹配。唯一附件的标题为 `Full Text PDF`，实际文件位于 Zotero 存储目录，文件非空且可打开。检查覆盖本地题录、附件元数据及文件可达性。补充材料在出版社侧是否存在、附件内容是否完整，均待后续核实。

| 优先级 | 篇数 | 有本地正文 | 缺正文 | 有本地补充材料 | 缺补充材料 | Zotero 无匹配条目 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P1 | 23 | 0 | 23 | 0 | 23 | 23 |
| P2 | 44 | 1 | 43 | 0 | 44 | 43 |
| P3 | 12 | 0 | 12 | 0 | 12 | 12 |
| 合计 | 79 | 1 | 78 | 0 | 79 | 78 |

缺失清单有 79 行，其中 78 篇正文和补充材料均缺，另 1 篇已有正文、缺补充材料。逐篇证据保留 Zotero 条目匹配方式、附件键、文件状态和角色。两次盘点的逐篇账和缺失清单字节一致，7 个定向探针通过，独立 SQL 与文件路径核验得到相同统计。Zotero 数据库文件 SHA-256 运行前后均为 `1ca8e8e9ecbc927ae64c0ab4a25910ec59efd7e420603fbabdc5151eb6c10a11`。 [缺失清单](../../../.catalystkb/lp-stage2/priority-assets-20261215/missing_assets.csv) · [逐篇资产账](../../../.catalystkb/lp-stage2/priority-assets-20261215/doi_assets_private.json) · [盘点回执与指纹](../../../.catalystkb/lp-stage2/priority-assets-20261215/summary_private.json) · [独立审核](priority_pool_independent_review.md)

```powershell
uv run --offline --locked --no-sync python scripts/lp_stage2_zotero_assets.py --db D:/resource/Zotero/zotero.sqlite
uv run --offline --locked --no-sync python scripts/lp_stage2_zotero_assets.py --db D:/resource/Zotero/zotero.sqlite --out .catalystkb/lp-stage2-replay/priority-assets-20261215
```

## 执行席位与后续授权

主控采用会话指定 Sol High，负责规则复算、冻结和集成复验。实施席显式请求 `gpt-6-luna` / `high`，新开 1 个线程，完成 Zotero 初查和脚本初版。初版误解了 Zotero 导入附件的类型编码和存储路径，主控按实际数据库元数据和文件位置修正，并重跑盘点。独立审核席显式请求 `gpt-6.1-terra` / `high`，新开 1 个线程并续派 1 次，分别复核冻结及资产。工具回执未提供实际后端配置、Token、缓存命中或各席完整用时。Zotero 两次核查及输入库哈希核对的同一命令用时 3.01 秒。

项目 API 调用、模型相关性复判、全文解析及 K2/K3 生产为 0。后续资产获取、全文处理和科研生产分别按新授权执行。
