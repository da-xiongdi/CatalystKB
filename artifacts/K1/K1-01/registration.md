# K1-01 首批准入与登记核查

2026-11-30 · 此页保留原始候选和准入核查。Zotero 接入、真实登记与 K1-02 输入见 [本轮验收报告](acceptance.md)。

2026-11-29 · 用户已通过 M0 并授权 K1-01～03。已完成首批候选公开元数据与逐资产许可线索核查。正式登记尚无原件，本报告中的工作项为候选。 [K1 授权](../../../docs/decision_log.md#k1-执行授权) · [K1 计划](../../../docs/plans/K1_implementation_plan.md)

| 候选来源 | 主文 | SI 或关联资产 | 建议进入范围 |
|---|---|---|---|
| Song 等，`10.1098/rsos.221213` | 出版原文的公开索引显示 CC BY 4.0。Crossref 只列 TDM 政策，出版 DOI 访问返回 403，PMC OA 定位返回 404，实际 PDF 版本与可用获取路径待核。 | Royal Society Figshare 有单个 version 1 附件 `rsos221213_si_001.docx`，明确 CC BY 4.0，文件 ID `41223202`、701956 字节，仓库报告 MD5 `84627734836239989baad245608acd08`，关联主文 DOI。项目 SHA-256 待实际获取。 | 建议优先核准正文与 DOCX SI，用于 K1 本地登记及解析。DOCX 单列输入格式，明确记录解析器能力及覆盖。 [主文书目](https://pubmed.ncbi.nlm.nih.gov/37325598/) · [已索引的出版原文](https://upload.wikimedia.org/wikipedia/commons/c/ce/Copper-doped_ZnO-ZrO2_solid_solution_catalysts_for_promoting_methanol_synthesis_from_CO2_hydrogenation.pdf) · [SI 版本元数据](https://api.figshare.com/v2/articles/23504911/versions/1) |
| Kordus 等，`10.1021/jacs.4c01077` | 出版页及 Crossref 记录均明确发表版 CC BY 4.0。 | `10.1021/jacs.4c01077.s001` 在 Crossref 为该主文的 component，有独立主文关联。出版页称可免费获取，附件 DOI 写入的许可字段为空。 | 可作为 PDF 正文补充，附件等待逐件许可证据。 [出版页](https://pubs.acs.org/doi/10.1021/jacs.4c01077) · [附件元数据](https://api.crossref.org/works/10.1021/jacs.4c01077.s001) |
| Zou 等，`10.1016/j.jcat.2024.115344` | Crossref 列出发表版 CC BY 4.0，出版页标开放。 | Zenodo `10.5281/zenodo.8374365` v1 为独立的关联数据补充档案，元数据列出 CC BY 4.0 及 `isSupplementTo`。当前列的是 176.3 MB ZIP，PDF SI 的存在与权利待核。 | 可作 Zn/Zr PDF 正文补充。ZIP 待明确比较用途和范围。 [主文元数据](https://api.crossref.org/works/10.1016/j.jcat.2024.115344) · [关联档案](https://zenodo.org/records/8374365) |
| Todaro 等，`10.1016/j.apcatb.2026.126614` | Crossref 列发表版 CC BY 4.0，卷期页标开放。 | 可用附件及其许可待核，出版页的数据说明为依请求提供。 | 保留为 Cu/In 材料对照备选。 [出版页](https://www.sciencedirect.com/science/article/pii/S0926337326002341) · [主文元数据](https://api.crossref.org/works/10.1016/j.apcatb.2026.126614) |

## 实测与剩余准入

- 以项目 `.venv\Scripts\python.exe` 的标准库 `urllib.request.urlopen` 并行读取表内 Crossref、Figshare 和 Zenodo 公开元数据，成功请求均返回 HTTP 200。Figshare 集合枚举交叉确认正文关联及附件版本。首次尝试的 PMC OA 地址和主站 API 备用地址均返回 404。 [Figshare 集合元数据](https://api.figshare.com/v2/collections/6692614/articles)
- `git status --short --branch` 显示独立本地 `main` 尚无提交。`uv lock --check --offline` 退出 0，解析 12 个锁定成员。K1 解析环境、引擎与权重等待已获准的样本范围和 K1-01 前置证据。
- 当前已具备公开元数据的来源身份和许可证据。尚缺项目负责人确认首批资产及用途、资产保管和真实定位人工复核责任。原件注册、SHA-256、按内容去重、人工锚点与解析器对比均未执行。
- 建议以 Song 正文及独立 CC BY 4.0 的 DOCX 附件作为首个来源族，配 Kordus、Zou 的发表版 PDF 作为跨版面与材料体系的候选补充。实际版本、归属和权限按下载后的原件记录核对。范围先限 K1 本地保存、解析与人工复核，受限附件、训练、外传和发布按各自前置处理。 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
