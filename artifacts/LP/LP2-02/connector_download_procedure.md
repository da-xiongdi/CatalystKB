# LP2-02 文献下载标准流程（全出版商 · 固定版）

2026-12-16（UTC+8）· 由 Elsevier 31–40 批测、非 Elsevier 逐出版商侦查与第 51/57/58 篇实机验证固化。

## 0. 前置检查（每批次一次）

- Zotero Desktop 运行、本地 API 已授权（api_key 在 gitignored 的 `.catalystkb/zotero.json`）：`uv run --offline --locked --no-sync catalystkb literature check` 返回 `server_id_available: true`。
- 冻结 CSV 未变：脚本运行时会校验 `.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv` 的 SHA-256 为 `e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e`。
- Edge 唯一可见窗口、机构会话有效；Zotero 若残留「本地 API 授权」弹窗先关掉。

## 1. 路由总览

| 出版商 | DOI 前缀 | 主 PDF 路线 | Connector 按钮名 | SI 探测 | SI 下载 | 关标签页 |
|---|---|---|---|---|---|---|
| Elsevier (ScienceDirect) | 10.1016 | 文章页 Connector | Save to Zotero (ScienceDirect) | `supplement_probe.ps1` | `click_supplement.ps1` | `close_article_tab.ps1` |
| Nature | 10.1038 | 文章页 Connector | Save to Zotero (Nature Publishing Group) | `si_probe_generic.ps1` | `si_download_direct.ps1` | 见 §6 |
| RSC | 10.1039 | 文章页 Connector（Silverchair，慢） | Save to Zotero (Silverchair) | `si_probe_generic.ps1` | `si_download_direct.ps1` | 见 §6 |
| Frontiers | 10.3389 | 文章页 Connector（慢） | Save to Zotero (Frontiers) | `si_probe_generic.ps1` | `si_download_direct.ps1` | 见 §6 |
| MDPI | 10.3390 | 文章页 Connector（开放获取） | Save to Zotero (MDPI Journals) | `si_probe_generic.ps1` | `si_download_direct.ps1` | 见 §6 |
| ACS | 10.1021 | 直链 PDF + 查看器内保存 | Save to Zotero (PDF) | `si_probe_generic.ps1` | `si_download_direct.ps1` | `close_current_tab.ps1` |
| 中文/其他 | 10.13226 / 10.13550 / 10.3866 / 10.4028 / 10.1134 / 10.3969 | **未打通，待逐刊侦查** | — | — | — | — |

## 2. Elsevier（ScienceDirect）流程（每篇）

| 步骤 | 命令（项目根目录） | 成功判定 |
|---|---|---|
| 1 打开文章页 | `powershell artifacts/LP/LP2-02/open_doi_article.ps1 -Row N` | `one_doi_navigation_issued` |
| 2 等加载 | 地址栏 ×→⚪，页面显示 Full text access | 页面就绪 |
| 3 守卫（可选，首篇建议） | `foreground_edge_guard.ps1 -ExpectedDoi <DOI> -ExpectedTitle <题名>` | host_ok / doi / title / full_text=1 |
| 4 点 Connector | `powershell artifacts/LP/LP2-02/click_connector.ps1` | `connector_clicked` |
| 5 校验 PDF | `uv run --offline --locked --no-sync python artifacts/LP/LP2-02/verify_connector_pdf.py N` | `state=verified` |
| 6 探测 SI | `powershell artifacts/LP/LP2-02/supplement_probe.ps1 -Row N` | `has_supplement=false` 或 `=true` |
| 7 下载+挂载 SI | `click_supplement.ps1 -Row N`；`attach_supplement.py N` | `supplement_downloaded`；`attached`+`verified=true` |
| 8 关文章页 | `close_article_tab.ps1 -Row N` | `article_tab_closed` |

## 3. 非 Elsevier Connector 流程（Nature/RSC/Frontiers/MDPI，每篇）

与 Elsevier 相同，差异在步骤 2/4/6/7：

