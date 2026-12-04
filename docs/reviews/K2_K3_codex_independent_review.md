# K2/K3 Codex 工程独立审核

2026-12-01。只读核对 `src/catalystkb/prototype_codex.py` 与 `tests/offline/test_prototype_codex.py`，未访问 Codex/Responses 私有运行目录、真实片段或候选。以下是工程审核，不构成科研内容核验。

## 发现

1. **历史修订重放受后续 align 文件影响。** `prepare` 每次根据 `align.result.json` 是否存在动态选择初始修订。若已 stage 或完成 verify，之后出现 align 结果，重放旧 verify 时将重建为指向 align 的任务，与先前冻结任务不符；correct 及后续链也受影响。应固化每个任务引用的父修订，或在 verify 冻结后禁止引入 align，并覆盖该顺序的合成回归。
2. `align` 只校验原始任务字节并将原提取结果原始字节纳入父哈希；不对该结果执行 `validate_result`，也不把原候选放入 align 载荷。若该步骤意图是独立重新提取，应明确命名和约束；若意图对已有候选做对齐，当前并未提供候选。此项需结合设计意图确认。

## 核验与局限

- 初始化通过 Responses 冻结清单重算，并对固定授权摘要进行精确比较。任务固定包含摘要、源投影、阶段和父摘要；后续重放重建任务并校验字节，结果经现有确定性验证。哈希链不是防止本地有权写入者改写整套记录的签名。
- verify/reverify 载荷使用候选位置引用，不包含先前核验结论；correct 载荷按设计接收候选和核验意见。独立性依赖实际执行席位与调度，代码本身不能证明不同审验者独立。
- CLI 重放剔除结果正文后输出检查和哈希；异常使用固定诊断。检查字段中的记录标识和列索引仍属于允许公开范围的判定事项，应依运行权限管理。
- 项目解释器执行 `PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider tests/offline/test_prototype_codex.py -q`：**1 passed**（0.12 秒）。该合成测试覆盖审验载荷隔离、候选变化后冻结任务不匹配；尚未覆盖完整纠错链及上述后置 align 场景。

## 科研核验

本次未读取真实资料，未检查提取准确性、遗漏、科学解释、来源许可或人工真值。工程结果不能替代独立原文核验和阶段验收。

## 父修订修复复验（2026-12-01）

`initial_at_review` 读取已冻结 verify 任务的父摘要，并在经重放校验的 extract / align 中寻找匹配；correct 也使用该固定父项。代码核查确认后置 align 不会自动改变 verify 的父修订，若原父内容变化且无匹配修订则拒绝。合成定向命令 `PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider tests/offline/test_prototype_codex.py -q`：**1 passed**（0.12 秒）；测试覆盖后置 align 后重复 stage verify 保持一致及原父结果变化后拒绝，未单独构造完整 verify 结果和 correct/reverify 链。原发现 1 针对此问题关闭。

主 Agent 说明 align 绑定原提取原始字节以保留技术修订前失败证据，科研核验仅使用校验通过的候选；依此设计，原发现 2 作为已解释的设计选择保留，不再作为缺陷。科研准确性未在本次审阅。
