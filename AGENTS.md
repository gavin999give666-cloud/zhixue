# 挚学（BuddyMatcher）项目记忆

## 仓库信息

- GitHub 仓库：https://github.com/gavin999give666-cloud/zhixue
- 远程 origin 已配置为该地址（本地不在 PATH 中的 git：`C:\Program Files\Git\cmd\git.exe`）

## Git 提交约定（重要）

- 本项目用于软件著作权申请，为规避 AI 生成特征，`commit message` 长度**不得超过 10 个字符**。
- 由 `commit-msg` 钩子强制校验（`.githooks/commit-msg`，通过 `core.hooksPath` 生效），超长提交会被拦截。
- 请使用人类常见短描述风格，例如：`改登录bug`、`加话题审核`、`修专注计时`。
- 若钩子未生效，检查：`git config core.hooksPath` 是否为 `.githooks`。

## 项目要点

- Django 5.2 单体应用（应用包 `zhixue`，业务应用 `xueban`），Session 鉴权 + 全 JSON 接口。
- 功能：搭子匹配（真实脱敏图书馆数据评分 + 画像多维匹配）、私聊与 AI 助学、学习小组、话题/帖子广场、资源站、专注计时与成长轨迹四图表（纯 SVG 自绘）、管理看板。
- 测试：`conftest.py`（Session 鉴权夹具，已禁用 ratelimit）+ `xueban/tests/` 38 项冒烟测试，`python -m pytest -v` 全绿。
- 软著口径：软件全称建议统一为「挚学大学生学习搭子智能匹配平台 V1.0」，页面避免出现 v2 等版本字样。