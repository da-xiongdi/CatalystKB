# 文献批量自动下载技术路线评估

2026-12-15 · `LP2-02` · v0.3 · [GitHub Issue #1](https://github.com/da-xiongdi/CatalystKB/issues/1)

## 后续主下载路线

用户确定以 **Zotero Connector** 为主要下载手段。下一轮先在第 33 篇的已认证 ScienceDirect 文章页验证 Connector 能否将正式 PDF 保存为本机 Zotero 子附件，并沿用现有的本地身份、版本和哈希核验。验证通过后用于余下批测。Edge 原生保存作为备选，保留标准 Playwright 做需要时的技术对照。 [交接与验证顺序](LP2_02_handoff.md) · [路线调整记录](../decision_log.md#zotero-connector-主下载路线)

## 本轮核心链路验证执行口径

用户原则通过 v0.1 调研，批准本轮先验证 LiteratureDownloader 复用现有 Edge 和校外机构会话。源码固定为 `e81ee01`，优先直接复用；发现实质缺口时，先评估最小隔离封装或局部修改。标准 Playwright + Edge 仅在必要时做对照。Elsevier API、机构令牌、OAuth 和完整功能开发暂停。后文保留 v0.1 的比较和调研证据。 [核心验证授权](../decision_log.md#文献批量自动下载核心链路验证授权)

ScienceDirect 先验证 1–2 篇确认有机构订阅权的非 OA 正式 PDF，成功后才能对原顺序第 31–40 篇开展串行验证。SpringerLink 补测单列。真实试验需匹配各平台及机构的许可，账号已能手工读文仅说明当前会话的访问权限。Edge 控件与本地合成会话证据只计工程可行性。真实样本逐篇记录下载成功、亲自点击、许可限制、身份过期或挑战，统计分母限定确认有权访问且缺失的非 OA 正文。人工计数拆分为批前登录与批中操作，时长按实际计时。 [Elsevier 网站条款](https://www.elsevier.com/legal/elsevier-website-terms-and-conditions) · [Springer Nature TDM 政策](https://www.springernature.com/gp/researchers/text-and-data-mining)

用户答复「允许自动下载」，作为本轮真实小样本的执行依据。复核本地 79 篇原顺序与 Scopus 题录时，第 32、34 行有历史 Green OA 标记，其余八行 OA 字段为空。空字段表示历史题录未提供该信息。为保护前 30 篇并降低选择偏差，按原顺序优先现场确认第 31 行，若不可验证则检查第 33 行。出版商正式版的可访问性、机构权限和 OA 状态以现场独立判据确认。 [用户许可确认](../decision_log.md#文献批量自动下载核心链路验证授权)

### ScienceDirect 单篇验证

第 31 篇通过。用户打开已完成学校认证的 Edge 文章页并提供访问截图，单篇准备计 1 次人工操作，人工用时未计时。脚本复用已认证会话，基于 LiteratureDownloader 使用的 UI Automation 控件完成打开 View PDF、原生 Save 和 Save As，真实下载阶段人工点击、验证和重登均为 0。原版完整批次入口的 OA 请求、429 重试、标签页清理，以及 WPS 打印回退均不适用于本轮。 [执行与边界](../../artifacts/LP/LP2-02/core_execution.md) · [独立审核](../../artifacts/LP/LP2-02/independent_review.md)

| 证据 | 实测结果 |
| --- | --- |
| 正文 | 11 页，6,965,287 字节。PDF 可解析，首页题名、DOI 匹配，末尾有参考文献，未检测到预览标记。 |
| 文件保存 | 写入专用忽略目录的全新文件，SHA-256 `3d0f67755aa0b4937a7c0e5d9a74a7ea4c1745141025b81a7ffe917061191341`。独立审核用项目原生解析器复验相符。 |
| 页面异常与会话 | 首版探针遇到控件标签与焦点问题时停机。修正后复用同一用户的学校认证，实际未观察到挑战、登录过期或 429，真实事件恢复能力仍待验证。 |
| 复用程度 | 验证采用上游可见控件路线和准确 Hyperlink 选择器。以围绕现有模块最小化二次开发为目标，标准 Playwright 保留备选。 |

真实路径复核分工为执行席准备初版探针与离线回归，主控接管后完成受限窗口绑定和下载，独立审核按脚本哈希复核每个动作并重验文件。原文仅留本机隔离目录，留存与后续科研用途按相应许可。 [文章页探针](../../artifacts/LP/LP2-02/foreground_edge_guard.ps1) · [查看器探针](../../artifacts/LP/LP2-02/reader_edge_probe.ps1) · [另存为探针](../../artifacts/LP/LP2-02/save_edge_dialog.ps1)

### 批测断点和交接路线

第 31 篇复用既有文件，第 32 篇因历史 Green OA 跳过。第 33 篇长时间暂停后恢复保存，出现 HTML 另存为，未生成 PDF。用户指出原因是打开查看器到保存的间隔过长。接力先用 Zotero Connector 保存第 33 篇。若启用 Edge 备选，从文章页重新打开官方查看器，在加载就绪后及时保存，复验保存类型并记录时间间隔。 [交接文档与重放命令](LP2_02_handoff.md) · [Zotero Connector 评估](../../artifacts/LP/LP2-02/zotero_connector_assessment.md)

## v0.1 初评路线建议

**ScienceDirect 优先验证获准的 Elsevier API，SpringerLink 优先评估在获准范围内复用 Edge 会话。** 首轮第 31–40 篇全部指向 Elsevier，因此应先向图书馆或 Elsevier 确认校外 API 权限、可取得的正式 PDF 和补充材料、原件的本地保留期限及后续使用范围。若只允许 TDM XML，应先评审是否接受 XML 作为新增输入，本项目现有 PDF 归档与证据定位仍需要 PDF。取得 PDF 的自动路线受限时，可先用本地待办、手工下载和自动核验归档交付实际收益。 [Elsevier 网站条款](https://www.elsevier.com/legal/elsevier-website-terms-and-conditions) · [Elsevier TDM 常见问题](https://www.elsevier.com/about/policies-and-standards/text-and-data-mining/faq) · [Springer Nature TDM 政策](https://www.springernature.com/gp/researchers/text-and-data-mining)

**浏览器原型选标准 Playwright + 可见 Edge。** 用户在专用 Edge 配置目录中按原流程选校、登录并完成 MFA，脚本在同一浏览器会话中打开 DOI 页面并使用页面可见的 PDF 控件。重启后先探测一篇已知可访问的订阅样本，再复用配置目录。机构联合登录通常把认证交给学校身份提供者，出版商接收联邦认证结果后按本方会话和具体期刊权限提供服务。配置跨进程保留，服务器会话仍可能到期。脚本只记录处理状态，浏览器会话和认证材料留在本机用户控制的目录。 [Elsevier 机构 SSO](https://www.elsevier.support/elsevieraccess/answer/how-do-i-add-my-institutionalsso-credentials-to-my-elsevier-account) · [Springer Nature Shibboleth](https://support.springernature.com/en/support/solutions/articles/6000079288-setting-up-shibboleth-access-to-springer-nature-link-for-institutions) · [Playwright Edge 与持久上下文](https://playwright.dev/python/docs/api/class-browsertype#browser-type-launch-persistent-context)

## 仓库源码核查

下表日期是所审默认分支提交日期，四个仓库均可读取公开源码且未归档。可用性按源码、实际离线测试和本机订阅实测三种证据判断。四个项目的本校订阅能力均待现场验证。

| 项目与维护状态 | 实现与适用性 | 可复用部分 |
| --- | --- | --- |
| **LiteratureDownloader** · `e81ee01`，2026-11-20，源码 3.3.0 · MIT，`NOTICE` 确认是 InstSci 衍生项目并保留两方版权 | Windows UI Automation 连接已打开的浏览器窗口，既有出版商直连标签页可复用，也有 WebVPN／镜像分支。ScienceDirect 点击 PDF 并处理 Edge 查看器保存，Springer 等待可见 PDF 链接。检测挑战后留出人工操作时间，逾时归为 `auth_required`，批次还有按出版社统计的失败冷却。前台焦点、下载目录、浏览器 UI 语言和控件变化是运行依赖。18 项离线测试验证了目录规划、模拟 UIA broker 和冷却状态。 | 四套中最接近现有 Windows 工作流。可选取 MIT 的下载完成判定和失败冷却逻辑。`validate_pdf` 可参考，但前六页任意 DOI 命中和题名重叠都可能混入预览、引用 DOI 或误匹配，须用本文自身标识重验。整包直用前需验证首个认证异常即可暂停、明确限定直连站点，并核对默认题录解析请求和下载目录回收行为。 [发布与许可证](https://github.com/SUAOCAPTICAL/LiteratureDownloader/tree/e81ee014a7feb6d6fb247c533240f772306bbeba) · [出版商策略](https://github.com/SUAOCAPTICAL/LiteratureDownloader/blob/e81ee014a7feb6d6fb247c533240f772306bbeba/literature_downloader/edge_publishers.py#L1049) · [批次和校验](https://github.com/SUAOCAPTICAL/LiteratureDownloader/blob/e81ee014a7feb6d6fb247c533240f772306bbeba/literature_downloader/edge_csv.py#L149) |
| **InstSci** · `7a233a4`，2026-09-29，v0.2.0 · MIT | `carsi.py` 走 CARSI/Shibboleth，用户完成认证，由程序导出 Cookie JSON 后加载给 HTTP 客户端。独立批次路径用 CloakBrowser 持久配置和会话 broker，含 ScienceDirect 与 Springer Nature 的候选规则和需人工处理状态。浏览器路径依赖反检测 Chromium。 | 可独立评估 `sources/elsevier_api.py` 中授权 API 响应、正文和 SI 附件的解析，以及 `pdf_bytes.py` 的基础检查。API 客户端还需核实其 Article/Object 路径、预览识别和学校权限。 [版本与许可证](https://github.com/Rimagination/instsci/tree/7a233a4df767c7fe64f03491ef1b6abe84d08c34) · [联邦登录](https://github.com/Rimagination/instsci/blob/7a233a4df767c7fe64f03491ef1b6abe84d08c34/instsci/carsi.py#L196) · [浏览器批次](https://github.com/Rimagination/instsci/blob/7a233a4df767c7fe64f03491ef1b6abe84d08c34/instsci/publisher_batch.py#L600) · [API 客户端](https://github.com/Rimagination/instsci/blob/7a233a4df767c7fe64f03491ef1b6abe84d08c34/instsci/sources/elsevier_api.py#L64) |
| **SCIDownload** · `6569ecf`，2026-10-03，无 GitHub Release · MIT | Python 标准库和自写 CDP 客户端启动独立 Edge/Chrome profile，机构登录由用户完成。ScienceDirect 识别文章页及 PDF 入口，在浏览器会话内取文件。登录失效可人工处理后重跑，有清单续跑和文件检查。当前 ScienceDirect 的 PDF 挑战等待带重复导航，Springer 前缀标为无专用适配，只能尝试页面公开的通用 PDF 候选。 | 可复用 `resume_action` 的重跑决策思路、临时文件校验与转正。自行维护 CDP、WebSocket 和校外登录状态的成本高于使用标准 Playwright。 [版本与许可证](https://github.com/J4419/SCIDownload/tree/6569ecf9784a942a9c7b82b47b080b6db9a0d1f3) · [批次、Springer 与登录](https://github.com/J4419/SCIDownload/blob/6569ecf9784a942a9c7b82b47b080b6db9a0d1f3/3.SCIDownload.py#L618) · [浏览器启动](https://github.com/J4419/SCIDownload/blob/6569ecf9784a942a9c7b82b47b080b6db9a0d1f3/SCIDownload_cdp.py#L115) |
| **BMLibrarian** · `804509c`，2026-11-28，仍有提交 · README 声称 AGPL-3.0，审阅提交的 `LICENSE` 路径返回 404，GitHub API 未识别许可证 | `openathens_auth.py` 走配置的 OpenAthens 入口，交互登录并保存会话，在请求和浏览器中按域复用 Cookie。`browser_downloader.py` 有通用候选发现、持久上下文，也包含 stealth 及自动操作 Turnstile 的路径；批次脚本连接 PostgreSQL。源码不足以证明本校从两家出版商的 Institutional Login 可连续取得订阅全文。 | 仅参考会话失效识别、文件状态和归档校验设计。许可证文件与兼容性进一步确认前保持源码参考。 [版本与许可证声明](https://github.com/hherb/bmlibrarian/tree/804509c5b3b0a748b85d81ab63510bdb8f2ae33a) · [OpenAthens](https://github.com/hherb/bmlibrarian/blob/804509c5b3b0a748b85d81ab63510bdb8f2ae33a/src/bmlibrarian/utils/openathens_auth.py#L369) · [浏览器实现](https://github.com/hherb/bmlibrarian/blob/804509c5b3b0a748b85d81ab63510bdb8f2ae33a/src/bmlibrarian/utils/browser_downloader.py#L618) |

## 方案取舍与出版商权限

| 路线 | 校外机构登录与订阅获取 | 人工量、稳定性与集成 |
| --- | --- | --- |
| 直接运行 LiteratureDownloader | 最接近复用用户当前已登录的 Edge，两站有独立策略，真实兼容性待测 | 初始投入低，登录／挑战人工处理，批量时对前台 UI 及已有标签页敏感。适合获准后的单篇对照验证，现有清单、状态和文件需做接入核对。 |
| 二次开发开源工具 | 可复用 MIT 的独立模块，依赖现有适配能否在本校生效 | 单模块移植成本低。整套 fork 需处理 WebVPN、浏览器伪装、组件依赖、日志和数据模型，长期维护成本较高。 |
| Playwright + Edge | 直接使用校外 SSO；出版商准许时在同一会话按可见操作下载订阅正文 | 用户只处理登录、MFA、挑战，以及少数下载控件失配。实现成本中低，网页与 PDF 查看器变化仍需维护。原生下载事件可以直接把文件送入本地校验流程。 |
| 出版商授权 API／专门交付 | 由 API 客户端和机构授权决定逐篇权限，格式、SI 和许可均需实测确认 | 授权办妥后日常人工最少、接口通常比网页稳定。对接成本中等，PDF 和 XML 走不同的入库评审。 |
| 手工下载 + 自动核验归档 | 用户用正常 Edge 会话逐篇点出版商下载控件，适用普通许可 | 下载仍需逐篇操作，本地去重、命名、核验和回执可自动化。授权答复未到或浏览器批量通道受限时可先用。 |

- **Elsevier。** 网站条款限制持续自动搜索、抓取或提取等行为，TDM 官方指向 API。Article Retrieval 文档列出 PDF 响应，但 API Key 本身不授予订阅访问，同一 DOI 也可能得到预览或不同版本。校外重点核实 Elsevier 审批的 `X-ELS-Insttoken` 加 API Key，或获批集成的 Authentication API／OAuth 用户授权；浏览器 SSO 与 API 认证各有独立会话。验证正式 PDF、XML 和 SI 的实际可用范围。TDM 注册条款对语料存放和项目完成后的删除有约定，须与 CatalystKB 的长期原件留存要求对照。浏览器自动获取仅在出版商确认许可的场景验证。 [网站条款](https://www.elsevier.com/legal/elsevier-website-terms-and-conditions) · [认证说明](https://dev.elsevier.com/tecdoc_api_authentication.html) · [Article Retrieval](https://dev.elsevier.com/documentation/FullTextRetrievalAPI.wadl) · [TDM 注册条款](https://dev.elsevier.com/tdm_service.html)
- **Springer Nature。** 官方为符合条件的非商业 TDM 提供从内容平台直接获取和经许可的 Full Text API。官方对直接获取给出每秒 1 次请求的限制，实际按学校合同及适用技术条件执行，并核查网页操作触发的后台请求量。Full Text API 文档主要承诺可用的 XML/JATS，Metadata 或 OA Key 的成果只支持各自用途。Edge 上从文章页的 `Download PDF` 入口验证正式 PDF，SI 单独核验。在学校适用的许可下明确本地安全存放、保存期限和后续处理范围。 [TDM 政策](https://www.springernature.com/gp/researchers/text-and-data-mining) · [Full Text API](https://dev.springernature.com/docs/api-endpoints/fulltext-api/) · [OA API](https://dev.springernature.com/docs/api-endpoints/open-access/)

## 获准后的最小原型

1. 用现有清单的行号、DOI、题名和本地资产索引建立单次队列。现有文件优先复用。首轮只实现一种获准渠道，另一渠道可以用人工待办验证。每个出版商串行处理，按许可限速。浏览器路径优先原生下载事件和 `save_as`，若链接仅打开 PDF 查看器，则先验证官方查看器能否保存，失败时交给用户点保存。 [现有文献登记入口](../literature_intake.md) · [Playwright 下载事件](https://playwright.dev/python/docs/downloads)
2. 首次遇到 CAPTCHA、登录跳转、权限不明、`429` 或平台阻断，立即保存当前 DOI 和状态、暂停对应渠道并提示所需操作。用户在原窗口完成验证或重新登录，确认后先重验一篇已知有权访问的文献，再续跑原 DOI。`429` 按平台要求等待并核实后恢复。已确认的逐篇无订阅权限单独记账，独立获准渠道可继续。超时保留待处理项，HTML、预览、错 DOI 及未完成文件进入隔离。仅用标准 Edge 操作，验证步骤由用户完成。
3. 输出临时目录和单份逐篇回执。保存前核查 PDF 可解析、页数、本文 DOI／题名和是否正式全文，疑点转人工。正文和 SI 各自记录角色、版本、脱敏来源、权限证据、时间、SHA-256、尝试和结果，清除日志中的会话或签名参数。校验通过后本地转正，文件存在先比对，冲突隔离。批准后沿用 Zotero 及现有 `literature` 资产登记，原型只生成可供后续登记的清单。 [K1 登记与冻结](../literature_intake.md)

待决项为学校对自动获取及保留／后续处理的实际条款，Elsevier 校外 API 授权与 PDF/SI 覆盖率，Edge 重启后两站订阅会话寿命及 PDF 查看器行为，真实环境中挑战的频率和恢复成功率。SI 首轮以发现及记录为主，获准且页面给出直接附件下载时再单独试取。

## 第 31–40 篇验证方案

- 本地验证输入是 [原顺序 CSV](../../.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv)，SHA-256 `e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e`。按数据行从 1 编号，表头不计，切片在排序、过滤和去重之前。第 31–40 篇为 10 个唯一 `10.1016/` DOI，均为 P2，历史 Zotero 盘点对这十条均无匹配。开跑前核对用户已下载文件和索引，保护前 30 篇，已有有效文件计入跳过。 [冻结和盘点材料](../../artifacts/LP/LP2-01/priority_pool_acceptance.md)
- 用户在现有校外环境先确认 1–2 篇是确有订阅权且能打开正式 PDF 的非 OA 条目，冻结基线后再走获准渠道按原序处理十条。记录出版商落地站、实际 OA 或订阅状态、已有资产、全自动订阅、人工辅助订阅、仅获取 XML、失败和原因。全自动允许批次开始前一次机构登录，批中需人为完成验证、重新登录、点下载或点保存的条目计人工辅助。报告整体有效 PDF 数／10、自动订阅数／确认可访问且缺失的非 OA 数，分别列初始登录和批中介入次数、人工用时及总耗时。OA、预览、作者稿和 XML 各自报告。自动成功率由试验测得。
- 验证第二次运行零重复下载，对已验文件核对哈希，前 30 篇零覆盖。实测浏览器重启后的会话复用。以本地模拟注入中断、登录跳转、挑战、限流、半成品和错文章，核对暂停、人工确认后从原条目恢复以及错误文件零入库。遇到真实挑战按相同规则取证，实际未发生时记录未观察到。首次订阅正文成功、失败可追溯及本地归档验证均需有独立证据，才可送审扩大批次。
- SpringerLink 单独补测 1–2 篇已确认有权访问的非 OA 样本。可从原 79 篇的第 27、28 条 `10.1007/` DOI 核实，若是 OA、无权限或需要保留现有结果，则另选经用户认可的样本，在隔离目录验证。它们不计入主样本统计。

## 本轮证据

源码按上表提交固定，通过 `git clone --depth 1` 读取前三项。BMLibrarian 改从 GitHub commit tree 和同版原始文件逐项读取。用 PowerShell `Import-Csv` 和 SHA-256 复核原清单、下载目录同名副本及本地资产账。没有以真实 DOI 请求出版商，没有调用出版商 API、处理真实认证或下载订阅正文。真实权限、网页控件、登录续期以及 PDF/SI 覆盖均待用户环境验证。

项目基线 `8dbcb35cdc121e26adc799805d09231ed8bb75e3`。本地核对用 `D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13、uv 0.10.12，项目 `uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。用隔离 PyYAML 6.0.3 解析台账，校验任务唯一性、授权、依赖、证据路径和样本。`git diff --check` 通过。

LiteratureDownloader 初试在项目解释器中因缺 `requests` 在收集阶段中止。随后在上游检出目录使用隔离 Python 3.12.13 环境重试，18 项选定离线用例通过，用时 0.95 秒。解释器位于 `%LOCALAPPDATA%/uv/cache/builds-v0/.tmp1LZpt6/Scripts/python.exe`，探针按下列显式依赖版本启动，独立于项目锁。

```powershell
uv run --no-project --python 3.12.13 --with pytest==9.0.2 --with requests==2.34.2 --with openpyxl==3.1.5 python -m pytest -q tests/test_publisher_health.py tests/test_v2_catalog.py
```

SCIDownload 用项目解释器在上游检出目录通过 `runpy.run_path` 加载脚本，三个本地探针通过，覆盖启动、Springer 未适配分支和新条目续跑决策。本机识别到 Edge `159.0.4402.55`。Playwright 1.57.0 的隔离安装未在本轮下载验证窗口内完成，取消本地浏览器探针，Edge 持久会话及下载事件只按官方文档评估。InstSci 和 BMLibrarian 为源码核查。

调研使用单一主控席位，未调用子 Agent。会话未提供可核验的后端模型、推理强度、Token 或缓存统计。原型及后续批次须在路线评审确认后另行获得执行授权。