- **步骤 2 等待更久**：RSC(Silverchair) 与 Frontiers 的 translator 命中慢，务必等到 Connector 按钮名不再是「Web Page with Snapshot」再点（否则只会存网页快照）。
- **步骤 6 用通用 SI 探测**：`si_probe_generic.ps1 -Row N`（匹配 supplement / supporting / ESI / ESM / supplementary）。
- **步骤 7 用通用 SI 下载**：`si_download_direct.ps1 -Row N`（点 SI 链接后，先看 Downloads 新文件，否则读地址栏 PDF/SI URL 用 curl 直取），再 `attach_supplement.py N`。

## 4. ACS 直链 PDF 流程（每篇）

⚠️ 不要在 ACS **文章页**点 Connector（会生成无 DOI 的 webpage 垃圾条目）。

| 步骤 | 命令 | 成功判定 |
|---|---|---|
| 1 打开文章页 | `open_doi_article.ps1 -Row N` | `one_doi_navigation_issued` |
| 2 探测/下载 SI（文章页） | `si_probe_generic.ps1 -Row N`；有则 `si_download_direct.ps1 -Row N` | `has_supplement=false` 或 `supplement_downloaded` |
| 3 打开直链 PDF | `open_acs_pdf.ps1 -Row N` | `acs_pdf_navigation_issued` |
| 4 点 Connector（查看器） | `click_connector.ps1` | `connector_clicked`（按钮 `Save to Zotero (PDF)`） |
| 5 校验 PDF | `verify_connector_pdf.py N` | `state=verified` |
| 6 挂载 SI | `attach_supplement.py N` | `attached`+`verified=true` |
| 7 关当前标签页 | `close_current_tab.ps1` | `current_tab_closed` |

> 顺序说明：SI 先在文章页下载到本地（步骤 2），主 PDF 条目在步骤 4 才创建，SI 在步骤 6 挂到该条目下。

## 5. SI（支撑材料）判定与下载

- 各出版商 SI 链接命名不一：Elsevier「Download: Download <类型> (<大小>)」；Nature「Supporting Information (download PDF)」；RSC「Supplementary information」；Frontiers「Supplementary Material」；MDPI「Supplementary Materials」（常为 ZIP）；ACS「Supporting Information」。
- 无 SI 链接即视为该篇无支撑材料（`has_supplement=false`），跳过下载与挂载。
- **跳转查看器的情况**（如 Nature SI 点击后跳到 PDF 查看器、不落 Downloads）：`si_download_direct.ps1` 会读地址栏的 `.pdf`/`/esm/`/`MediaObjects`/`static-content` URL 并用 `curl --noproxy '*' -L` 直取（Nature SI 为开放获取，无需 cookie）。
- 挂载统一用 `attach_supplement.py N`（按 DOI 找父题录，幂等创建/复用 `imported_file` 附件，三步上传并轮询 md5 落库）。

## 6. 关标签页

- 标签页仍在文章页（题名=文章题名）→ `close_article_tab.ps1 -Row N`（按题名唯一匹配）。
- 标签页已跳到 PDF/SI 查看器（题名=PDF 文件名，不再是文章题名）→ `close_current_tab.ps1`（关当前活动标签页）。
- 判断依据：看地址栏——文章页 URL（`/article/`、`nature.com/articles/`、`pubs.rsc.org/.../article/` 等）用前者；`.pdf`/`/esm/`/`MediaObjects`/`static-content` 用后者。

## 7. 脚本清单（`artifacts/LP/LP2-02/`）

