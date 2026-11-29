# K0 集成独立审核：整改复验

2026-11-29；独立复验未编写被审源码，保留初审 `review-initial.md`。以 `recheck-hashes.txt` 中源码与锁指纹为复验快照，解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，锁 SHA256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。脚本 `recheck.py` 和 `recheck-output.txt` 记录每条实际命令、退出码、错误及所有正常产物指纹。

- 全量 `uv run --offline --no-sync python -m pytest -q`：34 passed，退出 0。
- 安装入口指定 fixture 和 IR 的两次不同目录构建与同目录再运行均退出 0；16 个文件逐项 SHA256 一致。`validate-preview` 和包 `validate` 均退出 0；正常包 manifest SHA256 `e5b5283bf63d93cce9ed253ec915b7846f77ed291b594da4f08e00600e357322`。
- 仅改变合成词表附加字段，发布 ID 从 `528f80c4-a645-52c3-a44e-33f80b5e2c19` 改为 `987f4ee2-5731-5720-b5a0-acfee32a27ab`；两次成功。
- 重复有效 experiment 候选被逐条隔离，拒绝记录含原始响应、通道、序号和原因，两条好候选保留且预览验证通过；实际非空 rejected 文件被篡改或删除后验证均退出 1。
- Windows 包内 vocab junction 指向包外时 `is_junction=True`、`is_symlink=False`，预览验证退出 1，错误为 linked member。
- 页码改为 999，CLI 退出 1，stderr 为可解析 JSON，含 command、code 和 detail；未生成输出。

上述检查解决初审所列具体问题。建议主 Agent 结合 K0-01、K0-02、K0-04 验收记录及授权复核，按合成 K0 范围提交 M0 验收；本报告不是 M0 批准或下一阶段执行授权。审计文件为本地未签名指纹清单，支持意外修改检测，不证明对同时修改内容与清单的对抗性真实性。软件禁网仅覆盖被测试的当前 Python 进程 socket，异常清理不证明断电持久性。模拟资产可达/许可不证明真实文件或许可，合成映射不构成人工核验或正式科研发布；真实数据、模型和科研评估另需授权与后续验证。
