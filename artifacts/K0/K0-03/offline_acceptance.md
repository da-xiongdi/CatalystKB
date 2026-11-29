# K0-03 工程初稿：未完成，禁止作为验收证据

这是合成技术预览，不是科研发布或人工审核。状态仍为 doing。依赖冻结合成夹具，尚不满足 K0-03 的完整要求。

命令（从项目根目录，目标目录须不存在）：

```powershell
.\.venv\Scripts\catalystkb.exe offline-run --output artifacts/K0/K0-03/preview
.\.venv\Scripts\catalystkb.exe validate artifacts/K0/K0-03/preview/package
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/offline
```

解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，uv.lock SHA256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。实际测试：3 passed；安装入口生成与验证成功。测试检查重跑字节一致、现有输出拒绝覆盖、损坏及缺失和额外成员拒绝、JSON 重复键拒绝。

输入 members SHA256 `491c3c67f84366fa5189549270765bac1eb9a2de2ca7f71752f4e5d8b4395396`；vocab SHA256 `d2f16c826d395adc64bb425a5d1b75e2e1ed1330e252933095fcd13252465c57`。输出 manifest SHA256 `84110d83dcde30cbdad417d550b6f2caec78f8e5b35ec23e799968811222ba9c`；IR `51fe6c30045aa02cc24f9de8f7588dfeec8fb88c9dc4d578781bf7eb19ac00db`；候选 `5cb54a54feee65af68af79b87ac9c16327d0074bf779afd623e3209302fb9770`。

未完成：SI 独立资产和输入 IR 文件、实际 provider 抽象与能力拒绝/异常、逐条候选失败隔离和审计、候选与交付成员的完整严格映射、软件级网络拦截测试、模拟中断、历史重放的对抗测试及资产登记校验。候选由夹具中的成员构造，`mapping.json` 仅列关联，并不证明完整映射；不得用此作为闭环通过。现有代码需工程审查及补充后重新验证。

补充：同路径重跑内容一致时复用，不同则拒绝且保留；词表版本与必需双通道类型检查已加入；模拟异常中断后临时目录被清理。更新后命令测试 4 passed in 0.74s，上方“3 passed”和“现有输出拒绝覆盖”为先前运行记录。

## 第二版执行记录（待独立审核与验收）

第二版替代上方初稿的未完成描述，但保留初稿及其历史输出以便核查。固定合成输入位于 `tests/offline/fixtures/`；IR 有正文跨页和单独 SI 资产。两通道固定模拟 provider 读取 IR 并返回候选；证据缺失、引用另一个已登记证据、结构错误、重复 JSON 键分别隔离，保留原始响应与错误。固定关系集的候选必须与观察或知识记录、指标、数值、条件、立场和证据匹配；仅表示合成预览关联，不是人审。IR 的证据和资产修订、哈希、来源、页码及模拟许可/可达状态须与成员登记一致。包使用冻结 `MEMBER_FILES` 和 `Manifest`，验查文件集合、指纹和引用闭包。存在相同预览时复用；不同内容拒绝覆盖。

```powershell
.\.venv\Scripts\catalystkb.exe offline-run --ir tests/offline/fixtures/ir.json --output artifacts/K0/K0-03/preview-v2
.\.venv\Scripts\catalystkb.exe validate-preview artifacts/K0/K0-03/preview-v2
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/offline tests/K0
```

实际结果：两条 CLI 命令退出 0；30 passed in 0.90s。新增反例包括两通道能力缺失、provider 异常、错误候选、实际 Python socket 连接尝试被拦截、模拟中断、内容不同重跑、损坏/缺失/额外成员、非法路径、词表版本、历史引用、以及重算 manifest 后模拟资产不可达或无权限。解释器和锁同上。

| 输入或输出 | SHA256 |
|---|---|
| `tests/offline/fixtures/ir.json` | `483638feba592cea3089245ee163000f94fb0d94f1903b0010e38db39368947b` |
| `tests/offline/fixtures/members.jsonl` | `9c16265ee1cfb61cd33373e854d2b0214793164244c5f1e1d772a159b76a4e4b` |
| `tests/offline/fixtures/provider.json` | `7a8849afa7cb1b977a93da77016b3a94c23c239400382dd73df99b087328e9d3` |
| `tests/offline/fixtures/vocab.json` | `d2f16c826d395adc64bb425a5d1b75e2e1ed1330e252933095fcd13252465c57` |
| `preview-v2/ir.json` | `2e69ed4f92b80a2709bd96c70cf7794fb69b5c1adec5d6f441acb62c5b08d528` |
| `preview-v2/candidates.jsonl` | `d22fef97a291b12943b13d9545c564167fcccd09e9b92da69cfad5178ce3a97e` |
| `preview-v2/package/manifest.json` | `eb87bf572125706d3881e213a0eda4f16ad79ae3e1663ddd71ca3c729c7530ae` |

边界：资产哈希和权限为固定合成标记，不代表真实文件或许可；知识 Claim 冻结契约没有 predicate 字段，因此 predicate 只与固定合成映射常量核对，不能证明一般语义等价。包 manifest 只覆盖契约成员和词表；候选、IR、隔离记录属于预览外层，`validate-preview` 做语义核对，外层不受 manifest 完整性保护。禁网措施拦截当前 Python 进程的 socket connect、connect_ex 和 create_connection，不是操作系统防火墙，也不覆盖外部进程或原生网络库。中断测试模拟 Python 异常，不能证明断电场景的持久化保证。正式发布、真实模型及真实审核均不在本任务中。


## 最终验收记录

主 Agent 从全新锁定环境完成正式入口复跑，独立交叉复验通过后登记 K0-03 子任务验收。34 项全量测试通过。下方链接的最终合成预览替代上面两个开发快照用于 M0。 [整改与复验](remediation.md) · [最终执行与指纹](../main_final_verification.log) · [最终 manifest](preview-final/package/manifest.json)