- `open_doi_article.ps1`：按行号读冻结 DOI，`https://doi.org/<DOI>` 导航（行号 1–79，通用 DOI）。
- `open_url_newtab.ps1`：按显式官方 URL 新开 Edge 标签页导航（用于官方文章页/PDF 直链，不校验冻结 DOI）。
- `activate_article_tab.ps1`：按文章题名选中文章标签页（SelectionItemPattern）。
- `click_connector.ps1`：点 Zotero Connector 工具栏按钮（匹配 `Save to Zotero`）。
- `verify_connector_pdf.py`：轮询 Zotero 等 PDF 落盘 → 复制 → 校验（行号 1–79）。
- `foreground_edge_guard.ps1`：ScienceDirect 文章页只读身份/权限守卫（可选）。
- `supplement_probe.ps1` / `click_supplement.ps1`：ScienceDirect 专属 SI 探测/下载。
- `si_probe_generic.ps1`：通用 SI 链接只读探测（任意出版商）。
- `si_download_direct.ps1`：通用 SI 下载（直接下载 或 跳转查看器后 curl 直取）。
- `fetch_si_from_viewer.ps1`：仅读地址栏 + curl（SI 已在查看器时用）。
- `open_acs_pdf.ps1`：导航到 ACS 直链 PDF `https://pubs.acs.org/doi/pdf/<DOI>`。
- `attach_supplement.py`：把本地 SI 文件挂载为对应题录附件（幂等，三步上传）；`--file <path>` 可挂载显式文件（如兜底主 PDF）。
- `create_item_from_crossref.py`：仅在 Zotero Connector 对已校验 PDF 持续报保存错误时使用的本地 API 兜底；先按 DOI 查重，再以 Crossref 元数据创建 journalArticle 条目，随后仍需挂载 PDF 与 SI。
- `close_article_tab.ps1`：按文章题名关文章标签页。
- `close_current_tab.ps1`：关当前活动标签页。
- 旧脚本（`reader_edge_probe.ps1`/`save_edge_dialog.ps1`/`open_edge_batch_article.ps1`）：Edge 原生保存备选，已证对 Elsevier 不可用，保留作对照。

## 8. 已知 caveat

- **PowerShell 5.1 编码**：读取无 BOM UTF-8 `.ps1` 会把中文字面量按 ANSI 误读；脚本内匹配中文必须用 `\uXXXX` 正则转义。
- **Nature**（如第 57 篇 17 页 ML 综述）：`verify_connector_pdf.py` 可能返回 `state=unverified`，仅因 `references_in_final_pages=false`（「References」不在末 3 页或格式不同），`title_in_first_page`/`doi_in_first_page` 均已过；PDF 有效，记为 caveat 不重试。
- **ACS**：文章页点 Connector 会产生无 DOI 的 webpage 垃圾条目，需删除；直链 PDF 走后，当前标签页题名变为 PDF 文件名。
- **RSC/Frontiers translator 命中慢**：需多等数秒，按钮名变过来再点。
- **Zotero 扫描竞态**：`Local Zotero library changed during scan` 偶发，属写入竞态，允许再试最多 2 次、间隔约 10 秒。
- **通用 SI 选择器**：已识别 ACS `sifile`、唯一 `Download file`、MDPI `/s1` 链接；`ESI`/`ESM` 需词边界，避免误匹配 `Synthesis`；排除 `#` 片段锚点。ACS SI 点击后可能新开标签页并触发 Cloudflare，下载可能延迟；`si_download_direct.ps1` 已延长轮询，仍失败时先核对 `%USERPROFILE%\Downloads` 再决定重试。
- **ACS 参考文献标题**：多篇 ACS PDF 的参考文献标题为 `■REFERENCES`，原校验器会返回 `state=unverified` 且仅 `references_in_final_pages=false`；须用本机 PyMuPDF 定位该标题页并保留结构复核，不得改写成原校验器通过。
- **Connector 保存异常**：个别 ACS PDF 的 `Save to Zotero (PDF)` 会弹出“An error occurred while saving this item.”且不创建题录。先关闭弹窗、核对库内是否已有条目，再判断是否重试；不得在文章页点 Connector。若已校验 PDF 仍在、连续重试失败，记录异常后用 `create_item_from_crossref.py` 按 DOI 创建条目，并用 `attach_supplement.py --file` 挂载 PDF/SI；必须按 DOI 复核集合内仅 1 个条目。

## 9. 失败口径与逐篇登记

