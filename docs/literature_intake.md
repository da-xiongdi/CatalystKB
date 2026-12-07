# K1 文献来源与本地登记

在 CatalystKB 仓库根目录运行。Zotero Desktop 需开启高级设置中的本地访问并保持运行。Zotero 持久登记要求 Zotero 10 或更新版本提供 Local API 的服务器实例标识。 [官方文档](https://www.zotero.org/support/dev/web_api/v3/local_api)

```powershell
uv run --locked --offline catalystkb literature check
uv run --locked --offline catalystkb literature scan
uv run --locked --offline catalystkb literature sync --approval .catalystkb/k1-approval.json
uv run --locked --offline catalystkb literature sync --approval .catalystkb/k1-approval.json --apply
uv run --locked --offline catalystkb literature inputs
```

默认配置 `.catalystkb/zotero.json` 绑定本机 Zotero 实例和获准分类。以后直接按配置中的 key 读取该分类和子分类。新环境经批准后运行 `literature configure --personal-collection-name CatalystKB --recursive`。分类名须精确且唯一。另可用 `--collection KEY` 指定明确授权的分类，按需加 `--group ID` 或 `--recursive`。

`scan` 默认输出计数。私下核对时加 `--details` 获取元数据、路径及附件 key，用一个或多个 `--hash-attachment KEY` 指定需计算 SHA-256 的文件。分类和附件列表按 Zotero 的库版本检查一致性。附件文件由本机只读路径访问。技术状态含 `file_unavailable`、`file_missing`、`file_inaccessible`、`linked_url` 及 `hash_needs_approval`。Zotero 文件定位 404 可由未同步等多种原因触发。

批准清单字段示例使用合成标识。Zotero 递归范围显示为 `CollectionKey/recursive`。

```json
{
  "provider": "zotero",
  "library": "fixture-instance/users/0",
  "scope": "ROOT1234/recursive",
  "decision": "使用和许可核对的依据",
  "items": {
    "PAPER123": {
      "FILE1234": {
        "role": "main",
        "license_evidence": "许可或本地使用依据",
        "source_edition": "发表版",
        "use": "K1 本地比较与人工回查",
        "custodian": "原件保管记录",
        "reviewer": "人工复核责任记录",
        "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "freeze": false
      }
    }
  }
}
```

`sync` 默认预览。应用后记录当前批准、可用状态和变更观察。相同记录重复运行不新增观察；相同 DOI 或哈希保留各自身份并提示重复。新字节版本按新哈希核准。`freeze: true` 仅用于获准项目侧保留副本且需要长期重放的资产。项目冻结副本按 SHA-256 存放。强制终止可能遗留本地冻结副本，访问仍需对应的登记记录。

`inputs` 校验当前用户选定的资产字节，输出可供比较的引用、路径、角色和 SHA-256。`history` 显示观察历史。`inputs --revision UUID` 对指定修订核对实际可读的字节。引用路径发生变化后须先刷新登记，历史未冻结版本须仍有匹配的本地原件。批准清单、扫描详情、内部登记和解析输入均放在 Git 忽略的 `.catalystkb/`。

本地文件通过 `scan --local-manifest FILE --scope LABEL` 和 `sync --local-manifest FILE --scope LABEL --approval FILE` 接入。清单使用稳定来源标签、条目和附件 key，相对路径按清单所在目录解释。

```json
{
  "library": "project-local",
  "scope": "example",
  "items": {
    "paper": {
      "metadata": {"title": "Synthetic example"},
      "attachments": {"main": {"path": "example.pdf", "content_type": "application/pdf"}}
    }
  }
}
```

## LP-02 Scopus 题录登记

`literature scopus-intake CSV --sha256 SHA256 --provenance FILE` 在内存副本预览。`--apply` 在现有 `.catalystkb/literature/registry.sqlite3` 中将增量迁移、批次登记、行处置和映射一次提交，须同时通过 `--expect-k1-sha256` 提供预检得到的 K1 库逻辑指纹。批次身份为输入原始字节的 SHA-256。重新登记相同字节沿用首个文件名及导入时间，来源登记内容发生变化时会拒绝覆盖。实际导入证据及复验命令见 [LP-02 验收材料](../artifacts/LP/LP-02/intake_verification.md)。

`literature scopus-batch SHA256` 查看批次回执，`--row N` 回查一条原始记录。`literature scopus-doi DOI` 查看 DOI 及来源，`--batch SHA256` 将处置限定在指定批次，`--details` 在本机返回原字段。行号为从 1 开始的 CSV 逻辑数据行。只有合格行有候选映射，同 DOI 的类型排除行在查询中仍可见其排除处置。无法确定的题录和类型冲突保留各来源，不设主版本。已记录为等价的来源组按固定批次和行号择一供回查。

K1 的来源和资产沿原接口按其修订号回查。批次记录与 K1 来源修订之间的同规范化 DOI 关系，供后续追溯。资产内容、题录归属和权限继续分别按原证据核对。Scopus 登记结果仅供本地文献池治理。

## K1 Document IR

本地 `document build` 读取已批准的 Zotero 登记修订及 K1-02 的固定批次。待核许可的附件可保留正文内链接。每次构建生成独立运行 ID，`document inspect RUN` 查询全批状态与解析记录，`document replay FIRST SECOND` 对照稳定 ID、原文内容与框坐标。失败资产按新运行重试，旧运行保留供复验。 [K1-03 实测与运行参数](../artifacts/K1/K1-03/ir_validation.md)

```powershell
uv run --locked --offline catalystkb document build
uv run --locked --offline catalystkb document read RUN A04 --page 4
uv run --locked --offline catalystkb document read RUN A04 --kind table
uv run --locked --offline catalystkb document evidence RUN A04 '#/tables/0' --cell 1 1
uv run --locked --offline catalystkb document evidence RUN A03 'page:9:link:3'
uv run --locked --offline catalystkb document image RUN A05 '#/pictures/3' --output .catalystkb/example-figure.png
```

- `read` 返回 JSON。PDF 的 `pages` 保存原生逐页全文和链接，`blocks` 保存 Docling 结构与阅读顺序；DOCX 以 OOXML 正文块、表格、脚注与图片关系呈现。可按物理页或块类型缩小模型输入。通过 `registered_si` 的资产别名读同一登记来源下的 SI。
- `evidence` 支持块 ID 与可定位链接 ID，也可用零基行列访问显式单元格。合并单元格的覆盖坐标定位到同一源单元格。响应包含资产修订、SHA-256、稳定证据 ID、位置与适用的复核限制。PDF 用一基物理页及左上原点点坐标，保留解析器原坐标。原生文字探针用页内 Unicode 字符跨度。DOCX 用包内 XML 成员与一基路径，无固定物理页。
- `image` 从复核 SHA-256 的登记原件生成 PDF PNG 裁剪或提取 DOCX 内嵌的原格式图片，写入 `.catalystkb/` 下的新文件，返回来源定位及图像哈希。生成图像、IR、运行清单和日志仅供本地使用。
- 字段缺失、几何歧义及探针分歧可从诊断读取。科研阅读时以证据 ID 与资产修订回查原件，并按后续获准接口使用 Luna。工程 IR 与现有 K0 合成 0.1 各自版本化，K1 接口面向待核验文献阅读。 [M1 送审范围及人工抽检](../artifacts/K1/M1_acceptance.md)
