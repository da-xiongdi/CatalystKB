# LP-03-R1 独立只读审核

2026-12-07 · `gpt-6.1-terra` / `high` 复用 `/root/screening_plan_review`。范围为冻结协议和制品、实现、授权台账及合成回归。无私有题录输入。 [送验](screening_validation.md)

| 发现 | 处理证据 |
|---|---|
| 中。原兼容测试从当前实现创建四维库，不能直接证明历史已完成库回放或原版本中断续跑。 | 主 Agent 用 Git 基线代码产生两类旧库，验证现版只读回放和原实现续跑。审核席用独立临时库复验旧冻结版本生成的完成结果，确认 `INDIRECT_ROUTE`、结果和库指纹保持一致。中断链路由主 Agent 复验。 |
| 低。合成正例预填各维度 finding，无法检验模型理解题录的准确率。 | 送验报告限定结论为确定性层测试，LP-04 正式评价负责模型识别。 |
| 低。早期决定中的待批状态可能与后续授权混淆。 | 在早期决定标注当时状态并链接后续批准。 |

审核席只读复算协议指纹及 Prompt 和两份 Schema，确认与实现吻合。审查确认三维响应取消独立路线字段，逐部分和题录版本验证生效，V1 冻结制品有现有回归覆盖，运行入口仅接受 `MockProvider`。独立复验结论限离线送验范围。

## 补充送验独立审核

2026-12-07 · `/root/lp03_r1_review`，启动回执配置 `gpt-6.1-terra` / `high`。范围为最终集成差异、历史 Git 冻结代码和合成夹具。审核席只读，未接触私有材料。 [补充送验](screening_validation.md#2026-12-07-补充送验)

初审命令 `uv run --offline --locked --no-sync pytest -q -p no:cacheprovider tests/LP/test_screening.py tests/LP/test_screening_v2.py`，64 项通过（2.15 秒），无跳过。V1/V2 冻结 Prompt 和两份 Schema 与对应实现一致，三维协议规范化哈希一致。审查覆盖同部分 D1–D3、引用及缺摘要、Review 和实测 K2、DOI 阻断、有限重试、V2 中断恢复、历史 V1 完成与中断库回放和原版本续跑。未发现阻断离线送验的缺陷。

V2 汇总复核 `judge` 产物的内容身份，拒绝只替换映射键的错绑。正常运行器从经过校验的响应生成映射。结论适用于该入口和只读历史回放。数据库篡改认证与任意外部结果导入无对应受审接口。科学合成 finding 由夹具给定，模型识别质量待 LP-04 正式评价。真实题录模型和运行端 API 调用均为 0。

同席复验 12 项通过（1.04 秒），无跳过。覆盖旧结果改键、旧新响应串用、错绑写前拒绝、深层 JSON 有限重试、判定异常传播、同库幂等、三维断点恢复及 Git 基线的 `INDIRECT_ROUTE` 历史回放。复算的最终判定代码、运行器和协议指纹与送验表一致，两个版本的 Prompt 与输入/响应 Schema 均与实现匹配。未发现新增缺陷。 [冻结指纹](screening_validation.md#2026-12-07-补充送验)

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
uv run --offline --locked --no-sync pytest -q -p no:cacheprovider `
  tests/LP/test_screening_v2.py::test_v2_aggregate_rejects_rekeyed_v1_result_but_accepts_failure `
  tests/LP/test_screening_v2.py::test_contract_hash_and_response_isolation `
  tests/LP/test_screening_v2.py::test_wrong_contract_is_rejected_before_writes `
  tests/LP/test_screening_v2.py::test_v2_deep_json_is_invalid_response_and_retried `
  tests/LP/test_screening_v2.py::test_v2_judgement_recursion_error_propagates `
  tests/LP/test_screening_v2.py::test_versioned_runs_retry_replay_and_independence `
  tests/LP/test_screening_v2.py::test_v2_interrupted_run_resumes_without_repeating_completed `
  tests/LP/test_screening_v2.py::test_git_baseline_v1_synthetic_replay_and_resume
```

## 三维默认入口独立审核

2026-12-07 · 续派 `/root/lp03_r1_review`，原启动配置 `gpt-6.1-terra` / `high`，只读审核默认入口、V1 显式调用、历史回放及 LP-04 旧清单兼容。两个筛选测试文件 64 项通过。审核发现缺少合成旧实现指纹分支及篡改拒绝测试，主 Agent 补测后同席复验 `uv run --offline --locked --no-sync pytest -q -p no:cacheprovider tests/LP/test_lp04_sampling.py`，3 项通过（0.35 秒），未发现新增问题。审核确认历史实现指纹与 Git 基线一致，旧清单重放比较完整规范化内容。审核使用合成数据，未访问私有材料。后端 Token、缓存及席位耗时未提供。
