# LP2-02 剩余论文下载执行方案（第 32、33、35–40 篇）

2026-12-16（UTC+8）· 供新窗口（新会话）在现有工作区 `D:\work\CatalystKB` 续作使用。

## 状态与范围

- 第 31–40 篇主 PDF 已全部下载并校验通过（10/10，见 `docs/decision_log.md`）。
- 第 34 篇已全链路完成：主 PDF + 补充材料下载 + 挂载 Zotero + 关闭文章页。
- 第 31 篇为 Edge 原生保存的本地文件（不入 Zotero），无文章页，本方案不涉及。
- **本方案处理第 32、33、35、36、37、38、39、40 共 8 篇**：文章页已在 Edge 打开，主 PDF 已在 Zotero；只需补做「补充材料下载 → 挂载 Zotero → 关闭文章页」。

## 待处理清单（按冻结原序）

| 行号 | DOI | 备注 |
|---|---|---|
| 32 | 10.1016/j.apcata.2026.121290 | CuGaZrOx，主 PDF 已入 Zotero（条目 85PJHSAF） |
| 33 | 10.1016/j.apcatb.2024.124620 | 主 PDF 已入 Zotero（条目 UHIL3W7N） |
| 35 | 10.1016/j.cattod.2019.01.015 | 已只读探测：无补充材料（has_supplement=false） |
| 36 | 10.1016/j.cej.2023.144006 | 主 PDF 已入 Zotero |
| 37 | 10.1016/j.cej.2024.158610 | 主 PDF 已入 Zotero |
| 38 | 10.1016/j.cej.2026.174480 | 主 PDF 已入 Zotero |
| 39 | 10.1016/j.cej.2026.177348 | 主 PDF 已入 Zotero |
| 40 | 10.1016/j.ces.2025.122938 | 主 PDF 已入 Zotero |

## 前置检查（新窗口开始时一次性执行）

1. 工作区与 Git：`cd D:\work\CatalystKB`，`git status --short --branch` 应在 `main`，脚本与文档已就绪（脚本在 `artifacts/LP/LP2-02/`）。
2. Zotero Desktop 运行、本地 API 正常、已授权（API key 在 `.catalystkb/zotero.json` 的 `api_key` 字段，gitignored）：`uv run --offline --locked --no-sync catalystkb literature check` 应返回 `server_id_available: true`。
3. 冻结 CSV 未变：`artifacts/LP/LP2-02/` 下脚本运行时会校验 `.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv` 的 SHA-256 为 `e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e`，不一致即停止。
4. Edge 唯一可见窗口、8 篇文章页标签仍在（若某篇标签已关，用 `open_doi_article.ps1 -Row N` 重新打开并等待加载后再走后续步骤）。
5. 补充材料挂载是幂等的：`attach_supplement.py N` 会复用同名附件，重复执行不产生重复条目。

## 单篇流程（第 32、33、35–40 篇，逐篇串行）

对每篇按下面顺序执行，一步失败即停在该篇、记录原因，不自动重试、不跳篇：

| 步骤 | 命令（项目根目录） | 成功判定 / 分支 |
|---|---|---|
| A 激活文章页 | `powershell artifacts/LP/LP2-02/activate_article_tab.ps1 -Row N` | `article_tab_activated` |
| B 探测补充材料 | `powershell artifacts/LP/LP2-02/supplement_probe.ps1 -Row N` | `has_supplement=false` → 跳到步骤 D；`=true` → 继续 C |
| C1 下载补充材料 | `powershell artifacts/LP/LP2-02/click_supplement.ps1 -Row N` | `state=supplement_downloaded` |
| C2 挂载到题录 | `uv run --offline --locked --no-sync python artifacts/LP/LP2-02/attach_supplement.py N` | `state=attached` 且 `verified=true` |
| D 关闭文章页 | `powershell artifacts/LP/LP2-02/close_article_tab.ps1 -Row N` | `article_tab_closed` |

> 主 PDF 已入 Zotero，故不再执行「点击 Connector / 校验 PDF」（步骤 4–5），避免重复条目。

## 安全与失败口径

- 逐篇串行、一次一篇；任何 `state=stopped` / 非零退出码都停在该篇并如实记录，不自动重试、不处理下一篇，除非用户明确指示。
- 关闭标签页只关按题名唯一匹配的那一个；`activate_article_tab.ps1`、`close_article_tab.ps1` 均 fail-closed（匹配数 ≠1 即停止）。
- `click_supplement.ps1` 排除 `Download full issue` 与 `.crdownload` 临时文件，只取新落盘的稳定文件。
- `attach_supplement.py` 幂等：复用同名附件；上传后轮询校验 md5 落库，超时未落库会标记 `verified=false` 并退出非零。

## 逐篇记录要求

每篇完成后向 `docs/decision_log.md` 追加一条，至少包含：行号、DOI、是否有补充材料、SI 文件名/字节/条目键（若有）、`attach` 是否 `verified`、关闭标签页结果、以及任何停止原因。完成后把本轮 8 篇的汇总写入 `docs/tasks.yaml` 的 `LP2-02.download_flow_improvement.result`。

## 已知数据点与边界

- 第 35 篇已只读探测为无补充材料（`has_supplement=false`），届时直接跳下载/挂载、只关闭标签页。
- 其余 7 篇是否有 SI 以实机 `supplement_probe.ps1` 结果为准；ScienceDirect 的 SI 下载链接名为 `Download: Download <类型> (<大小>)`。
- 补充材料文件类型可能为 docx/doc/pdf/xlsx/zip 等；`attach_supplement.py` 按扩展名映射 contentType，遇到未映射扩展名会停止（先登记再处理）。
- SpringerLink 补测不在本方案范围。

## 相关脚本与文档

- 标准流程：`artifacts/LP/LP2-02/connector_download_procedure.md`
- 脚本：`artifacts/LP/LP2-02/{activate_article_tab,supplement_probe,click_supplement,close_article_tab}.ps1`、`attach_supplement.py`
- 台账：`docs/tasks.yaml`（LP2-02）· 决策日志：`docs/decision_log.md`