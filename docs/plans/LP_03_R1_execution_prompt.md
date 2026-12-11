# LP-03-R1 多 Agent 执行 Prompt

以下文本可直接交给 CatalystKB 主 Agent。以当前任务台账的状态、获准范围和已有证据恢复执行。

```text
在 D:\work\CatalystKB 执行 LP-03-R1 三维科研筛选离线适配。先读 AGENTS.md、docs/tasks.yaml、docs/project_management.md、docs/decision_log.md 的 LP-03-R1 授权，以及 docs/literature_screening_protocol_v2.md 和 docs/plans/LP_screening_v2_change_plan.md。核对 Git 状态，保留既有差异和四维冻结证据。使用项目 uv 锁定环境和合成夹具。本轮授权覆盖本地代码、模拟运行、合成验证、独立审核及送验。真实题录模型执行、运行端 API、正式发布、远程推送和 LP-05 按各自授权记录。

目标是交付可离线运行并可回放的 lp-screening-2.0。用同一研究部分的证据判断 CO₂ 加氢制甲醇催化科研关联、热催化和 Cu 主或共主活性角色。D1 按批准协议覆盖目标催化剂的 CO 共生成、微观 CO 路径、RWGS、低或零甲醇选择性和目标关联理论研究。只有间接法工艺或无目标关联的独立反应可构成 D1 反证。宏观路线不单独决定处置。继续验证引文绑定、文献冲突、综述 K2 和实测价值，保留四维契约、原因和已提交结果的回放。

采用多 Agent 模式。主 Agent 使用项目配置 Sol High，负责共享契约、screening.py、提示词、Schema 冻结和最终集成，统一写任务台账。用最小上下文新建或复用 Terra High 席位，当前模型标识 gpt-6.1-terra，推理档位 high。运行执行 Agent 独占 screening_run.py，负责显式版本、运行身份、同库独立运行、有限重试和重放。测试执行 Agent 独占新增的三维合成测试，验证科研正反例、版本错绑及恢复。待集成差异稳定后，Terra High 独立审核 Agent 只读检查协议、契约与回放，不接触私有材料。主 Agent 归档审核发现，整改后请同一审核席定向复验。证据中记录角色、实际模型、文件所有权、新启及续派次数和可得遥测。

在正常入口上验证 V1 仍为兼容默认，V2 用显式契约冻结和运行。比较同题录相同来源内容摘要与不同契约输入摘要，校验旧新 Schema 串用、跨研究部分引文、缺摘要与阻断状态、技术失败隔离、同版幂等、V1 历史回放及 V2 断点恢复。按现有测试入口运行定向和全量测试、离线锁检查和 Git 差异检查。将命令、版本、哈希、失败及复验、真实模型与 API 调用次数登记到 artifacts/LP/LP-03-R1/screening_validation.md，独立结论另存。完成后将任务送用户验收，在台账记 in_review。LP-04 正式批次依赖本任务验收及已登记的实际运行条件。
```
