# lumen — 小型整数脚本语言解释器

`lumen` 是一门仅处理整数的小型命令式脚本语言，包含词法分析、递归下降解析与树遍历求值，
纯 Python 标准库实现。

## 语言规范

- 值：任意精度整数（无布尔独立类型；比较与逻辑运算结果为 `1` 或 `0`）。
- 字面量：十进制整数。
- 变量：`let x = 表达式` 声明/赋值；`set x = 表达式` 修改已声明变量（未声明则报错）。
- 语句之间不需要分隔符，换行与空白等价；`#` 到行尾为注释。
- 运算与优先级（低 → 高）：
  1. `||`（短路，结果 1/0）
  2. `&&`（短路，结果 1/0）
  3. 比较 `< <= > >= == !=`（结果 1/0，不可连写）
  4. `+ -`
  5. `* / %`（`/` 为向下取整除法，`%` 与之一致；除数为 0 报错）
  6. 一元 `-`、`!`（逻辑非，结果 1/0）
  7. `**`（右结合，指数必须为非负整数）
  8. 括号 `( )`
- 语句：
  - `let NAME = EXPR` / `set NAME = EXPR` / `print EXPR`
  - `repeat EXPR { STMT* }`：`EXPR` 须求值为非负整数，重复执行块
  - `if EXPR { STMT* } else { STMT* }`（`else` 可省略）；条件非 0 为真
- 错误：全部为 `lumen.errors.LumenError` 的子类：
  `LumenSyntaxError`（词法/语法错误）、`LumenRuntimeError`（未定义变量、除零、负数指数、
  非法 repeat 次数等）。

## Python API

```python
from lumen import execute
output = execute("let x = 1\nprint x + 2")   # -> [3]
```

`compile_source(source) -> 可执行程序对象` 解析源码；`run(program) -> list[int]` 执行程序。

## CLI

```bash
python -m lumen run program.lum
```

逐行打印程序 `print` 的输出；出错时向 stderr 输出 `lumen: error: ...` 并返回非 0 退出码。

## 测试

```bash
python -m unittest discover -s tests
```
