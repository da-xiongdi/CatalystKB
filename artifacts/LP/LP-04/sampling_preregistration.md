# LP-04 DOI 抽样预登记

2026-12-07，`lp04-sampling-1.0`。规则和种子在首次对正式登记库生成样本前登记。适用范围为 LP-04 本地准备。抽样成员、分层覆盖和评价设计提交审阅。 [授权](../../../docs/decision_log.md#lp-04-本地准备授权)

## 抽样框与版本

- 从 LP-02 已验收批次 `7c98b8459501cc2424c1556d8fe76486c31c3c9f286a30fd7c1c248fb50acfea` 取至少有一条 `ELIGIBLE` 行的已规范化 DOI。基准为 2,411 条原始行及 2,175 个 DOI。132 条 `NO_DOI` 和 101 条 `DOCUMENT_TYPE_OUT_OF_SCOPE` 在 LP-02 处置层对账。同一 DOI 在框内时，类型过滤行仍留作版本映射。批次外行不新增抽样单位，同 DOI 的其它登记版本仍随身份锁定；出现新版本后旧冻结果依旧保留，变更源进入新冻结流程。
- 每个 DOI 保留 LP-02 主版本或待确认状态及原因，绑定所有登记题录版本、所属批次和行号、原始行指纹与适用的 LP-03 载荷指纹。冲突保留独立来源，词命中不合并多个版本。原始题录由本地登记库保存，清单限于本地私有目录，外部报告限于聚合与指纹。
- 种子 `af5f0a319b1c4eaf576eaad3a3afb7f40fe67ce4c408d41b57d31d03a6e02254`，在读取样本结果前一次性生成。使用 `sha256(UTF-8(seed + "|" + stream + "|" + DOI))` 升序，平手按规范化 DOI 升序。流名分别为 `development/<规则名>`、`development/fill`、`probability`、`challenge/<规则名>`。每个列表保留抽取顺序及可复算依据。

## 按顺序抽取

1. 开发组依下表次序，对每个规则从尚未选入的 DOI 中选至开发配额。若不足，记录缺口；按 `development/fill` 从剩余 DOI 一次补至 50。记录实际命中的全部规则及分配规则。开发材料只在日后获准的调试范围可见。
2. 先去除开发组全部 DOI，再对余下 DOI 采用单一概率层，从 `probability` 流取前 400 个，等概率无放回，框内一阶抽取概率 `400 / 2125`。Article、Review、冲突等元数据可作描述性分组，抽样阶段没有按这些类别设权重或配额。样本量固定，无追加和替换。目标总体限于本次开发组剔除后的已验收框。评估方案、最低分母及门槛单独审批。
3. 再去除概率样本全部 DOI，从剩余 DOI 按表中顺序和 `challenge` 流提取候选。规则只消费该规则尚未分配的 DOI，每个规则最多取对应的挑战配额。短缺保留，无随机填充。开发、概率、挑战集合两两交集必须为 0。未抽中 DOI 保持冻结抽样框记录。

## 元数据指示词与配额

对每条合格题录分别将 Title 和 Abstract 以换行连接并 `casefold()`，在 Python `re` 搜索下表正则。符号 `+` 表同一条题录同时命中两组；使用同一 DOI 的任一个合格版本出现完整命中作为候选线索。边界词仅支持分配。即使匹配目标关键词、类型或缺失字段，真实科学边界统一标为 `pending_verification`。

| 规则名 | 本地候选条件 | 开发配额 | 挑战配额 |
|---|---|---:|---:|
| `registry_pending` | LP-02 决策有待确认原因 | 1 | 3 |
| `abstract_missing` | 任一合格题录在 LP-03 缺摘要分类为缺失、空白或占位 | 3 | 3 |
| `review` | 至少一个合格版本类型为 Review | 4 | 3 |
| `sequential_route` | `\b(?:two[- ]step\|two[- ]stage\|tandem\|cascade\|sequential)\b` + `\b(?:rwgs\|reverse water[- ]gas shift\|carbon monoxide\|co hydrogenation)\b` | 4 | 3 |
| `co_intermediate` | `\bmethanol\b` + `\b(?:formate\|methoxy\|co intermediate\|carbon monoxide intermediate)\b` | 4 | 3 |
| `mixed_feed` | `\b(?:syngas\|synthesis gas\|mixed feed\|co/co2\|co2/co\|co/co₂\|co₂/co)\b` | 4 | 3 |
| `multi_system` | `\b(?:copper\|cu)\b` + `\b(?:comparison\|compared\|versus\|different catalysts\|series of catalysts)\b` | 4 | 3 |
| `cu_promoter` | `\b(?:copper\|cu)[- ](?:promot\w*\|dop\w*)\b\|\b(?:copper\|cu)\b.{0,30}\b(?:as a promoter\|as promoter\|as a dopant)\b` | 4 | 3 |
| `non_copper_cue` | `\b(?:methanol\|hydrogenation)\b` + `\b(?:indium oxide\|in2o3\|in₂o₃\|palladium\|nickel\|gallium oxide\|zinc zirconium)\b` 且同版本未命中 `\b(?:copper\|cu)\b` | 4 | 3 |
| `nonthermal` | `\b(?:electrocatal\w*\|electrochem\w*\|photocatal\w*\|phototherm\w*\|biocatal\w*)\b` | 4 | 3 |
| `theory` | `\b(?:dft\|density functional theory\|microkinet\w*)\b` | 4 | 3 |
| `target_cue` | `\b(?:copper\|cu)\b` + `\bmethanol\b` + `\b(?:carbon dioxide\|co2\|co₂)\b` + `\b(?:hydrogenation\|hydrogenat\w*)\b` | 5 | 3 |
| `other_reaction` | `\b(?:dry reforming\|methanol reforming\|methanation\|reverse water[- ]gas shift\|rwgs)\b` | 5 | 3 |

开发配额上限和为 50，挑战上限为 39。缺口按计划报告，真实候选的正负性、两步路线与微观中间体区别、混合原料归属、多体系证据错拼、Cu 活性角色、纯理论等由未来获准的独立参考核对。用合成夹具覆盖提示注入、技术失败及真实候选缺失的边界，合成项不进入正式抽样分母。每次重放核对规则版本、种子、输入批次及题录版本快照、成员及归属、交集、排除和顺序。抽样后如需调整规则，保留原冻结及理由并另登新版本。
