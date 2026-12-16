# LP2-02 文献下载验证交接

2026-12-15 21:08（UTC+8）· GitHub Issue #1 · 本轮做到核心验证和交接。 [路线评估](LP2_02_literature_download_route.md) · [任务台账](../tasks.yaml) · [执行授权](../decision_log.md#文献批量自动下载核心链路验证授权)

**后续下载主路线采用 Zotero Connector。** 先在第 33 篇验证从已获机构权限的文章页保存本机正式 PDF，验证通过后用于余下批测。已跑通的 Edge 原生保存作为备选。 [路线调整记录](../decision_log.md#zotero-connector-主下载路线)

## 2026-12-16 新队列交接

已完成剩余队列准备。最新只读核查确认第 31、32 篇的 SI 也已挂载，第 31–40 篇全部出队。新对话可按交接 Prompt 处理 A 批 13 篇、具备机构访问条件时处理 B 批 17 篇，并对 C 批 4 篇做路线和语种预检。 [队列及执行 Prompt](../plans/LP2_02_resume_prompt.md) · [准备记录](../decision_log.md#lp2-02-剩余非中文文献续跑准备)

## 2026-12-16 进度核查

`LP2-02` 仍为 `in_review`。第 31–40 篇正式 PDF 全部通过校验，最新执行记录确认已各自入 Zotero。6 篇已有补充材料（SI）附件，第 35、40 篇在探测脚本修复后未发现 SI，第 31、32 篇只有修复前的探测结果。下方续跑与补充材料小节保留当时的交接状态。 [任务台账](../tasks.yaml#L855) · [SI 收尾记录](../decision_log.md#L615)

Elsevier 后续 18 篇在第 42 篇的 ScienceDirect 机构全文访问处暂停。第 41 篇跳转到 Cell Press 付费页，已按用户指示跳过，另外 16 篇尚未发起。非 Elsevier 首批 13 篇中，第 51、57、58 篇已有主 PDF 记录。该批停在第 57 篇的 SI 环节，后来已取得本地 SI PDF，尚无挂载回执。SpringerLink 独立补测及中文与其他期刊 8 篇的路线侦查仍待完成。 [Elsevier 执行记录](../decision_log.md#L617) · [非 Elsevier 执行记录](../decision_log.md#L627) · [下载流程](../../artifacts/LP/LP2-02/connector_download_procedure.md)

当前通过 `artifacts/LP/LP2-02/` 的分步脚本运行，`catalystkb literature` 尚无下载子命令，正式验收与最新批测的独立审核结论仍待补齐。核查基于本地工作区，`HEAD` 为 `6b794ba`，比本地记录的 `origin/main` 领先 3 个提交，部分新脚本与流程文档尚未提交。以 Windows PowerShell `5.1.19041.6456` 运行 `& artifacts/LP/LP2-02/batch_probe.ps1 -SelfTest` 通过，运行同一脚本的默认离线预检返回 `offline_queue_ready`，覆盖第 31–40 篇。以 `Get-FileHash` 复算这 10 份正式 PDF 的 SHA-256 及第 57、58 篇副本的 MD5，均与回执一致。核查未触发浏览器、下载或 Zotero 写入。 [CLI 源码](../../src/catalystkb/cli.py#L18) · [前次审查](../../artifacts/LP/LP2-02/rows_31_40_download_review.md#L16)

## 2026-12-16 续跑进展（历史）

第 33 篇已按 Connector 主路线取得正式 PDF 并本地校验通过（12,263,939 字节、13 页、SHA-256 `43e2e02c…`），见决策日志。第 35–40 篇全部验证通过（6/6，`state=verified`）：10/10/10/15/12/11 页，Zotero 条目 `94A86QRF`、`5BH57IQD`、`ZKK7Y6KD`、`VRXGS79E`、`LK8Y3W6I`、`M7WIEVSR`；第 39 篇首次导航因 RDP 会话锁屏安全停止，前台恢复后续跑成功。第 32/34 篇随后经用户定向授权补充下载并验证通过：第 32 篇 15 页、条目 `85PJHSAF`；第 34 篇在两次失败尝试后按用户指示刷新文章页并重新点击 Connector 成功，15 页、条目 `8YYPRX3U`（此前仅含 HTML 快照的条目 `FJ6Q27DK` 刷新前已不在 Zotero）。第 31–40 篇累计 10 篇全部取得并验证正式 PDF（31–40），无 Green OA 跳过项。人工下载操作 0 次；第 34 篇有用户 1 次刷新后重试指令。 [本轮验证记录](../../.catalystkb/lp2-02-validation/connector-20261216/verification_report.md) · [补充验证记录](../../.catalystkb/lp2-02-validation/connector-20261216-supplement/verification_report.md)

## 2026-12-16 补充材料与关闭标签页（历史）

下载流程已扩展为：主 PDF（Connector）→ 补充材料下载 → 挂载 Zotero 题录 → 关闭文章页。新增脚本 `activate_article_tab.ps1`（切换活动标签页）、`supplement_probe.ps1`（只读探测 SI）、`click_supplement.ps1`（下载 SI）、`attach_supplement.py`（挂载为题录附件）、`close_article_tab.ps1`（关闭标签页）。第 34 篇已全链路验证：SI `1-s2.0-S0926337325009634-mmc1.docx` 挂载为题录 `8YYPRX3U` 的附件 `TIGK6ID3`（md5 校验通过），文章页已关闭。

剩余第 32、33、35–40 共 8 篇（主 PDF 已入 Zotero，文章页已打开）按 [执行方案](../plans/LP2_02_remaining_download_execution.md) 续作：逐篇「激活文章页 → 探测/下载 SI → 挂载题录 → 关闭文章页」。第 35 篇已探测为无补充材料。

## 2026-12-15 交接断点（历史）

以下为上一轮交接时的历史记录，当前进展见上方 2026-12-16 进度核查。

ScienceDirect 单篇已跑通，十篇批测尚未通过。第 31 篇在用户打开已认证文章页后，由脚本自动完成 **View PDF → 原生保存 → 指定路径另存为**。独立审核复验了 11 页 PDF、首页 DOI 与题名、末尾参考文献和 SHA-256。第 33 篇已从现有 Edge 自动打开文章并进入同一机构会话的官方 PDF 查看器，加载期间保存控件处于禁用状态。长时间中断后，脚本确认仍在同一路径且保存已启用，实际弹出 HTML 另存为，探针在提交前停止。用户指出这是查看器打开太久才保存所致，若启用 Edge 备选路线，可用重新打开后及时保存来复验。第 33 篇未产生已验证 PDF。 [执行证据](../../artifacts/LP/LP2-02/core_execution.md) · [独立审核](../../artifacts/LP/LP2-02/independent_review.md)

| 原 CSV 数据行 | 交接状态 |
| --- | --- |
| 31 | 单篇通过。批测复用该文件，未重新下载。 |
| 32、34 | 本地 Scopus 历史记录为 Green OA，保留作独立判据。32 在本次批测已跳过，34 尚未运行。历史 Green OA 也可能对应作者稿，不能推断出版商正式版的许可。 |
| 33 | 已自动导航、确认文章和机构全文标志、进入官方查看器。首轮在加载期间停住，用时 15.52 秒。长时间中断后恢复，单次保存打开 HTML 对话框，未提交。用户指出打开到保存的间隔过长。 |
| 35–40 | 未发起。SpringerLink 也尚未开展真实补测。 |

第 31 篇准备阶段由用户打开已登录文章页，操作用时未计时。随后实际下载阶段人工点击、重新登录和挑战均为 0。批测各条目的订阅与 OA 分母尚未确定，批量自动下载成功率与真实挑战恢复率均无有效估计。默认下载目录里试验前已盘点的 51 份 PDF 在复核时未发现大小或修改时点变化。第 31 篇保存在单独目录，前 30 条从未进入导航或下载队列。没有把监测目录的元数据比较当作逐个文件的哈希证明。

## 保留文件与重放

- 79 篇原顺序 [本地 CSV](../../.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv)，SHA-256 `e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e`。用原数据行号切 31–40，表头不计。单篇 PDF 仅保存在忽略目录 `.catalystkb/lp2-02-validation/row31-1dfdad45ceb94a13bebf726c1625e4b0/row31.pdf`，大小 6,965,287 字节，SHA-256 `3d0f67755aa0b4937a7c0e5d9a74a7ea4c1745141025b81a7ffe917061191341`。
- 固定 LiteratureDownloader `e81ee014a7feb6d6fb247c533240f772306bbeba`。执行席的 18 项离线用例通过，独立审核复验了合成停止门和十条队列预检。预检只验证输入与排程。 [执行证据](../../artifacts/LP/LP2-02/core_execution.md) · [离线预检](../../artifacts/LP/LP2-02/batch_probe_report.md)
- 实测分步探针保存在 `artifacts/LP/LP2-02`。运行前读证据并确认当前窗口与条目，尤其是在接力后。 [授权文章页识别](../../artifacts/LP/LP2-02/foreground_edge_guard.ps1) · [受限导航](../../artifacts/LP/LP2-02/open_edge_batch_article.ps1) · [原生查看器](../../artifacts/LP/LP2-02/reader_edge_probe.ps1) · [另存为](../../artifacts/LP/LP2-02/save_edge_dialog.ps1)
- 临时执行器、PDF 复验器、首次批测逐步回执和第 33 篇查看器路径指纹已复制到忽略目录 `.catalystkb/lp2-02-validation/handoff-20261215/`。`lp2-live-serial.ps1` 固定从该次已打开的 33 开始，是失败路径的历史执行器。接力先核对当下浏览器，再规划新的续跑。`lp2-live-batch.jsonl` 是第一次批测结果，恢复后的 HTML 对话框结果见本文。目录保留路径指纹，原始签名 URL 和认证材料留在浏览器。

可在项目根目录独立复验现有正文和队列，不触发浏览器操作。

```powershell
$base = '.catalystkb/lp2-02-validation'
$pdf = "$base/row31-1dfdad45ceb94a13bebf726c1625e4b0/row31.pdf"
& .catalystkb/k1-02/native/Scripts/python.exe "$base/handoff-20261215/lp2-validate-pdf.py" $pdf 31
& artifacts/LP/LP2-02/batch_probe.ps1 -SelfTest
```

项目解释器为 `D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13，uv 0.10.12。PDF 独立解析环境使用同版 Python 与 PyMuPDF 2.2，锁位于 `artifacts/K1/K1-02/envs/native/uv.lock`，SHA-256 `e79f23391db8809a8f6352f72574dec6e644031d988edf3208eeb3d681cebc69`。Edge `159.0.4402.55`。 [项目与解析环境](../../artifacts/K1/K1-02/environment_and_runs.md)

## 接力时先验证什么

1. **第 33 篇优先验证 Zotero Connector。** 在已获机构全文权限的 ScienceDirect 文章页触发 Connector，无需先打开 PDF 查看器。只读检查确认本机 Zotero Desktop 10.0.10、Local API、Connector 均可用，ScienceDirect translator 提供 PDF 附件路径。实际保存前确认本机集合及同步状态，并按 DOI 检查第 33 篇是否已有附件。试存后经现有本地登记的只读路径核对附件可解析、正式版本、DOI、题名和 SHA-256。题录、网页快照和作者稿各自记账。Connector 的真实正式 PDF 获取仍待验证。 [Connector 评估](../../artifacts/LP/LP2-02/zotero_connector_assessment.md) · [现有 Zotero 本地登记](../literature_intake.md)
2. **Edge 原生保存用作备选。** 若 Connector 未取得正式 PDF，先排查原因和已有资产，再从获准文章页重新进入官方 PDF 查看器。加载就绪且保存控件启用后及时保存。记录打开、就绪和保存的时点，核对另存为类型和实际文件。长暂停后按同一条目重新核查。出现 HTML、挑战、登录失效或限流时保留断点。继续沿用已验证的受限 UIA 控件和本地核验。 [原版行为和验证记录](../../artifacts/LP/LP2-02/core_execution.md)
3. **从 33 的明确结果续到剩余条目。** 样本内已有文件优先跳过，逐条记载授权/版本判据、渠道、成功状态、耗时、人工操作、停止原因和续跑状态。打开新标签仅使用已验证的现有 Edge 控件，标准 DOI 跳转后检查出版商站点及文章身份。直接启动 Edge 的一次命令被工具策略拒绝，使用现有 Edge 的已验证控件打开了第 33 篇。候选方案验收后，再决定是否补测 SpringerLink 或用 Playwright 的独立 Edge 配置做对照。 [守卫与队列证据](../../artifacts/LP/LP2-02/independent_review.md)

最小开发范围为验证并复用 Connector 下载入口，接现有清单、逐条状态与人工续跑、Zotero 本地附件查验和 PDF 校验。Edge 原生保存作为备选。Elsevier API、机构令牌、OAuth 和外围开发仍按本轮已定边界暂停。

## Agent 记录

用户指定当前会话 `sol-high` 主控。实际启动执行和审核各一个 `gpt-6-luna` / `high` 请求的独立线程，后续续作复用原线程。执行席准备隔离环境、检查上游和原型、运行离线探针及验证队列，并评估 Zotero Connector。主控在原型窗口绑定卡住后接手本机串行 Edge 试验，保留每阶段证据。独立审核席审查每次动作边界并独立复验第 31 篇及队列。会话回执不提供服务端模型实配、Token 或缓存命中，记录按实际所见。 [执行记录](../../artifacts/LP/LP2-02/core_execution.md) · [独立审核记录](../../artifacts/LP/LP2-02/independent_review.md)

## 2026-12-16 晚间下载批次（最新进展）

根据用户后续指示，覆盖核查缺失的 32 篇主文章下载已完成 27 篇并入 Zotero（RSC 第 19 篇、Cell Press 第 41 篇在权限授予后补完），最终 74/79 篇有题录和主 PDF。剩余 5 篇：第 20 篇 RSC 仍停在 `article-abstract` 且需 PKU SSO；第 67 篇 Scientific.Net 付费；第 65、66 篇按用户指示暂缓中文论文；第 77 篇按用户指示忽略非中英文论文。用户另指示重复论文不再处理，已有重复条目 `D5MKPDET`、`HCVRQABR` 已移入回收站。证据：`.catalystkb/lp2-02-validation/zotero_catalog_coverage_after_20261216_r2.json`；[任务台账](../tasks.yaml)；[决策日志](../decision_log.md)。
