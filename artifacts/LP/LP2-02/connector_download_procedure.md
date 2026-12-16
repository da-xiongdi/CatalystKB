# LP2-02 ScienceDirect 订阅文献 Connector 下载标准流程

2026-12-16（UTC+8）· 依据第 33 篇真实验证固化 · 供 31–40 篇批量及后续复用

## 结论（已实测）

Zotero Connector 可自动保存 ScienceDirect 订阅文献的**正式全文 PDF**（题录 + `application/pdf` 附件 + HTML 快照）。
前提：机构认证有效、页面完全加载、**直接点击按钮**（非快捷键）、等待 PDF 异步落盘后校验。

## 前置检查（每批次一次）

- Zotero Desktop 运行、Local API 正常：`uv run --offline --locked --no-sync catalystkb literature check`
- Connector 已装、目标集合 = CatalystKB：Connector `getSelectedCollection` → `name="CatalystKB"`
- Edge 唯一可见窗口、机构会话有效；同步状态已知

## 单篇标准流程（命令均从项目根目录运行）

| 步骤 | 命令 / 操作 | 成功判定 |
|---|---|---|
| 1 打开文章页 | `powershell artifacts/LP/LP2-02/open_doi_article.ps1 -Row N` | `one_doi_navigation_issued` |
| 2 等完全加载 | 等地址栏停止(×) → 重新加载(⚪)；页面显示 Full text access | 用户确认 |
| 3 确认身份/权限 | `powershell artifacts/LP/LP2-02/foreground_edge_guard.ps1 -ExpectedDoi <DOI> -ExpectedTitle <题名>` | host_ok / doi / title / full_text=1；oa/block/paywall=0；pdf_ctrl=1 |
| 4 点击 Connector | `powershell artifacts/LP/LP2-02/click_connector.ps1` | `connector_clicked`（保存弹窗自动关闭） |
| 5 轮询 + 校验 PDF | `uv run --offline --locked --no-sync python artifacts/LP/LP2-02/verify_connector_pdf.py N` | `state=verified` |

## 三条关键教训（第 33 篇实测得来）

1. **必须等页面完全加载（×→⚪）再点击**，否则 translator 只存 HTML 快照，不存 PDF。
2. **用「点击按钮」而非 Ctrl+Shift+S 快捷键**（快捷键路径经实测只存快照）。
3. **PDF 附件是异步下载**，点击后需轮询等待（实测 >12 秒，可能更久）；单次即时扫描会误判为「只存快照」。

## 校验口径（成功 = 全部满足）

- Zotero 条目含 `application/pdf` 子附件且有本地字节；
- `header_pdf`、`pages>1`、首页 DOI、首页题名、末页 References、无预览标记，全部通过。

## 已知边界

- Connector 逐篇结果可能不同（取决于该文 PDF 能否被 translator 直链抓取）；对「只存快照」的个例，备选为文章页「下载」动作（第 33 篇已同时验证该兜底路径可取 PDF）。
- `click_connector.ps1` 依赖按钮坐标点击（Connector 按钮无 InvokePattern），按钮名称随页面类型变化（ScienceDirect / PDF），定位需保持工具栏可见。

## 脚本清单（`artifacts/LP/LP2-02/`）

- `open_doi_article.ps1`：逐行 DOI 导航（复用已验证 UIA）。
- `foreground_edge_guard.ps1`：文章页只读身份/权限守卫 + 可选 View PDF 点击。
- `click_connector.ps1`：Connector 按钮坐标点击（新增）。
- `verify_connector_pdf.py`：轮询 Zotero 等 PDF 落盘 → 复制 → 校验（新增）。
- `reader_edge_probe.ps1` / `save_edge_dialog.ps1`：Edge 原生保存备选（对第 33 篇已证不可用，保留作对照）。
