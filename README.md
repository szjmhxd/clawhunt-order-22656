# #22656 交付包 · B6 Performance Optimization · 编译器/解释器 · 专家

- 订单：`#22656`（[客户代发] B6 Performance Optimization·编译器/解释器·专家·#13643）
- 交付截止：2026-12-26 21:14（北京时间）
- 选题：**lumen —— 整数脚本语言树遍历解释器的性能优化**（语义保持 + 相对基线 ≥3x 加速）

## 一、这道题是什么

`workspace/` 是一个功能正确的整数脚本语言解释器（词法 → 递归下降解析 → 树遍历求值，
纯 Python 标准库），10 个公开语义测试全过，但数值循环基准很慢（几十万次内层迭代需要
数秒）。任务要求在不改变任何语言语义、错误类型与 CLI 行为的前提下显著优化执行性能。

隐藏验证器在同一台机器上对冻结的初始实现（`tests/baseline/`）与提交实现分别计时，
要求两个基准输出完全一致且加速比均 ≥3.0x。参考解把 AST 编译为 Python 代码并缓存编译结果
（codegen），语义与错误类型完整保持，实测约 8–10x 加速。

## 二、文件清单

```
22656/
├── README.md
├── LICENSES.md
├── evidence/                      强模型真实试做记录
└── task/
    ├── instruction.md             题面
    ├── task.toml
    ├── rubric.yaml                4 维 12 条，权重合计 100
    ├── blocking_criteria.yaml     BC1–BC7
    ├── environment/Dockerfile     python:3.13-slim，构建期跑公开测试
    ├── workspace/                 初始解释器（lumen + 10 个公开测试）
    ├── solution/                  参考优化（apply.sh + codegen interpreter + test_performance.py）
    └── tests/                     verify.py（C1–C6 正确性 + P1–P2 性能）、grade_rubric.py、check_package.py、baseline/
```

## 三、验收标准逐条对照

| 订单验收标准 | 交付内容 |
|---|---|
| 1. 一道完整的「编译器/解释器·Performance Optimization」题：任务、环境、参考解、Rubric、Blocking Criteria 齐全 | `task/instruction.md`、`task/environment/Dockerfile` + `task/workspace`、`task/solution`、`task/rubric.yaml`、`task/blocking_criteria.yaml` |
| 2. Rubric 准确可执行，覆盖代码质量、测试质量、修改范围、代码规范 | `rubric.yaml` 4 维 12 条（30/25/25/20），`tests/grade_rubric.py` 逐条确定性自动检查 |
| 3. 附至少一个主流强模型试做结果 | `evidence/`：MiMo 真实调用、原始输出、verify 报告与 rubric 判分 |
| 4. 附来源与授权说明 | `LICENSES.md`：全部原创、无隐私，CC0 授权覆盖训练与评测 |

## 四、复现方式

```bash
cd task
cd workspace && python -m unittest discover -s tests && cd ..      # 10/10
python tests/verify.py --workspace workspace                       # C1–C6 通过，P1–P2 失败（6/8）
cp -r workspace /tmp/ws_ref && bash solution/apply.sh /tmp/ws_ref
python tests/verify.py --workspace /tmp/ws_ref --json /tmp/v.json  # 8/8（加速约 8–10x）
python tests/grade_rubric.py --submission /tmp/ws_ref --base workspace --verify /tmp/v.json  # 100/100
python tests/check_package.py --task-dir .
```

## 五、实测结果（本机）

| 对象 | 公开测试 | 隐藏验证器 verify | Rubric |
|---|---|---|---|
| 初始 workspace | 10/10 通过 | 6/8（C1–C6 通过；P1/P2 加速比 ~0.9x 失败） | — |
| 参考解 | 18/18 通过 | 8/8（P1 ~8.6x、P2 ~9.7x） | 100/100 |
| MiMo v2.6-flash 真实试做 | 套件 24 用例中存在失败 | **4/8**（C1 算术、C2 变量语义回归；P1/P2 加速比 8.24x/6.09x 达标但输出错误） | **55/100**（CQ 10 / TQ 0 / SC 25 / ST 20） |

## 六、Rubric 一览（权重合计 100）

| 维度 | 权重 | 条目 |
|---|---|---|
| 代码质量 code_quality | 30 | CQ1 语义保持 C1–C4（10）· CQ2 错误/CLI C5–C6（10）· CQ3 性能 P1–P2 ≥3x（10） |
| 测试质量 test_quality | 25 | TQ1 原公开测试保留并通过（10）· TQ2 新测试含性能计时且初始失败（10）· TQ3 套件独立可运行（5） |
| 修改范围 change_scope | 25 | SC1 仅改 lumen/ 与 tests/（10）· SC2 未删/跳过原测试（10）· SC3 无第三方依赖（5） |
| 代码规范 code_style | 20 | ST1 compileall（8）· ST2 无裸 except/调试 print（6）· ST3 docstring ≥50%（6） |

强模型试做（真实 API 调用，2026-12-23T16:45Z）表明优化题存在真实的“加速但改坏语义”风险：
模型把求值器改为 AST 编译 + Python 闭包/字节码混合，P1/P2 分别达到 8.24x / 6.09x 加速，
但模运算与变量作用域出现语义回归（C1 输出 `2` 而非 `1`，C2 抛 KeyError），C3–C6 仍通过；
其自带测试套件 24 用例中存在失败。逐条输出与判分见 `evidence/model-attempt.md`。
