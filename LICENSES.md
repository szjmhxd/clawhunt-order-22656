# LICENSES.md — 22656 交付包来源与授权说明

## 代码与素材来源

- `task/workspace/lumen/`、`task/solution/lumen/`、`task/tests/`、`task/solution/tests/`
  下的全部源码（Python 标准库实现的整数脚本语言解释器 `lumen`、优化参考解、
  隐藏验证器、判分脚本与性能回归测试）均为 **原创** 编写，未复制或改编任何第三方项目代码。
- `task/tests/baseline/lumen/` 是本交付方初始实现的冻结副本，仅用于隐藏验证器在同一台机器上
  测量基线耗时，同样为原创代码。
- `task/instruction.md`、`task/rubric.yaml`、`task/blocking_criteria.yaml`、`task/task.toml`、
  `task/environment/Dockerfile` 及本包说明文档均为原创撰写。
- `evidence/` 下的模型试做记录由本交付方在自有环境中真实调用公开商用模型 API 生成，
  输入仅为本题自创的题面与初始代码，不包含任何真实用户数据。

## 数据与隐私

- 题包中不包含任何真实生产数据、真实个人资料、有效凭证、密钥或第三方隐私信息；
  所有示例程序与基准均为虚构的整数计算。
- 不包含任何第三方图片、音视频、字体、词典或其他需另行授权的素材。

## 授权范围

- 本题包及其中全部原创代码与文本以 CC0 1.0 Universal（公有领域贡献）许可发布，
  允许任何个人或机构用于学习、修改、再分发、AI 模型训练与评测，无需署名。
- 题包仅依赖 Python 标准库与官方 `python:3.13-slim` 基础镜像，不引入任何第三方 Python 依赖。
