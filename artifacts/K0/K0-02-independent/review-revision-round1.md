# K0-02 revision 独立复验（首轮）

结论：固定版尚不建议冻结供合成 K0-03；整改后须对新指纹回归。原报告保留。模型 SHA256 `231f304b208b37170094f0b4ea8c65cb6cfb6f2b52cc290db8f428072d024459`；测试 `34f5b724595f93e4a324d493ab94468ba48a98c6cc6d50ac07e82ba2eefb1253`；members `491c3c67f84366fa5189549270765bac1eb9a2de2ca7f71752f4e5d8b4395396`。

运行项目 `.venv\Scripts\python.exe`，设置 `PYTHONPATH=artifacts/K0/K0-02/revision/src`；原测试 9 passed in 0.11s。另运行 `rechallenge.py`，逐项输出见 `rechallenge-output.txt`。旧版五项挑战均拒绝（缺字段证据、缺论断证据、跨工况、转引无原来源、不可支持的 redistributable 资产）；基线接受，合成 K0 非正式发包。

仍有阻碍：

- **R1 高**：S6 派生校验仅核角色字符串，不核指标定义及输入不同；`fake conversion metric ACCEPTED` 和 `same observation twice as two roles ACCEPTED`。20% 同一观测两次产生 4% 伪收率。`bounded input treated as exact ACCEPTED` 显示上限也被当作精确值计算。须校验指标语义、独立输入和限定符，或正确传播限定符，再增加相应反例。
- **R2 高**：`availability dangling evidence ACCEPTED`：通用 refs 未遍历字典，字段可得性证据引用可指向不存在的修订而结构闭包通过。须遍历并测试缺失/错修订以及消费入口失败。
- **R3 高**：`reported claim owner as original ACCEPTED`：转引的 SourceDependency 指向论断自身来源即可满足原来源存在检查及来源过滤，不能证明独立上游。应拒绝自身来源冒充上游，未知原来源须隔离；如跨版本同族政策尚未确定，明确限制与反例。

接口边界：模型仍为合成子集；真实授权/载荷核验、正常 CLI 和实际包校验由 K0-03 验收，不能把布尔标志视为真实权限证据。当前 condition_matches 只做精确字符串匹配，不实现条件数值或 AND/OR 推理。S8 的计划温度单位及限定符还需检查。环境锁未在此复验中重新同步。
