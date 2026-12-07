# LP-03 独立只读工程审核

2026-12-04。角色：独立审核，Terra High。范围仅限离线合成夹具。未访问正式登记库、真实文献或网络，不代表用户验收。

审阅 `AGENTS.md`、任务台账、文献池协议、LP 计划、`screening.py`、`screening_run.py` 及合成测试。当前 LP-03 为本地离线开发。LP-04/05 的科研质量与正式筛选须分别授权。审核代码 SHA-256：screening.py `74be2cf8803aad04983066d0890ed5ffca86fb31f7a2ad51f9600ffbcc591f9d`。screening_run.py `2e63b88c9069c450071df6545768117419400faea0deef6eb2d3f3741ef95ed0`。

初审发现 Windows `LK_LOCK` 长时间持锁会在有限系统重试后报错。主 Agent 修改为仅在锁竞争时使用非阻塞重试。复验使用两个本机 Python 子进程、临时锁文件，第一个持锁 12 秒，第二个在 12.1 秒取得锁。该项在所测环境下解决。测试限于锁级挑战。完整并发运行故障注入尚未测试。

静态检查发现身份、精确 Unicode 引文、范围和分部标识校验。同一分部四维决定 include，硬反例逐部决定 exclude，缺摘要阻止自动排除，LP-02 冲突阻止 DOI 纳入。失败尝试及快照留存，重试有界，中断计数并续跑，旧运行可只读重放。上述为代码与合成测试范围内的工程判断。结构定位不能证明引文语义或模型实际可靠性，协议将其交由 LP-04 独立评价和 LP-06 复核。不能将这些结果作为人工真值或正式运行许可。尚未独立测试完整进程并发、中途系统崩溃、真实模型或科学召回率。

复验命令：`uv run --offline --locked --no-sync pytest tests/LP/test_screening.py -q`，21 passed in 0.58s。实际解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`。依赖锁 `uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。无真实 API 调用。结论供主 Agent 集成。任务验收由用户或获准机制负责。

## 最终变更复核

复核提示词明确“至少一个”同部分四维合格即可建议纳入，与 `judge` 的 `if included` 一致，允许多个合格部分。不改变先前说明的语义判断限制。合成回归对两个冲突版本分别断言 include/exclude、原文引文绑定和 DOI uncertain。对两版本技术失败仍保护为 uncertain。固定 prompt 与输入、响应 schema 分别与运行代码比较。上述变更范围内未发现进一步可操作问题。

最终定向命令 `uv run --offline --locked --no-sync pytest tests/LP/test_screening.py -q`：22 passed in 0.58s。解释器与依赖锁同上。最终 SHA-256：

- `src/catalystkb/screening.py`: `b4ef6dd69a2e70e47477240b5d91ab312afc5c37f06630c9e973b7b93ac5f921`
- `src/catalystkb/screening_run.py`: `2e63b88c9069c450071df6545768117419400faea0deef6eb2d3f3741ef95ed0`
- `tests/LP/test_screening.py`: `7af77e6c5a761d8eeca9cab700fb797b9caaeb6b7545ff01c776d74d784597ca`
- `artifacts/LP/LP-03/screening_prompt.txt`: `2c2009ac5ab096e2e5c8d344cd32dc953a3603e47f7a8689bcea1b71785f45ff`
- `artifacts/LP/LP-03/screening_input.schema.json`: `1e242c3908e436856258943a8b6da5a7ce349a9504a093b530ba0f3779539400`
- `artifacts/LP/LP-03/screening_response.schema.json`: `19db8f5bdae6cdec88d233c54bb3daf98e38d0ed000411d2562242d8f444328f`

本次仅限合成夹具和离线检查，未运行真实文献、API、科学语义评测或新并发故障注入。用户验收仍待进行。
