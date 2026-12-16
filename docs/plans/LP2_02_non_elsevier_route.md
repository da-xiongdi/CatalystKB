# LP2-02 非 Elsevier 出版商逐出版商下载路线侦查（2026-12-16）

## 结论摘要

除 ACS 外，其余主流出版商（Nature / RSC / Frontiers / MDPI）的 Zotero Connector translator 均可用；部分平台（RSC 的 Silverchair、Frontiers）需页面完全加载并多等数秒后 translator 才会命中。ACS 的新版 `pubs.acs.org/<journal>/article/...` URL 无可用 translator，改用「直链 PDF + 查看器内 Save to Zotero (PDF)」路线。

## 逐出版商实测（2026-12-16，真实 Edge 串行）

| 出版商 | DOI 前缀 | 代表行号 | Connector 按钮 | 路线 |
|---|---|---|---|---|
| ACS | 10.1021 | 51 | Web Page with Snapshot（无 translator） | 直链 PDF：`https://pubs.acs.org/doi/pdf/<DOI>` → 查看器内点「Save to Zotero (PDF)」 |
| Nature | 10.1038 | 57 | Save to Zotero (Nature Publishing Group) | 文章页点 Connector（同 Elsevier） |
| RSC | 10.1039 | 58 | Save to Zotero (Silverchair) | 文章页点 Connector，等 Silverchair translator 命中 |
| Frontiers | 10.3389 | 61 | Save to Zotero (Frontiers) | 文章页点 Connector，等加载完成 |
| MDPI | 10.3390 | 63 | Save to Zotero (MDPI Journals) | 文章页点 Connector（开放获取） |

## ACS 路线（已实机验证，行 51）

1. 打开直链 PDF：地址栏导航到 `https://pubs.acs.org/doi/pdf/<DOI>`（Edge 内置查看器打开 PDF）。
2. 在查看器点 Connector「Save to Zotero (PDF)」→ 生成 `journalArticle`（含 DOI、4 名作者、期刊名）+ `application/pdf` 附件。
3. 实测第 51 篇：条目 `LJY47MWQ`，PDF 6,490,894 字节、`%PDF-` 头、md5 落库，DOI `10.1021/acs.iecr.5c00237` 正确。
4. 注意：不要在文章页点 Connector（会生成无 DOI 的 webpage 快照垃圾条目）；若误点需删除。

## 其余主流出版商（Nature/RSC/Frontiers/MDPI）路线

与 Elsevier 一致：`open_doi_article.ps1 -Row N` → 等页面完全加载（RSC/Frontiers 多等数秒）→ `click_connector.ps1` → `verify_connector_pdf.py N` → SI 探测/下载/挂载 → `close_article_tab.ps1 -Row N`。

## 待单独侦查

中文期刊及其他（10.13226×2、10.13550×1、10.3866×2、10.4028×1、10.1134×1、10.3969×1，共 8 篇）：多为自有门户/中文平台，无标准 Zotero translator，可能无直链 PDF；需逐刊单独侦查（CNKI/万方/期刊官网等）。

## SI（支撑材料）适配

- 主流出版商 SI 链接命名各异（ACS「Supporting Information」、RSC「Supplementary Information/ESI」、Nature「Supplementary information」、Frontiers「Supplementary Material」、MDPI「Supplementary Materials/附件」），`supplement_probe.ps1` 的 ScienceDirect 专属判定（`Download: Download` + `sciencedirect.com` 地址校验）需按出版商适配后再批量。