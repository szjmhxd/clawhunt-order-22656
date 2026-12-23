# 任务：优化 lumen 解释器性能（Performance Optimization）

## 背景

`/workspace` 下是整数脚本语言 **lumen** 的解释器（`lumen/lexer.py`、`parser.py`、
`interpreter.py`、`cli.py`）：词法分析 → 递归下降解析 → 树遍历求值。
功能完全正确，`python -m unittest discover -s tests`（10 个公开测试）全部通过；
但解释器的树遍历求值非常慢：数值循环基准（约数十万次内层迭代）需要数秒。

你的工作是在**完全不改变语言语义、错误类型与公开 API/CLI 行为**的前提下，显著提升
`lumen` 的执行性能。

## 必须先读

- `README.md`：语言规范、`execute/compile_source/run` 接口与 CLI 行为。
- `tests/test_language.py`：语义基线（10 个公开测试，必须原样保留并通过）。
- `lumen/interpreter.py`：当前的低效实现。

## 必须满足的要求

1. **语义完全保持**：`README.md` 描述的全部语言行为不变 —— 整数运算与优先级
   （`|| &&` 比较 `+ -` `* / %` 一元 `- !` `**` 右结合 括号）、`/` 向下取整、`%` 与之一致、
   `**` 指数必须为非负整数、`let`/`set`（`set` 未声明变量报错）、`repeat`（次数求值一次且必须
   为非负整数）、`if/else`、`#` 注释、`print` 输出顺序、逻辑运算短路、比较/逻辑结果为 `1`/`0`。
2. **错误类型保持**：词法/语法错误抛 `LumenSyntaxError`，运行时错误（未定义变量、除零、
   负指数、非法 repeat 次数等）抛 `LumenRuntimeError`，都必须是 `LumenError` 的子类，
   不得泄漏 `ZeroDivisionError`/`KeyError` 等原生异常。
3. **接口与 CLI 保持**：`from lumen import execute`、`lumen.compile_source`、
   `lumen.run` 仍可用；`python -m lumen run <file>` 逐行打印输出，出错时向 stderr 输出
   `lumen: error: ...` 并返回非 0 退出码。
4. **性能目标**：隐藏验证器会在同一台机器上，把提交实现与冻结的初始实现（基线）在相同的
   循环基准程序上分别计时（只计 `execute` 调用时间）：输出必须与基线完全一致，
   且两个基准（中等与较大循环规模）的加速比都必须达到 **3.0 倍以上**。
   任何合法优化手段都可以（字节码虚拟机、AST 编译为闭包/Python 代码、常量折叠等），
   仅使用 Python 标准库。
5. **测试**：在 `tests/` 中新增测试（例如 `tests/test_performance.py`），至少包含：
   - 语义/错误回归断言（覆盖循环分支、幂、短路、错误类型等）；
   - **性能基准断言**（计时并断言快于阈值，使该测试在初始实现上失败、在优化后通过）。
   `python -m unittest discover -s tests` 全部通过。
6. **修改范围**：只允许修改/新增 `lumen/` 与 `tests/` 下的文件；不得改 `README.md`、
   `pyproject.toml`、`tests/test_language.py` 的已有测试（不得改名/删除/skip）。
7. **代码规范**：仅标准库、无第三方依赖；`python -m compileall -q lumen tests` 通过；
   无裸 `except:`；库代码（除 `cli.py`/`__main__.py`）无调试 `print`；模块与公开 API 带 docstring。

## 验收方式

- 隐藏验证器以子进程运行：正确性组 C1–C6（算术、变量与错误、循环分支、短路、错误类型、CLI）
  在初始与优化后都必须通过；性能组 P1–P2（基线对比计时）在初始上必须失败、优化后通过。
- 评分 rubric 见题包 `rubric.yaml`（代码质量 30 / 测试质量 25 / 修改范围 25 / 代码规范 20）。
- 完成后请确认 `python -m unittest discover -s tests` 通过。
