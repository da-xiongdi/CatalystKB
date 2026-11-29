# K0-02 revision_next 独立复验

结论：**可冻结用于限定的 K0-03 离线合成子集**，依赖主 Agent 固定并集成下列版本；不构成真实发包、许可核验、Cat_AI 兼容或 M0 验收。原报告及首轮复验保留。此复验不作用户最终验收。

指纹核对：`changes.patch` SHA256 `1126d9e644c286de3a9535630ebf3ec343bcc4b431f1de64b3735c8bcb850235`；`contracts.py` `83d672b214f9a71913ac5850287d170396f2aac957b3b9bb5eeef76b4f5cbaf5`；`test_contracts.py` `37169c224e22e87939f5eb1ed45636cb4865bc24d6c89e4b3f2a7ef006a13fa6`；夹具使用上一轮固定 members `491c3c67f84366fa5189549270765bac1eb9a2de2ca7f71752f4e5d8b4395396`。

实际运行项目 `.venv\Scripts\python.exe artifacts/K0/K0-02/revision_next/run_tests.py`：12 passed in 0.65s。独立将固定 contracts.py 复制至本目录 `nextsrc/catalystkb/contracts/__init__.py`，设置 `PYTHONPATH=artifacts/K0/K0-02-independent/nextsrc` 运行 `rechallenge.py`；完整输出见 `rechallenge-next-output.txt`。基线通过，原五个挑战以及指标冒充、同一观测双角色、限定符被当精确值、同源冒充转引来源、可得性证据悬空均被拒绝；计划温度百分号单位及上限值也被拒绝。

保留边界：条件匹配仅限合成字符串精确匹配；授权和可达布尔值仅为合成模拟。来源版本不同不足以证明真实来源独立；正式来源族、许可、受众访问、证据及审核须后续核验。正常安装、CLI、实际包哈希和失败隔离需在 K0-03 集成后按该任务验收；不得将本报告当作其通过证据。未重建依赖环境。
