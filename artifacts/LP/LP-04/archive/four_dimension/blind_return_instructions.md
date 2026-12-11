# LP-04 托管与回收说明

包目录为 .catalystkb/lp04/blind-v1，使用仓库的项目 uv 环境。custody 下的文件用 Windows 当前账号 DPAPI 加密，保留在本地。使用创建包的 Windows 账号及可访问原 DPAPI 配置的环境复验，备份时同时保留该账号解密能力。加密文件存在及哈希一致可作为封存证据，人员权限和实际交接另由托管人核实。

1. 先执行 verify 并核对 quality_evaluation.md 中的指纹。为每名获准参考员分别复制 reviewer-A 或 reviewer-B 完整目录。仅交付本人的三份文件。保留初始目录中的空模板，参考员在其副本中填写。用本地账户或现有获准的本地隔离方式交接。托管人记录角色、时间、交接目录的指纹、权限核对结果。题录可自然显示文献身份。
2. 分别以 A、B 回收 UTF-8 CSV，先保存到 Git 忽略的私有本地目录，例如 .catalystkb/lp04/inbox。执行 receive 验证并封存原始字节，把人数、计数、输入和封存指纹记入事件记录。不完整、错绑或重复 ID 的回传会拒收。已封存的原始输入同字节可重放。更改已封存参考须留存原版并另行登记版本与变更授权。
3. 两份参考封存后执行 adjudicate。标签或边界集合不一致时生成 adjudicator 目录。该目录只交给独立盲裁员，含争议条目的题录和 A、B 判断。用相同方法记录交接并以 C 回收裁定。证据不足允许裁为 unjudgeable。零分歧时直接进入下一步。
4. 执行 finalize 对账并封存最终参考，保留 A、B 原件和 C 裁定。判定一致时最终封存使用 A 的证据，B 的原始证据仍可独立回查。每次操作记录时间、操作者角色、结果、指纹及异常。拥有解密权限的托管人保管事件记录并在获准揭盲前核对封存时间及权限。未来获准实际筛选后，将封存参考与独立冻结的运行配置、成员账原始 SHA-256 和预测绑定，然后按获准质量政策评价。

从仓库根目录运行：

    uv run --offline --locked --no-sync python -m catalystkb.lp04_blind verify
    uv run --offline --locked --no-sync python -m catalystkb.lp04_blind receive --role A --file .catalystkb/lp04/inbox/A.csv
    uv run --offline --locked --no-sync python -m catalystkb.lp04_blind receive --role B --file .catalystkb/lp04/inbox/B.csv
    uv run --offline --locked --no-sync python -m catalystkb.lp04_blind adjudicate
    uv run --offline --locked --no-sync python -m catalystkb.lp04_blind receive --role C --file .catalystkb/lp04/inbox/C.csv
    uv run --offline --locked --no-sync python -m catalystkb.lp04_blind finalize

获准的模型回件使用 `finalize-model`。从 [质量报告](quality_evaluation.md) 取原执行回执 SHA-256，作为已登记的基线传入。入口重放原模型回件及复核修订，验证原件、盲裁包、模型执行回执、复核回执和修订版的绑定。封存路径为 `custody/model-reference.dpapi`，协议为 `lp04-model-reference-1.0`。人工一致和模型裁定逐行标记来源，模型行同时标明是否属于本轮复核范围。相关性疑点在封存中单独登记，所涉标签保留原裁定。`evaluation_use` 记 `pending`，参考的评价用途由用户批准。相同输入可只读复验现有加密封存并返回同一指纹。

    uv run --offline --locked --no-sync python -m catalystkb.lp04_blind finalize-model --original .catalystkb/lp04/inbox/C-ai.csv --execution .catalystkb/lp04/model-adjudication-v1/execution.json --revision .catalystkb/lp04/inbox/C-ai-v2.csv --review .catalystkb/lp04/boundary-review-v2/review.json --execution-sha256 6d72399d3475f6926f13345a7c11c992d03cb32630fa7d58088bccf0c33010e3
