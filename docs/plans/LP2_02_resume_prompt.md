# LP2-02 剩余非中文文献下载交接

2026-12-16 · 以冻结的 79 篇候选清单原数据行号为准，表头不计。队列已根据本机 Zotero 集合版本 `978` 的只读核查更新。后续对话启动时按 DOI 再核对一次，跳过期间已完成的步骤。 [队列 CSV](../../.catalystkb/lp2-02-validation/resume-20261216/queue.csv) · [本地核查回执](../../.catalystkb/lp2-02-validation/resume-20261216/preparation_receipt.json) · [下载标准流程](../../artifacts/LP/LP2-02/connector_download_procedure.md)

| 批次 | 原数据行号 | 处置 |
| --- | --- | --- |
| A · 非 Elsevier，13 篇 | **57、58、51、61、62、63、64、52、53、54、55、56、76** | 57 从挂载已经下载的 SI 续跑，58、51 仅检查和补齐 SI。其余 10 篇按路线获取主 PDF 和 SI。Frontiers、MDPI 已识别 Connector 解析器，首次实际保存须逐篇核验。 |
| B · ScienceDirect，17 篇 | **42–50、68–75** | 从 42 的机构全文访问断点恢复。先确认获准机构会话及正式全文，再下载。前次日志里的“余 15 篇”按原行号复算为 16 篇未发起，另有第 42 篇停在访问检查。 |
| C · 路线待验证，4 篇 | **66、67、77、78** | 仅核对官方入口、原文语种、访问权限和可行路线。67、77 的 Scopus 原文语种为 English。66 同 DOI 有英文和中文来源记录，78 标为 English 且题录有双语题名。66、78 的实际可得版本语种仍待核对。 |