- 浏览器与 Zotero 写入逐篇串行。遇 `state=stopped` 或非零退出，先记录当前篇的断点并核对是否已发生下载或写入。已授权续跑批次的队列调度以当前执行指令为准。第 58 篇 SI 待复核期间，顺序处理其余已就绪文章。 [LP2-02 续跑指令](../../../docs/plans/LP2_02_resume_prompt.md)
- 每篇完成后向 `docs/decision_log.md` 追加：行号、DOI、出版商、主 PDF 结果（条目/页数/字节/verified）、SI 是否有、SI 文件名/字节/附件键/attach verified、关标签页结果、任何停止原因。
- 批次完成后把汇总写回 `docs/tasks.yaml`，并用 `.catalystkb/k1-02/native/Scripts/python.exe -c "import yaml; yaml.safe_load(open('docs/tasks.yaml',encoding='utf-8'))"` 校验 YAML。

## 10. 待单独侦查

中文及其他期刊（10.13226×2、10.13550×1、10.3866×2、10.4028×1、10.1134×1、10.3969×1，共 8 篇）：自有门户/中文平台，无标准 Zotero translator，可能无直链 PDF；需逐刊侦查（CNKI/万方/期刊官网）。

## 11. 补充路线实测（2026-12-16）

- **CNKI**：`https://link.cnki.net/doi/<DOI>` 打开 CNKI 摘要页后，Connector 显示 `Save to Zotero (CNKI)`；实测可同时创建题录并下载 PDF（第 22、59、60、78 篇）。适合作为中文期刊官网不可达或出现人机验证时的替代官方索引路线；只读核查发现 CNKI 字段可能与中国期刊官网不同。
- **SciELO**：文章页或 `?format=pdf` 的 PDF 查看器可使用 Connector；第 23 篇走 PDF 查看器 `Save to Zotero (PDF)` 验证通过。
- **Wiley**：`/doi/pdf/<DOI>` 页面显示 `Save to Zotero (Wiley Online Library)`，第 25 篇取得 PDF（另附带 HTML 附件）。
- **SciEngine**：Springer 版本付费但 SciEngine 免费内容时，直接打开 `https://www.sciengine.com/sci-open/api/v1/open/file/pdf/<hash>` 会跳到 `files.sciengine.com/...-mark.pdf`；第 29 篇在 PDF 查看器用 `Save to Zotero (PDF)` 验证通过。
- **E-Tiller / MagTech / Founder**：第 60 篇 E-Tiller 文章页 Connector 创建了题录但缺 DOI；第 79 篇 Founder 文章页 Connector 成功创建题录并带 PDF。中文期刊优先官网/Founder 或 CNKI，不能仅凭 Connector 名称判定字段完整。
- **SciELO/Wiley/SciEngine/CNKI 仍须按 DOI 核对首页 DOI/题名**；中文题名与目录双语题名不同、参考文献标题不在末三页等情况会令原校验器 `title_in_first_page` 或 `references_in_final_pages=false`，须保留原结果并做本机结构复核。
- **RSC**：权限恢复后，第 19 篇文章页从 `article-abstract` 变为全文页，Connector 显示 `Save to Zotero (Silverchair)` 并取得 PDF；PDF 的参考文献标题可能是 `Notes and references`，原校验器会仅因 `references_in_final_pages=false` 返回 unverified，须本机复核。第 20 篇同一权限条件下仍停在 `article-abstract` 且点击 `Access through Peking University` 跳转 `idp.pku.edu.cn` SSO，未取得全文/PDF。
- **Cell Press**：权限恢复后第 41 篇显示全文，Connector 为 `Save to Zotero (Cell Press)`，可取得 PDF；页面也可能标记 `Open access`。
- **当前剩余项（2026-12-16）**：第 20 篇 RSC `Reaction Chemistry & Engineering` 仍为 `article-abstract`，需 PKU SSO/确认订阅覆盖；第 67 篇 Scientific.Net 付费/机构；第 65、66 篇 `whxb.pku.edu.cn` 人机验证但用户已指示暂缓中文论文；第 77 篇 Springer 英文版付费（俄文 OA 版本为不同 DOI），用户已指示忽略非中英文论文。
