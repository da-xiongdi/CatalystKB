# K4-02 语料准入与角色边界

2026-12-01 · 先导用途为核对正文所报告的事实和作者论断，并模拟本地科研探索的处置。冻结协议为 `k4-quality-0.1`。下列两篇正文是本轮唯一科研原文。物理页按 PDF 页序计数。 [准入配置](evaluation_config.json) · [冻结摘要](freeze.json) · [K4-01 预登记](../K4-01/cohort.json)

| 来源 | 署名与定位 | 结论 |
|---|---|---|
| A01 | Tangsheng Zou、Thaylan Pinheiro Araújo、Mikhail Agrachev、Xiaoyu Jin、Frank Krumeich、Gunnar Jeschke、Sharon Mitchell、Javier Pérez-Ramírez，DOI [10.1016/j.jcat.2024.115344](https://doi.org/10.1016/j.jcat.2024.115344)，物理第 9–11 页。 | 登记修订重放与原件 SHA-256、IR 修订一致，PDF XMP 同时含登记 DOI 与 CC BY 4.0。第 9 页 `#/texts/116` 有既往报告标记，涉及该标记的外部原始实验及其数据依赖未闭合，保留正文归属并隔离独立性断言。 |
| A03 | David Kordus、Simon Widrinna、Janis Timoshenko、Mauricio Lopez Luna、Clara Rettenmaier、See Wee Chee、Eduardo Ortega、Osman Karslioglu、Stefanie Kühl、Beatriz Roldan Cuenya，DOI [10.1021/jacs.4c01077](https://doi.org/10.1021/jacs.4c01077)，物理第 3–8 页。 | 登记修订重放与原件 SHA-256、IR 修订一致，PDF XMP 同时含登记 DOI 与 CC BY 4.0。第 4 页 `#/pictures/11` 无可绑定图题，图未入包。第 5 页所指 SI 未入包，依赖该材料的量值和身份保留缺口。 |

用户对本阶段的限定授权与正文许可分别核对。获准材料使用 DOI 标示来源，保留 CC BY 4.0 标识，登记了裁切与 IR 转写。图像载荷限两处原表裁片。正文内疑似第三方数据、关联数据档案、SI 及范围外页的许可和来源关系均保留边界。图表重用筛查按本批指定页运行，无对外传播原图、全文或私有底稿。 [授权记录](../../../docs/decision_log.md#k4-01-验收与-k4-02-执行授权) · [CC BY 4.0 条款](https://creativecommons.org/licenses/by/4.0/)

36 对短表行按原列顺序比较标准化文本及两列以上的数值组合，精确碰撞均为 0。指定页中 7 个达到尺寸阈值的嵌入图像对象在两篇之间无字节指纹重合。PDF 原生文本在 A01 第 9 页命中一次既往报告标记，A03 指定页零命中，正文和图题没有命中所筛的复印、改编或经许可转载措辞。矢量重绘、重新编码图像、重表述既往数据及未显明的共享底层实验仍属未查范围。K4-01 历史长文本筛查的 11,759 对、零命中另作版本证据。本轮未再次取用 A02、A04、A05 的科研内容。两个 DOI 族分别储存与计数，相关数据和派生材料未进入独立确认性分组。共享实验结论限指定页内可识别的联系。 [准入程序](prepare.py) · [K4-01 筛查](../K4-01/frozen_quality_protocol.md#来源族准入与隔离)

托管人仅将同一冻结投影交给独立 Luna 席位。人审参考封存在项目忽略目录，与模型载荷分开。隔离按独立会话与获分配路径执行，共享工作区的操作系统权限未另作分割。模型预训练、前期解析探针及两条用户既有建议值曝光按各自范围保留。评分席位使用隐去方案字母的判定账，参考层保持分列。
