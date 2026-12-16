# LP2-02 第 58 篇 SI 独立只读复核

2026-12-16 · 只读独立复核（子 Agent：`deepseek-account/deepseek-flash`；主执行席 Sol High 汇总）。范围：第 58 个冻结数据行（DOI `10.1039/c9ra00658c`，题名 `Cylindrical shaped ZnO combined Cu catalysts for the hydrogenation of CO2 to methanol`）的 Supporting Information 是否存在及既有证据一致性。未操作 Edge 或 Zotero，未下载或保存论文/SI，未修改项目文件；仅本地只读读取与公开网页检索。

## 结论

**未发现 Supporting Information / Supplementary Information，判定为「无 SI」，置信度约 95%。** 建议将第 58 篇从「SI 待复核」改为「无 SI」，保留主 PDF 条目 `BIK22M98` / 附件 `TL78T7TM`，不创建 SI 附件、不下载、不再重试 SI 下载。唯一未验证环节是 RSC 文章页被 Cloudflare 阻挡（HTTP 403），但多路独立官方副本一致。

## 身份与访问

- 冻结 CSV 第 59 行（数据行 58）：`10.1039/c9ra00658c`，题名与队列一致。
- 队列：`.catalystkb/lp2-02-validation/resume-20261216/queue.csv` 第 3 行 `58,10.1039/c9ra00658c,A,rsc_connector,check_si_only,reuse_main_pdf,BIK22M98,TL78T7TM`。
- Crossref `https://api.crossref.org/works/10.1039/c9ra00658c`：RSC Advances, 2019, 9(24), 13696–13704；题名、DOI 一致；license `CC BY-NC 3.0`，Open Access。
- Europe PMC `https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:%2210.1039/c9ra00658c%22&format=json&resultType=core`：PMCID `PMC9063881`、PMID `35519552`、`isOpenAccess=Y`、`license=cc by-nc`，`hasSuppl="N"`。
- 本地主 PDF 首页页脚 “Licensed under CC-BY-NC 3.0”；Scopus 导出第 1589 行为全开放获取记录。无付费墙问题。

## SI 证据

1. **RSC 正文 PDF 无 ESI 声明**：`.catalystkb/lp2-02-validation/row58-connector/row58.pdf`（9 页，SHA-256 `b3735b02ea590fc8fe87b3ac6efd4e06917f724a5d5f0d1a07839a8f5cd6980b`，与准备回执一致）。全部 9 页文本检索 `supplement|supporting information|ESI|electronic supplementary` 零命中；首页无 RSC 标准的 “Electronic supplementary information (ESI) available” 脚注，文末无 SI 附录。
2. **PMC/Europe PMC 官方存档无 SI 文件**：`PMC9063881` 页面仅有空的 “Supplementary Material” 标题，其后直接为 Acknowledgments，无文件项。NCBI efetch XML 中 `pmc-prop-has-supplement=no`；`<sec sec-type="supplementary-material"><title>Supplementary Material</title></sec>` 为空；无 `<supplementary-material>` 文件元素。
3. **RSC SI 直链探测 404**：按该刊 2019 年 SI 路径规则 `https://www.rsc.org/suppdata/c9/ra/c9ra00658c/c9ra00658c1.pdf` 返回 HTTP 404（非 Cloudflare 页）；同刊 2019 年实例 `https://www.rsc.org/suppdata/c9/ra/c9ra00407f/c9ra00407f1.pdf` 佐证路径规则。
4. **RSC 文章页 live 访问受阻**：`https://pubs.rsc.org/en/content/articlelanding/2019/ra/c9ra00658c` 与 `.../articlehtml/2019/ra/c9ra00658c` 均返回 HTTP 403 “Just a moment...”（Cloudflare），故未直接读取文章页 DOM 的 SI 区块。

## 本地既有证据一致性

- `.catalystkb/lp2-02-validation/resume-20261216/preparation_receipt.json` 的 `asset_observations[row=58]` 仅有附件 `TL78T7TM`（主 PDF）；`locally_replayed_pdf_checks[row=58]` 为 9 页、`validator_exit=0`、首页题名与 DOI 通过，哈希与本次实测一致。
- `.catalystkb/lp2-02-validation/` 下仅有 `row58-connector/row58.pdf`，无 `row58-supplement` 目录或 SI 文件。
- `docs/decision_log.md` 既有记录未把无链接当作无 SI，也未发现已存在的 SI 附件。`artifacts/LP/LP2-02/independent_existing_evidence_review.md` 关于 `si_probe_generic.ps1` 只读 UI、无匹配不能证明无 SI 的警示仍成立；本结论来自上述多源官方证据而非单次探针。

## 未验证与推断

- 未能直接浏览 RSC 文章页 DOM（Cloudflare）；「RSC 文章页无 SI 下载链接」为由正文 PDF、PMC 存档与 suppdata 404 三路一致推出的高置信推断。
- 未发现任何指向 SI 的本地线索。