- 保护第 **1–30** 篇。第 **31–40** 篇已出队，本机每个 DOI 恰有一条题录和正式 PDF。第 31、32、33、34、36–39 篇的 SI 附件均在本机 Zotero 可读且 MD5 与附件元数据一致，第 35、40 篇已有无 SI 的探测记录。 [原批回执](../decision_log.md#L615) · [最新资产核查](../../.catalystkb/lp2-02-validation/resume-20261216/preparation_receipt.json)
- 第 **41** 篇沿用用户已明确的跳过决定。第 **59、60、65、79** 篇在原始 Scopus 导出标为 Chinese，留待中文批。SpringerLink 独立补测维持待确认范围，第 57 篇 Nature 的 SI 下载记录不计入该补测。 [原批断点](../decision_log.md#L617) · [原始导出说明](../../artifacts/LP/LP-01/adaptation_report.md#L24)
- 第 **51** 篇 ACS 主 PDF 位于现行题录 `LJY47MWQ` / `QIFRQ73F`，第 **57** 篇 Nature 主 PDF 位于 `85LYSBX3` / `39L58VJK`，第 **58** 篇 RSC 主 PDF 位于 `BIK22M98` / `TL78T7TM`。三篇均核对了本机文件、首页 DOI 和题名。58 的原校验器通过。51、57 的原校验器仅因参考文献标题规则返回退出码 `2`，本地复核分别在第 8/10 页找到 `■REFERENCES`、第 14/17 页找到 `References`。保留原校验结果及结构复核证据，复用现有正文。 [本地校验结果](../../.catalystkb/lp2-02-validation/resume-20261216/preparation_receipt.json)
- 第 **57** 篇本地 SI 为 `.catalystkb/lp2-02-validation/row57-supplement/44172_2026_706_MOESM2_ESM.pdf`，2,561,844 字节、35 页，SHA-256 为 `f63d85327a3885b9da5fa8851fe9c3b285b29874cd499b5ff4d09175346c57d7`。本机 Zotero 尚无该 SI 子附件。 [下载记录](../decision_log.md#L633) · [本地核查回执](../../.catalystkb/lp2-02-validation/resume-20261216/preparation_receipt.json)

## 新对话可直接复制的 Prompt

```text
在 D:\work\CatalystKB 执行 LP2-02 剩余非中文文献的下载与入库。先读 AGENTS.md、docs/tasks.yaml 中的 LP2-01/LP2-02、docs/project_management.md、docs/plans/LP2_02_resume_prompt.md 和 artifacts/LP/LP2-02/connector_download_procedure.md，核对决策日志、Git 状态及当前授权。按本 Prompt 执行 A、B 批中已具备出版商或机构许可的下载和本机 Zotero 写入，对 C 批仅做官方入口的只读核查。使用本机现有 Edge 会话和 CatalystKB 的指定 Zotero 集合。当前工作区有尚未提交的脚本与文档，沿用这些文件。

2026-12-16 本轮断点：第 58 篇登记为「SI 待复核」。按用户要求从第 51 篇开始，仅处理 SI，并按 51、61、62、63、64、52、53、54、55、56、76 顺序。复用 `artifacts/LP/LP2-02/independent_c_batch_review.md` 和 `artifacts/LP/LP2-02/independent_existing_evidence_review.md`。本轮实测：51 ACS 页面正确但未探测到可确认 SI；61 Frontiers 有 SI，但通用下载器因多个候选停止；62 Frontiers 有 SI 待按唯一下载链接处理；63 MDPI 页面未出现 SI 命中；64 MDPI 有 Supplementary Materials，但通用下载器因多个候选停止；52 ACS 文章摘要页显示 Supporting Information / Download sifile1，通用下载器误报 `no_supplement`。53 首次导航因 Edge 失焦停止，待恢复后继续。上述均尚未做 SI 文件落盘或 Zotero 写入，不能登记为已完成或无 SI。Edge 恢复要求：先将 Edge 置于前台并确认活动标签；之后继续队列。完整阶段回执待补充。

执行输入为 .catalystkb/lp2-02-validation/resume-20261216/queue.csv 和同目录 preparation_receipt.json。对照冻结输入 .catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv，SHA-256 应为 e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e。按 CSV 原数据行号，表头不计。保护 1–30；31–40 已完成，41 按原决定跳过；59、60、65、79 留待中文批。开跑前运行 uv run --offline --locked --no-sync catalystkb literature check，确认指定 Zotero 集合、读取现有题录及本机附件、Edge 窗口与授权状态。按 DOI 逐篇查重，已确认正文或 SI 只做未完步骤，避免重复点击 Connector、重复入库或覆盖附件。

1. A 批从 51、61、62、63、64、52、53、54、55、56、76 依次续跑。第 57 篇已完成，SI 附件 UJ23JTTT 已验证。第 58、51 篇只检查并补齐 SI，保留主 PDF。51、57 原校验器的参考文献定位异常已有结构复核记录，登记原结果和复核依据。其他 10 篇按出版商路线处理，ACS 用 PDF 查看器路线，Frontiers 和 MDPI 首个实际保存前确认 Connector 已识别出版商，逐份核验正式全文。探测无 SI 时要求文章页已加载且 SI 区块可以判定，无法判定则记待核并继续后续条目。按标准流程关闭已处理的目标文章页或查看器，确认标签页身份后再关闭。

2. B 批为 42–50、68–75。先检查第 42 篇是否进入有权访问的 ScienceDirect 正式全文页，再从第 42 篇按队列执行。若仍只有摘要或付费页，记录机构访问断点，保留整批续跑位置，等待通过常规机构登录恢复访问。不要替代登录、人机验证或付费流程。

3. C 批为 66、67、77、78。先收取已落盘的 `artifacts/LP/LP2-02/independent_c_batch_review.md`，只补仍有缺口且当前可做的只读核查。对 66、78 保留来源语种差异。将新路线、未决权限和候选续跑步骤写入结果，由我确认后续下载范围。

复用现有多 Agent 工作。已落盘的 A/B 证据复核在 `artifacts/LP/LP2-02/independent_existing_evidence_review.md`，先读取并登记；后续有缺口时优先续派原线程。主 Agent 串行操作共用 Edge 和 Zotero，子 Agent 并行完成只读核查。独立审核用于相关结论复核和整体验收，排队执行的其他文章继续推进。按 docs/project_management.md 显式记录实际模型、推理强度、职责和回执。

按用户最新要求持续推进。遇加载慢、自动验证等待或 Zotero 写入延迟，在同一页面或同一题录等待并做只读复核，满足原检查条件后自动续跑。遇 Edge 失焦，先检查当前标签页、是否已导航和是否已有附件，恢复正确窗口后从确认的断点继续。操作结果不确定时先查本机附件和回执，再决定是否需要恢复该步骤。遇需要人工交互的验证、权限未确认、身份冲突或其他不可恢复的问题，记录该条或受影响平台的断点，继续其他可独立执行且已获准的事项。只有必须由用户处理的动作才请求介入，汇总其余结果和未决条目。

完成逐篇登记 DOI、渠道、访问及版本证据、正文与 SI 状态、哈希、Zotero 键、是否复用、人工操作、耗时和续跑位置。主 Agent 更新 docs/decision_log.md、docs/tasks.yaml 的实际进展和交接证据，保留 LP2-02 的验收状态。处理已经具备条件的队列直至完成，或所有剩余项均有明确的外部阻塞，再提交最终汇总。列出已完成量和每个剩余项的解除条件。原文和凭据保留在获准的本地范围。
```
