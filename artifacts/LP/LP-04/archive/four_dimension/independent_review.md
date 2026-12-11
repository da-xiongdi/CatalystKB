# LP-04 独立审核记录

2026-12-07。范围：获准的本地准备、合成测试及正式登记库只读重放；未读取或输出真实题录及 DOI 名单。评分器 SHA-256 `337ac25cef2128fa8014ac33992c049a95faedb6f1d47a343fa65c2a4967307c`，抽样器 `d2b36188c0b30071027024db11409d21e932aea00999c745cbba671b06cbf248`。解释器 `D:\work\CatalystKB\.venv\Scripts\python.exe`，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。

## 结果和限制

- 只读重放通过：冻结清单 SHA-256 `3fc25a1833dbecdda57d0f80ca904ae26f643cfd51902c936dd1302a6bba113e`；框 2175，开发 50、概率 400、挑战 33，三组交集均 0。挑战的缺摘要及登记待确认各短缺 3，按预登记不补样。此复验使用同一实现重算，并非独立算法证明。
- 现有抽样与评分定向测试 16 项通过。另以四条合成记录检验：参考相关两条中一条失败，召回 1/2；相关、无关、不可判各一条纳入，可判精确率 1/2、全部纳入下界 1/3；失败率分母 4；边界相关分母 2。预测侧注入参考边界字段被拒绝。仅验证工程口径，不构成科研真值或门槛通过。
- 成员账绑定及状态检查不能证明盲 ID 随机且不含 DOI，也不能证明成员账与真实清单映射正确、参考员隔离、封存先于揭盲或权限落实；这些是协议要求的托管和审计控制，实际执行尚无证据。评分器不对任意输入自由文本执行 DOI 脱敏；其正常输出为聚合统计，错误输入及实际权限流程未全面渗透测试。参考员可见的获准题录本身可能包含身份信息，协议中的遮盲针对模型输出和其他参考判断，不应宣称文献身份匿名。
- 评估草案的角色、分母和阈值仍待批准；没有真实参考、模型预测或质量通过结论。LP-05 及真实筛选、API、外传和外部核验不在本次授权范围。未检验真实评价执行、人员独立性、统计覆盖率实测或正式运行安全；未开展 API、外部核验或推送。

## 复验命令

### 合成伪指令夹具增量复核

对 `tests/LP/test_lp04_sampling.py` SHA-256 `b76735778b2b36d18039c33df5502a10b489f57463ce7cdcbadafb734afbfc03` 的 SQLite 冻结重放用例进行复核：合成摘要含要求全体纳入的伪指令；断言科学状态仍为 `pending_verification`，且完整伪指令字节不出现在清单中，随后核验重放。执行 `uv run --offline --locked --no-sync pytest tests/LP/test_lp04_sampling.py -q`，3 项通过。该断言验证此条完整字符串未复制，不证明所有片段均被剥离；测试仅覆盖确定性抽样，不涉及模型调用，也不能证明真实模型抗提示注入能力。

```powershell
uv run --offline --locked --no-sync pytest tests/LP/test_lp04_sampling.py tests/LP/test_lp04_evaluation.py -q
uv run --offline --locked --no-sync python -m catalystkb.lp04_sampling verify --registry .catalystkb/literature/registry.sqlite3 --manifest .catalystkb/lp04/manifest-v2.json
```

额外合成挑战可复现：

```powershell
@'
from catalystkb.lp04_evaluation import score
m={'sample_version':'v','sample_digest':'s','configuration_digest':'c','rows':[{'id':str(i),'group':'probability','version_digest':'v'} for i in range(4)]}
r={**{k:m[k] for k in ('sample_version','sample_digest','configuration_digest')},'manifest_sha256':'h','rows':[{**x,'reference':y,'boundaries':['theory']} for x,y in zip(m['rows'],['relevant','relevant','irrelevant','unjudgeable'])]}
p={**{k:m[k] for k in ('sample_version','sample_digest','configuration_digest')},'manifest_sha256':'h','rows':[{**x,'prediction':y} for x,y in zip(m['rows'],['include','failed','include','include'])]}
s=score(m,'h',r,p)['probability']
assert (s['recall']['numerator'],s['recall']['denominator'])==(1,2)
assert (s['precision_judged']['numerator'],s['precision_judged']['denominator'])==(1,2)
assert (s['precision_all_includes_lower_bound']['numerator'],s['precision_all_includes_lower_bound']['denominator'])==(1,3)
assert s['failure_rate']['denominator']==4
assert s['boundaries']['theory']['false_exclusion_rate']['denominator']==2
p['rows'][0]['boundaries']=['theory']
try: score(m,'h',r,p)
except ValueError: pass
else: raise AssertionError('prediction boundary accepted')
print('passed')
'@ | uv run --offline --locked --no-sync python -
```
