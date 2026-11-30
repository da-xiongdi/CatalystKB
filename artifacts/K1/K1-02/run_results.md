# K1-02 逐资产执行记录

首轮批次及复现方式见 [环境与运行方法](environment_and_runs.md)。RSS 为采样值，墙钟时间并非硬件独占实验。

| 资产 | 引擎 | 退出 | 秒 | 进程树采样峰值 MiB | 输出 SHA-256 |
|---|---|---:|---:|---:|---|
| A01 | native | 0 | 0.235 | 60.8 | e038765f7d0a3afedef91927d12f5e607a7bec9e7548dd100e52e51bffdb7708 |
| A02 | native | 0 | 0.156 | 30.1 | d41a9004b7cd909bc60eaf51c9102ac111bc392597b21b079480a899f994ec1a |
| A03 | native | 0 | 0.234 | 52.8 | c820e48723c9d84f3ee5475133b4f042d866f0a2253431aca75752caa4d370cd |
| A04 | native | 0 | 0.188 | 48.7 | eca52a45b0b56b0770d128062dc8aeb511dd56b1245d6b3e7d5d44f7f076d9ad |
| A05 | native | 0 | 0.250 | 50.2 | 1f4aabf6db8a81f92da6a920ea9a5a29b5b63fda097baeaad6dc2f3d9e733eb3 |
| A01 | docling | 0 | 14.953 | 2082.2 | 977db4e8e3b5f92dbe19c9ebf3b6a45bdfbe27eccd294575bd02191fe980c3d7 |
| A02 | docling | 0 | 3.500 | 330.8 | 6da06dce433505823951fda150ca9549beb959a25792dd7d6a13e4bc6f53dc68 |
| A03 | docling | 0 | 12.515 | 1949.6 | 321d6273a0b1430ad6e138fc2acf31e65680fa109db78a35284ec1b5dc517b5c |
| A04 | docling | 0 | 17.750 | 1868.2 | 35cf695320e3ee27c7b27d633817fb40fece3207af4d035145be2b5570954c70 |
| A05 | docling | 0 | 11.375 | 1811.5 | 85929fc44bfb95d7190e42834cc3e5740a2e18c142319a1cec49b9a23096c724 |
| A01 | mineru | 0 | 135.109 | 3793.6 | ab9625d1c7cca2bdeb66af61d4ca8b98cbce51cf9f62f9e6f98085ab32f335bc |
| A02 | mineru | 0 | 1.843 | 112.4 | f7d1f738cc9afc9783e3b0b13d8704cfe5e7ba3b8801104c7890b33f946f5f18 |
| A03 | mineru | 0 | 84.812 | 3807.1 | 2c1ab722701097fd85d9596fb1f90034ba77c9e2460aca211c34817e09396570 |
| A04 | mineru | 0 | 120.344 | 4301.2 | d5d14caed4f7e8806c75150bfd80b523f6f1e9b5e4636bed56946907cb6f8f29 |
| A05 | mineru | 0 | 94.375 | 3417.0 | 11fc0e23314728c60652e0db4a89880930985ed9d96c0d3b3f1300a01ff45d92 |

重放批次：native `20261130T104435-19100`，Docling `20261130T104436-14840`，均五项退出 0，并运行内核对固定锚点 SHA、登记双哈希及字节数。native 五项输出哈希均一致；Docling A01、A02、A04、A05 一致，A03 的 SHA 不一致（328843 与 328842 字节）。递归比较仅表 0 首个定位边框左右坐标不同，其余 JSON 值一致。锚点命中是否变化须以独立评分为准。首轮 MinerU 已在运行内核对固定锚点，未进行此轮重放。

Docling 逐项日志均记录转换状态和错误数；退出成功不代表科研事实经核验。真实科研内容人工回查由用户负责。失败及中断记录见环境说明。
