# LP-04 V3.1 全池执行

2026-12-10 · 用户批准按已冻结的 `lp-screening-3.1` 配置对余下 44 批、440 个真实题录版本执行遮盲预测，每版最多两次，本轮最多新增 880 次启动。首批 10 条使用原封存回件。概率组目标 400 条，挑战组目标 50 条。正式评分待独立参考封存后执行。 [本轮授权](../../../../docs/decision_log.md#lp-04-v31-余下全池执行授权) · [首批报告](v3_1_prediction_probability_001.md)

## 执行门禁与恢复

启动时核对项目规范、当前计划、授权、任务台账和先前报告。Git 基线 `01e888c978e5d106008aca1069556bc001aea5f3`，工作区已有未提交改动。解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python 3.12.13，`uv.lock` SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。

当前 VS Code 扩展的 CLI 先于冻结 CLI 被定位。标准 `verify` 和首批 `replay` 初次均退出 1，报 `prepared file differs or is absent: manifest.json`。逐项诊断显示配置重建差异仅在 CLI 路径和二进制指纹。工作区依赖锁、协议、Prompt 和冻结相关源码指纹均匹配。通过 Marketplace 的 OpenAI Codex Windows x64 扩展 `26.1201.41126` 恢复原路径下的 CLI 及所需邻接文件，CLI 为 `0.174.0-alpha.17`，SHA-256 为 `c6daa68b459c8065c5b44209be4cdf3863e4faafa9a82de95e9f46a9cc732b4c`。运行进程使用临时 PATH 优先定位冻结 CLI。 [Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=openai.chatgpt)

下载原件留存在本批私有根目录 `openai.chatgpt-26.1201.41126-win32-x64.vsix.gz`，SHA-256 为 `e416e0b19b5141a7ac9eb33eb73d6587054eb6b3cf177b6d252c3842b02d6602`。 `uv lock --offline --check` 与 `uv sync --offline --locked --check` 均退出 0。V3.1 协议、预测回执与 V2 重放相关的定向离线测试通过 32 项，耗时 9.90 秒。

```powershell
$pin = "$env:USERPROFILE/.vscode/extensions/openai.chatgpt-26.1201.41126-win32-x64/bin/windows-x86_64"
$env:Path = "$pin;$env:Path"
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 verify
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 replay --batch probability-001
```

恢复后两条命令均退出 0。计划指纹为 `0d33b89c7b2764dbfece55b3bbc0fe4b6f011288ca94556f196e9e0b97d9a6c2`。45 份批清单的文件指纹与计划逐份一致。首批运行 ID `623f0ca7c9fe1e8c37787352b144ecf44b45518c538878873d64c47dcf729a3e`，数据库 SHA-256 `8c96d856ab3e6ae1d03998f6a210814429ad6cab86cd2e98d37b38f823c6dba0`。首批只读重放纳入 5、排除 5、待确认 0、技术失败 0、重试 0。按版本指纹与 V2 首批配对得到保持排除 5、保持纳入 2、待确认转纳入 3。

## 批次调度

| 调度席 | 冻结批次，步长 10 | 批次 | 版本 |
| --- | --- | ---: | ---: |
| A | `challenge-001` 至 `challenge-041`，`probability-011` 至 `probability-171` | 22 | 220 |
| B | `probability-181` 至 `probability-391` | 22 | 220 |

两组互斥，覆盖首批以外全部计划批次。每席逐批调用 `uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 run --batch <批次名>`，报告命令退出、运行状态和时间。运行库、尝试回执及调度日志保存在私有 `.catalystkb/lp04/round-3d-supplemental-v3-1/<批次名>/`。

北京时间 09:50，A、B 各有 5 批封存，新增共 100 条。A 已封存全部 50 条挑战样本，独立审核席开始复算该组和科学边界。两席继续执行余下概率批。

北京时间 10:47，A、B 各有 10 批封存，新增共 200 条。挑战组标准只读重放及独立复算完成，纳入 37、排除 13，50 次启动、完成及验证均可追溯。 [独立审核](v3_1_full_pool_independent_review.md)

北京时间 11:46，A、B 各有 15 批封存，新增共 300 条。当前继续执行 A 组 `probability-111` 和 B 组 `probability-331` 起的余下概率批。

## 全池标准只读重放

两个调度席各 22 批均返回 `complete` 和退出码 0。本轮新增执行从北京时间 08:50:16.715 首次启动至 13:04:20.498 收到末条尝试回执。标准全池重放在 1.197 秒内退出 0，输出一条计划回执和 45 条逐批回执。

```powershell
uv run --offline --locked --no-sync python -m catalystkb.lp04_predict_v3_1 replay --batch all
uv run --offline --locked --no-sync python .catalystkb/lp04/round-3d-supplemental-v3-1/summarize_v31.py
```

| 样本组 | 版本数 | 纳入 | 排除 | 待确认 | 技术失败 | 重试 | 失败尝试 | 未完成尝试 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 概率 | 400 | 299 | 97 | 3 | 1 | 5 | 6 | 0 |
| 挑战 | 50 | 37 | 13 | 0 | 0 | 0 | 0 | 0 |
| 全池 | 450 | 336 | 110 | 3 | 1 | 5 | 6 | 0 |

450 个冻结版本指纹各有一个可重放的最终处置，未处置版本 0。历史首批 10 次启动，本轮新增 445 次，消耗新增上限 880 次中的 445 次。各版本至多两次启动，455 次启动均有完成和用量回执。全池 6 次失败均为响应身份与冻结版本不符，分布于 5 个版本。4 个版本在第二次尝试通过校验，`probability-071` 的 `10.1016/j.cattod.2024.114710` 连续两次失败，最终保留 `failed`。其余 4 个重试版本的批次为 `probability-171`、`probability-191`、`probability-281` 和 `probability-311`。调度无服务额度暂停，无须恢复投递。

## V2 → V3.1 标签转移

按 `input_sha256` 一一配对同组同 DOI 冻结题录。450 个版本全部匹配，其中 245 条保持标签，205 条标签变化。V2 采用此前封存的引文复核版预测，快照为 `.catalystkb/lp04/round-3d-evidence-full-450/replay-20261208T161051968119.json`，SHA-256 为 `5dce15166fc6c99dda614b0813e66537760c5f5837600360d72aea3207495943`。

| 样本组 | V2 处置 | V3.1 纳入 | V3.1 排除 | V3.1 待确认 | V3.1 技术失败 |
| --- | --- | ---: | ---: | ---: | ---: |
| 概率 | 纳入 | 151 | 6 | 0 | 1 |
| 概率 | 排除 | 11 | 64 | 2 | 0 |
| 概率 | 待确认 | 136 | 27 | 1 | 0 |
| 概率 | 技术失败 | 1 | 0 | 0 | 0 |
| 挑战 | 纳入 | 18 | 0 | 0 | 0 |
| 挑战 | 排除 | 2 | 11 | 0 | 0 |
| 挑战 | 待确认 | 17 | 2 | 0 | 0 |
| 挑战 | 技术失败 | 0 | 0 | 0 | 0 |
| 全池 | 纳入 | 169 | 6 | 0 | 1 |
| 全池 | 排除 | 13 | 75 | 2 | 0 |
| 全池 | 待确认 | 153 | 29 | 1 | 0 |
| 全池 | 技术失败 | 1 | 0 | 0 | 0 |

## 证据

下列文件位于私有 `.catalystkb/lp04/round-3d-supplemental-v3-1/`。标准 CLI 输出与汇总中 45 批的运行 ID、库指纹、处置和用量完全对应，新增 44 批的运行 ID 与各自的调度结束回执一致。

| 文件 | SHA-256 | 内容 |
| --- | --- | --- |
| `replay-all-20261210.jsonl` | `0ecdadf55dfc9cd95c453a3d82241af834cde3b006ceef1c4d8f22388417ac97` | 标准只读重放的完整输出 |
| `full-pool-evidence-20261210.json` | `0f63a82e0c91d07c314b27f5c33063925fa11f7d3a732429cea3b4d72b34efaf` | 逐库与清单指纹、逐版本最终处置和 V2 配对、逐次用量、失败与重试 |

全池独立复算结果见 [独立审核](v3_1_full_pool_independent_review.md)。资源见 [用量汇总](v3_1_full_pool_usage.md)。

## ??????

| ?? | ?? | ?? | ??? | ???? | ?? | ?? | ?? ID | ? SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| challenge-001 | 7 | 3 | 0 | 0 | 10 | 0 | `06fbffdea458580c8c23ed2b0e82d4ca2baf528da8ab637ceb2ddb7cc95ea716` | `29e7fdf2ab1f488e7cbf8b53ed851776c7467076f3b4209cc8ddc5b835c0da3d` |
| challenge-011 | 9 | 1 | 0 | 0 | 10 | 0 | `dd00b6ddb038fa82c9c8f631746b40e9c22913c01705aef928c6861138933c22` | `b00a3d57c05f0531752e2e07b5c8d9d79ee05a29c1ac459694f13d0d64912c55` |
| challenge-021 | 5 | 5 | 0 | 0 | 10 | 0 | `c44a85480a33d5a3ef8f769dcaa7f04aa1f40f4b11e5dcabf99eac9dba6d6cb1` | `be0153b04f4c5d8377cca78c80767b1a409d129e157aebc77cf551de8951ff03` |
| challenge-031 | 8 | 2 | 0 | 0 | 10 | 0 | `5696f1107b2b7c8cc57c6fc6ace473917bca8d6a1f03404878fffc5c0d9b3c93` | `319e6bf0116057b7c7c7f99fdd4213cf2df0aaff45bbc9dad34f3ce3f6e6f4ae` |
| challenge-041 | 8 | 2 | 0 | 0 | 10 | 0 | `20ed3f8388b1dcd5ae174b7885f5d239631f8f7c64268d00ce83793d34cfdad0` | `f0cf2d18d90492aa0be251c167a876b331fff85cd46180dcd41a053c8482d6c3` |
| probability-001 | 5 | 5 | 0 | 0 | 10 | 0 | `623f0ca7c9fe1e8c37787352b144ecf44b45518c538878873d64c47dcf729a3e` | `8c96d856ab3e6ae1d03998f6a210814429ad6cab86cd2e98d37b38f823c6dba0` |
| probability-011 | 10 | 0 | 0 | 0 | 10 | 0 | `9e1104a0eaa63f740eed20b7d2851581a3c105f9806d9b9388ef1154512d059a` | `94cb2d410b83cb9408f93dbe8655ddb14b8d097ff956854d8ff0e37e2cdc9633` |
| probability-021 | 6 | 3 | 1 | 0 | 10 | 0 | `ffd951b412ccd13156818b029500700dbccc5b9cec95a79d82b996394dd1c5a6` | `0b559f2a9babe69355d30d01c9abaaae280fea2d64bba913a774376e106d5e8a` |
| probability-031 | 9 | 1 | 0 | 0 | 10 | 0 | `f51b89374ca3590ac54d15349aac7d8543d28e6b145f40e81864c190094030b5` | `4452d89bb218aa190c83e3a058545669503ae69381e632f5cc0265a5770d4a2c` |
| probability-041 | 7 | 3 | 0 | 0 | 10 | 0 | `9afee3ba0fc40c62fd4e46e886d194b2dc7f1575cdfa4fd3f5805f2762a0ab65` | `cbf1d0457c2668047a5b587b672d06ed4ebac019aaf19275b478e9e52bab805d` |
| probability-051 | 9 | 1 | 0 | 0 | 10 | 0 | `f3d2cde58d1199afefdd4d5de112d448d90cc7abb75d5acc35cb8bf39738714f` | `8eaf9fbe07f7325ac463e233cf77667b605dfb4c755cc953758200f9058fa8c8` |
| probability-061 | 9 | 1 | 0 | 0 | 10 | 0 | `1a0ac7e9f23fd32feeb65499eabbb14eb83a33d8f85f829c8f277109b04a8657` | `f496d03b0ebcffea091312076a9a4e0cfddfd165a8ee214315d05495d6793de3` |
| probability-071 | 6 | 3 | 0 | 1 | 11 | 1 | `b441c418c1796ab2c956a761b65c495f4a534ecbed6ef56f8d8e48578d2f938d` | `ffaa57c90e249e48e5350b1a509fdb6082e1f5744d383eb1eca80a5ff4a066e3` |
| probability-081 | 6 | 4 | 0 | 0 | 10 | 0 | `b0e123588383f0c275dbf8aa7e099973ae56481cdebab2d360aa3eef170f9c39` | `53003a0e74700ef4407662e042fdc8006ffd4a2a9240a2a940cb01fa1310438c` |
| probability-091 | 9 | 1 | 0 | 0 | 10 | 0 | `1b72aa43b66262f22106f846666a5efb25052bbe6019111eff06f91d2df2d163` | `f54a38b2cfa93e25f79a9ce59bd3309eeef1fed8c86c625f1dcc9daed8ed0043` |
| probability-101 | 6 | 4 | 0 | 0 | 10 | 0 | `7f12e6e25981c672f22fb5d5195291741c357ee196fbe9cb9873110fd2e4bc93` | `18131d8ea7331fb9a112b79ae195bb69f761a29426749a129d374e6feb13ab30` |
| probability-111 | 7 | 3 | 0 | 0 | 10 | 0 | `d857cc351bea3a5f64d2b62297fe3c27ceb006cc6e84245a7d963b5f7d208573` | `ebf2d58b5cced32cc5230172b96aa2fe3377bf8d8a71367db70712c1f6b01d3a` |
| probability-121 | 8 | 2 | 0 | 0 | 10 | 0 | `268469f6514fd1358efafc84c09585c40d03ec105461ec5c314d00f78dd39774` | `a559313f3cb7cca130a030a5f61c4f7bbc2a921bf8c67a61415dc0ad1ec9462c` |
| probability-131 | 8 | 2 | 0 | 0 | 10 | 0 | `9854a43072c8a8efde64ac8392fa19bc6e9658a68f363635386aa2d0009a6cfe` | `e5a9294cbece272f7a6bab5ac5ba3f48491ce31aacadc080febe4d048dbea5a5` |
| probability-141 | 9 | 1 | 0 | 0 | 10 | 0 | `bcabeac76bc9e53a6780f6dcadb97a381fe2cd8051858eed85f104cc8809ab35` | `60e823aec61497c17efee993d407b9d5330720a07a8ae5334f449a29e321ae05` |
| probability-151 | 4 | 5 | 1 | 0 | 10 | 0 | `f051b48d7f2fc12713086bce4c3c1bfc26b46847260ada33f917b0efeef1b1b3` | `230023b51f1053115a23b99eb79a530e8503b6485fd3d7b2a8554adeebbd0ec9` |
| probability-161 | 8 | 2 | 0 | 0 | 10 | 0 | `e682abbde9f37c780c9eb9bf2cc38642fd702d07fb9246ea054a44a465c8ff72` | `5755cba8c66c29d4da4cd44d78e92fa25f2989b3b1db6b24c6e6cf1f3ac87553` |
| probability-171 | 7 | 3 | 0 | 0 | 11 | 1 | `98cae0edea16530bf6c069e01761f3f3cf8bd95a6fad121eb93038e08af34878` | `48f40e1b9da5cea08589777bdb508006ef19bbe9435ae2a0c15e75ba6d988f4d` |
| probability-181 | 8 | 2 | 0 | 0 | 10 | 0 | `892dac8905e538171ff85ff9ef3e02035e370c58204b98554dd1dcd1664a4698` | `ff1dc438d6c1d1814304909a5b20ea869cb1622ac28c3f5ca213420a0c940f2e` |
| probability-191 | 7 | 3 | 0 | 0 | 11 | 1 | `4a4056d04eb1fd512d3eae5d89bf96e9531e27f79aa837c5440373210127053e` | `4aa7fd93779ce7bc96f828f63d7250ec9e8d932c47e6ce7534fb948b0331ca54` |
| probability-201 | 7 | 2 | 1 | 0 | 10 | 0 | `989ca79461f3281add27834715520c666b49e6a9f69eb8b9f1621ee08c6477f4` | `c2b3d129ed9ac6d4ef75a98147cb6c9c9d64459be7c1cda9c7101a0502f33690` |
| probability-211 | 8 | 2 | 0 | 0 | 10 | 0 | `1f0739ca9f4a866b7beff36a645f26ef86047afc47f6996b36d5e5394fe032e5` | `68b6a64bacad52bc0975d9f69d7e8b4147cd996a423b5c2ab3c114d178a617da` |
| probability-221 | 7 | 3 | 0 | 0 | 10 | 0 | `74bb7f9b05f93a689be2736517f6eca9d021aaa26a4439e5493c42cb99c7e905` | `7bb5cee4bfbe540dfdfa31efd4bd88d6169fd26c0b4a9a4e99ee3e38bc623020` |
| probability-231 | 6 | 4 | 0 | 0 | 10 | 0 | `5a14de29630dad6d1dca43384108fc1fa36966ed80a371383eb7349a7f0fa52e` | `2f614c7461f8f7afe7e18b08a132a033259fca0c3b75a1667bd5dcec945a868c` |
| probability-241 | 6 | 4 | 0 | 0 | 10 | 0 | `e04fce4ead444844e46b49a60a24c75fa13cddf91af1573f188a5f4f8766e783` | `a72a5f484a9ef6fd24975069d09eadb0cbcad25f2e1ae8cd5ff928fdae90abb4` |
| probability-251 | 9 | 1 | 0 | 0 | 10 | 0 | `8087446dc67c3cd2531bcf94da255cd7e003d387f5f715fe48c2e111a16f9f70` | `996589a5458b1ba2d703835123285acec3fc25e90de3ffd9bd5082077eb22946` |
| probability-261 | 7 | 3 | 0 | 0 | 10 | 0 | `9da4e3863e90ec56b7c91a408a32d03eb0edd1787944b87e80da0af484819594` | `bfefa6e23185a54ae175fa84b30dd37f15fb9a1c939b6681a00c7b2cd187ef79` |
| probability-271 | 7 | 3 | 0 | 0 | 10 | 0 | `ec2a214381fbb5838fb56bb2c35a96bd2a852c1cc360fbaf2f3130ecc84e7215` | `7665a13b2a18df3c25dae3e670aac6250fabe036f642da6dbc6df28887276090` |
| probability-281 | 7 | 3 | 0 | 0 | 11 | 1 | `e57def822906ebaafe762943e6c3caf646714d6ab75ed22ea4b52a03554cd212` | `a2de66365366a5b0f67014a3a91b2eda37ec50728936531fc4d99de82381b9ee` |
| probability-291 | 10 | 0 | 0 | 0 | 10 | 0 | `9e572cf82ffa556f65106f81e03825d69af76b6fd932a648685ef140d5067dfe` | `ae734baec466e34a2886d7073bf95155705ec0b636d9cccd770bf01fb9594628` |
| probability-301 | 7 | 3 | 0 | 0 | 10 | 0 | `55f2b7d6853d52bbb3e2d0051528c3bdbffda0f901cc1aedf16c4920db45d0a2` | `564a31913d0ba591aeaf71dea7cf1ea2270a2b2b47165f7294b96fc351b484b3` |
| probability-311 | 7 | 3 | 0 | 0 | 11 | 1 | `44af88311fbeefd3e86863e482c30e1b61d69a3f14e69554b6c0ec4fc95919ff` | `70a29b6223f7666e5e6e8de44ed5b90de80bf839b1387303677ca0f448811406` |
| probability-321 | 9 | 1 | 0 | 0 | 10 | 0 | `32a0104a971278ae65e749a2602a820316ca9db8f62f94342e6f2a8d1be793a4` | `656c2698783cd81c62c2ffdf5a2ca077a0714162db11fc1f677e4c9c06b68790` |
| probability-331 | 8 | 2 | 0 | 0 | 10 | 0 | `b93e26361642847eddc8379cd85ed578ba29f6c582488d29373a66086507bbc9` | `83eff2c7b7710759124251f4007c19b6d3fe12ff64791fba0e9714bbd3ae78ac` |
| probability-341 | 9 | 1 | 0 | 0 | 10 | 0 | `4951679d605213fd3b27669d0fe20f48e6e052ed3653c1d5bc6a881adff5d48f` | `e361f68753773182096ba9ebbed8d01778b8a4a7293b23fb6de64ddaa768ad14` |
| probability-351 | 6 | 4 | 0 | 0 | 10 | 0 | `b3fea9a779280111c1dcdd35bca2f0ce2c60819b7a987ec2dac8553645835127` | `f84d08e6ee3d348d360f8c303bf1ab5a2fa89db6481a491d6c8e7eaeba1fe76a` |
| probability-361 | 9 | 1 | 0 | 0 | 10 | 0 | `871aeaad6482f061da48679b5ee8f3803d7e7ca08586f757df6057bbb19f7b0b` | `7fc505142f1010fe4af409b1757b30b694c52f030cd72cee816aed612e9dad56` |
| probability-371 | 6 | 4 | 0 | 0 | 10 | 0 | `8b35b3d1417909cde0c5ae43ac29853a7ddeb73497d9729b065a3da8b0ee2d7f` | `29ef6dbe2c2db549f3d4f40f7e036c57d371df6a1efea8ad4b28b79fe799dd0c` |
| probability-381 | 9 | 1 | 0 | 0 | 10 | 0 | `86b164d1f174f8f937b3287223c1c08d05cfdbb6d2328fd7bf63c0a38895a951` | `1d32bc9bd3e8534f9ba5452c02a6acf71f328e967790b231eb4f8bfbd39c8919` |
| probability-391 | 7 | 3 | 0 | 0 | 10 | 0 | `920f66ce2a3f76e6c5c292dd34f7881c934110456f0c439b7319c748219d884f` | `98e25ca1a63dac6ef505a80d42d20afaf32c9978b64b1ef6e4052819b444e3d5` |
