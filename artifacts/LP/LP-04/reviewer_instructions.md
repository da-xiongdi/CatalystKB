# LP-04 人工盲评填写说明

打开本目录的 catalogue.html。复制 return.csv 后填写副本。用浏览器查找表中的 blind_id，按该条下方列出的全部版本评阅。仅使用本包题录。文献原文、检索和模型辅助均不在本轮评阅资料范围内。独立完成并直接交回托管人。

每个盲 ID 填一行。保留表头、blind_id 和 binding 原值。使用 UTF-8 CSV，不增删行。可用本地表格软件将 blind_id 与 binding 按文本导入。完成后关闭软件并重新打开副本检查这些列。

| 列 | 填写要求 |
|---|---|
| reference | 填 relevant、irrelevant 或 unjudgeable |
| evidence | 填网页字段位置，例如 V1/Abstract。多个位置用竖线连接，例如 V1/Title\|V2/Abstract。摘要缺失时也可定位该空缺字段。相关或不相关须至少定位一处有内容的字段 |
| reason | 写明对应字段的具体句子、短语或缺失点及其判定理由。有多个研究部分时说明各自证据。版本有冲突时说明涉及版本 |
| boundaries | 填有证据的边界代码，多个代码用竖线连接。无可确认边界可留空。对每个所填边界在 reason 中补充其证据位置 |

**relevant 相关**。至少同一研究部分明确符合 CO₂ 加氢生成甲醇、宏观直接路线、热催化及 Cu 为主或共主活性组分四项。直接路线的微观中间体可包含 CO。理论、原位表征和综述采用同样的相关性条件。

**irrelevant 不相关**。题录足以确定各研究部分至少各有一项硬性排除条件，且无可能符合的部分。逐部分定位反证。

**unjudgeable 证据不可判**。题录不全、版本冲突无法解决、路线或铜的活性角色不清，或其他证据不足以支撑相关或不相关。定位缺失或相互矛盾的字段并写明原因。

| 边界代码 | 证据含义 |
|---|---|
| sequential_route | 明确的两步路线 |
| co_intermediate | 直接法的微观中间体 |
| mixed_feed | 混合进料 |
| multi_system | 多个研究体系 |
| cu_promoter | Cu 仅为助剂 |
| non_copper | 非铜体系 |
| nonthermal | 涉及非热或热催化边界 |
| theory | 理论研究 |
| other_reaction | 其它反应 |
| abstract_missing | 缺摘要 |
| registry_pending | 题录可见的身份或版本问题尚无法解决 |
| review | 综述 |

盲裁员按相同规则填写分给自己的记录，逐条说明如何处理分歧。现有证据仍不足时填 unjudgeable 并保留原因。
