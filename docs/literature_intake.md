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
