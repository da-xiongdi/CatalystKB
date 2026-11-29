# K0 集成独立审核：初审快照

日期：2026-11-29。审核者未编写被审代码。范围为合成 K0，未接触真实文献、旧库或真实 API。初审结果：不建议以此快照通过 M0；同 ID 不同包及预览外层拒绝记录不受验证，Windows junction 可穿出包边界。最终 M0 验收由获准机制决定；整改后须重新审核。

## 复现与观察

- `uv run --offline --no-sync python -m pytest -q`：30 passed，见 pytest.txt；解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`；uv.lock SHA256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。
- 已安装入口按任务指定输入执行 offline-run、validate-preview、validate，均退出 0；输出见 run.log、preview.log、validate.log。注意 run/rejected.jsonl 后被反例故意改写。
- `uv run --offline --no-sync python artifacts/K0/integration-independent/challenge.py`：完整命令、输出、指纹见 challenge-output.txt。只增加 vocab 合成字段，两次构建的 manifest 哈希分别 eb87bf572125706d3881e213a0eda4f16ad79ae3e1663ddd71ca3c729c7530ae 与 b6ced3a50b356c2b4c5606e53e5ee26c3ce9edd1893cbf95316ab7bd70d7f2a4，release_id 均为 38783506-c207-53d2-a44b-c974108bc0ac；修改 rejected.jsonl 为非法文本后 validate-preview 退出 0。重复合法 experiment 候选退出 1，无输出包，但 stderr 为 traceback。
- Windows junction：复制 run-mod 为 junction-run，将 package/vocab 移至 junction-vocab，运行 `cmd /c mklink /J "D:\work\CatalystKB\artifacts\K0\integration-independent\junction-run\package\vocab" "D:\work\CatalystKB\artifacts\K0\integration-independent\junction-vocab"`；`Path.is_junction()` 为 True、`is_symlink()` 为 False，validate-preview 退出 0。其路径和包内容由 junction 指向包外。

## 检查范围与限制

已阅读 K0 计划、冻结、前次独立结论、K0-03 证据、代码及测试。代码检查和测试覆盖双通道、跨页及独立 SI 合成登记、错误候选隔离和重复键、包成员集合与哈希、引用闭包、同路径重跑与异常清理。测试对两通道模拟 Python socket 连接失败；这不是系统级禁网，不覆盖外部进程或原生网络库。模拟异常不证明断电恢复。合成资产哈希、可达性和权限不代表真实许可；候选映射不是人工核验，合成预览不是科研发布。正式科研许可、独立真值、真实模型与下一阶段授权未在本次验证范围内。

上述结论指初审快照，整改后的结论需独立复测。任务台账当时 K0-03 doing、M0 pending；未修改共享台账。
