# LP2-02 非 Elsevier 第一批（6 篇）执行提示（2026-12-16）

## 范围与现状

6 篇非 Elsevier 论文（Nature 1 + RSC 1 + Frontiers 2 + MDPI 2），路线均为「文章页点 Zotero Connector」。

| 行号 | DOI | 出版商 | 主 PDF 现状 |
|---|---|---|---|
| 57 | 10.1038/s44172-026-00706-4 | Nature | 已入 Zotero（条目 ZMUI3W7K），待 SI |
| 58 | 10.1039/c9ra00658c | RSC | 已入 Zotero（条目 BIK22M98，state=verified），待 SI |
| 61 | 10.3389/fchem.2023.1187762 | Frontiers | 未做 |
| 62 | 10.3389/fchem.2024.1361930 | Frontiers | 未做 |
| 63 | 10.3390/catal16070590 | MDPI | 未做 |
| 64 | 10.3390/catal16080727 | MDPI | 未做 |

## 关键结论（本轮已实测）

- Nature/RSC/Frontiers/MDPI 的 Connector translator 均可用（按钮名分别为 Nature Publishing Group / Silverchair / Frontiers / MDPI Journals）。RSC(Silverchair) 与 Frontiers 需页面完全加载并多等数秒，translator 才会从「Web Page with Snapshot」切换为对应 translator。
- ACS 不在本批（走直链 PDF 路线，另案）。
- Nature 的 `verify_connector_pdf.py` 可能返回 `state=unverified`，仅因 `references_in_final_pages=false`（该 17 页 ML 综述的「References」不在末 3 页或格式不同），`title_in_first_page`/`doi_in_first_page` 均通过；PDF 本身有效，记为已知 caveat，不按失败处理。