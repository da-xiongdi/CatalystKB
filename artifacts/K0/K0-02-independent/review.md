# K0-02 独立契约审核（2026-11-29）

结论：**当前版本不建议冻结供 K0-03 实施**。这是离线合成子集审核，不是正式发布包认证，也不是 Cat_AI 联调。以下高优先级问题使计划要求的科学反例和消费闭包尚不能成立；修正后需固定新指纹复审。审核人未修改被审文件，不替代用户或获准机制的验收。

范围与版本：model SHA256 `08c41e8ddeeb8b742969011a7689fb8a36b2154063244025dce08c0f0d1b3f31`；tests `fec92bce8f68d0c1c424126419466d63bb730ba38c73b6b329109b335e735c29`；members `df57b691fc780e31892875ff759093cc44f850af52a3eb7a847405b2e96fb410`。核对项目任务、K0 计划、决策、既往独立审核及数据库、字典、交换契约。Git 状态显示项目文件均未跟踪。解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，项目锁 `uv.lock`；未独立重建环境或验证锁与实际安装完全一致。

验证：PowerShell 设置 `$env:PYTHONPATH='artifacts/K0/K0-02/proposal/src'`，运行 `.\.venv\Scripts\python.exe -m pytest artifacts/K0/K0-02/proposal/tests/K0 -q -p no:cacheprovider`，`6 passed in 0.09s`。独立挑战运行同一解释器与 PYTHONPATH，执行 `artifacts/K0/K0-02-independent/challenge.py`；原始输出见 `challenge-output.txt`。此结果是实际接受有缺陷输入，并非测试失败被当作通过。

## 发现

- **IC-01 / 高：S6 科学派生和样例不成立。** 跨工况但相同时窗的输入被 `design_eligible` 接受：`cross-point derived design ACCEPTED True`；只比较窗口，未校验同一条件点、单位、分母、公式与输入角色。正例转换率标为 design_time，派生收率只用一个转换率输入，不能支撑收率；温度原始单位为 `%`。整改：建立同条件点、同窗口、兼容分母/单位的 20% 转化率和 50% 碳选择性 → 10% 碳收率两输入实例，并拒绝跨点、不同窗口、分母未知或不兼容的计算；另外用有证据的设计前输入计算例单独测试 S8，不把反应结果声称为设计前可得。
- **IC-02 / 高：字段与论断证据闭包缺口。** 独立删除全部字段证据或论断证据后分别输出 `no FieldEvidence ACCEPTED True`、`no ClaimEvidence ACCEPTED True`。现存引用完整不代表必需边完整；单个 claim 的直接 evidence_ref 不能表达立场边。整改：明确 K0 子集哪些字段与论断要求边，并对缺失、错修订和不关联的边失败；正式发布还须接受审核摘要，此项不应被合成结构校验冒充。
- **IC-03 / 高：转引及许可闭包未能证明。** 修改断言类型为 reported_by_others 且不提供原始来源，输出 `reported_by_others no original source ACCEPTED True`；`design_eligible` 仅对选定 Observation 和来源的显式依赖遍历，不提供 Claim 知识来源过滤入口，未知转引不会默认隔离。将资产切换为 `redistributable_payload` 而没有包内载荷也输出 `redistributable no payload ACCEPTED True`。整改：建立转引来源已知/未知、越界及多跳反例并提供消费侧可调用知识闭包检查；区分结构检查和受众许可、解析通道或载荷实际核验，缺内容或未验证授权不能宣称可复核。布尔标记本身不是授权证据。
- **IC-04 / 高：正常入口复用尚未交付。** 模型放在 proposal 下，pyproject 设置 `package = false`，复跑需手工注入 PYTHONPATH；当前没有项目正常安装或 CLI 导入路径的验证。K0-03 可以随后实现入口，但冻结前应明确可安装/导入边界并提供不复制契约逻辑的接入及正常 CLI 用例。候选验证仅检查 IR 内 evidence ID 与来源引用，未验证 IR 资产与来源之间的所有权和实际资产哈希，需列明限界并补负例。
- **IC-05 / 中：条件化知识和身份表达不足。** KnowledgeCandidate 只有 predicate/status/stance，explicit 不要求具体条件；Claim 仅文本条件，没有条件轴、运算、组及参与者，无法验证 AND/OR 或未知条件匹配；Sample 用配方字符串和 batch 字符串，三条样本被创建并不证明来源内实验身份消歧。整改：对 K0 的可验证子集写明可表达/不可表达边界，增加明确、未知、不适用及冲突条件的匹配负例，证明同配方不同批次/试验不会被归并；若此轮不实现完整语义，不得宣称 S7/S6 完整通过。

其他注意：`validate_closure` 名称容易被理解为发布闭包，但未校验完整 manifest 文件、字段证据覆盖、审核摘要或权限。`refs` 依赖类型化解析，不能替代包级许可和实际字节核验。缺少时点字段默认未知的覆盖只针对该有限合成模型；模型的 Observation 对象级 stage 不足以证明所有消费字段的可用时点。正式发布及跨项目接口仍需独立审批和后续核验。
