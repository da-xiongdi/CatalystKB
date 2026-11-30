# K1-01 文献导入验收报告

2026-11-30 · **用户已验收**。主 Agent 已完成 Zotero 接入、本机真实登记及 K1-02 输入准备。用户已批准使用指定分类及其子分类进行 K1 本地工作，并由用户本人负责科研内容的人工回查。 [授权与验收记录](../../../docs/decision_log.md#k1-01-用户验收与-k1-02-本轮范围) · [独立工程复核](independent_review.md)

## 方案与范围

新增文献来源适配层、Zotero 连接/扫描及普通文件清单入口。登记层按来源实例、库和条目或附件 key 生成身份，结合 SHA-256、许可和来源版本，记录增量观察和历史。默认采用 Zotero 文件的只读引用。正式资产可按许可单独冻结。本批采用引用和固定哈希。 [总体设计](../../../docs/project_design.md) · [K1 实施计划与原计划留档](../../../docs/plans/K1_implementation_plan.md) · [本地使用说明](../../../docs/literature_intake.md)

## 真实验证

| 检查 | 结果 |
|---|---|
| 本机环境 | Zotero Desktop 10.0.8，官方 Local API 已启用。根端点 HTTP 200，API 3，Zotero schema 44，实例标头存在。 |
| 分类定位 | 经追加授权执行一次名称和 key 定位，精确且唯一。默认配置已保存在本机私有目录。实际范围观察到 1 个分类；后代递归由合成测试验证。 |
| 分类与附件 | 指定范围读取到 4 条文献、8 个可用附件。实际端点返回的父条目与重复出现的附属项经归并，保持附件与父条目关系。8 个文件都经本地读取并计算 SHA-256。 |
| 实际登记 | 4 条文献，含 4 份正文 PDF 和 1 份 DOCX SI。正文核对 PDF 签名、嵌入 DOI 与 CC BY 4.0 标识，并结合此前逐条出版元数据。DOCX 经容器完整性和正文部件检查，文件大小及 MD5 与发布仓库 version 1 匹配。 |
| 登记预览与重跑 | 预览预计 9 条记录变化。首次应用新增 9 条观察，重跑 0 项变更、9 项相同。获准入库的文献及附件中无重复 DOI 或 SHA-256 组。 |
| K1-02 准备 | 输出 5 件只读引用，各自携带 Asset 修订、角色和固定哈希。逐文件重新计算 SHA-256，并按 5 个修订逐一重放通过。解析器比较及人工页表图回查尚待执行。 |

私人扫描、批准、剩余附件和输入分别记录于 `.catalystkb/k1-scan.json`、`.catalystkb/k1-approval.json`、`.catalystkb/k1-exclusions.json`、`.catalystkb/k1-02-inputs.json`。默认来源和登记库同放在 `.catalystkb/`。原件由 Zotero 保管。已用 `git check-ignore` 验证上述路径。项目版本文件未包含真实 Zotero key、文件路径、附件字节或解析全文。

## 复现与验收

- 基线 Git `3a8b054`。解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13，SQLite 3.50.4，uv 0.10.12。使用原 `uv.lock`，SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。锁检查退出 0，解析 12 个成员。
- 实测依次运行 `uv run --locked --offline catalystkb literature check`、`literature configure --personal-collection-name CatalystKB --recursive`、`literature scan`、`literature sync --approval .catalystkb/k1-approval.json`、两次 `literature sync --approval .catalystkb/k1-approval.json --apply`，以及 `literature inputs` 和逐条 `literature inputs --revision UUID`。各子命令均由同一 uv 环境运行。最初实测暴露了 top 列表也含子附件，修复后重跑通过。
- `uv run --locked --offline pytest -q` 集成通过 49 项，含 34 项既有 K0/offline 回归。独立复核通过当时的 48 项，随后集成补测 Zotero 未启动时的拒绝连接。覆盖未同步等文件定位 404、文件移除、不同实例、分页版本变化、递归去重、变更待批、历史重放和冻结异常回滚。
- 未纳入解析输入的 3 个附件包含 2 份网页快照和 1 份独立 PDF SI。该 SI 的本地文件、哈希和父条目已核对，许可及版次待确认。确认后可补充批准并增量登记。真实附属分类失效、下线和文件同步状态切换采用离线验证，未人为改动真实文库来触发。
- 进程强制终止后的冻结孤立副本清理未验证，解析入口只解析登记在册且通过哈希校验的版本。首批均为只读引用。真实扫描和逐资产登记由主 Agent 实测，独立审核复跑工程证据，真实科研内容的人工回查尚未开始。

K1-01 状态为 `done`。K1-02 按台账开展真实解析，M1 另行评审。
