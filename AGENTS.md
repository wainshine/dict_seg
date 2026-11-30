# AGENTS.md — dict-seg Agent 准则

> 文档ID：`dict-seg-AGT-001`｜状态：生效 v1.0｜归属：主会话｜生效：`2026-12-01`
> 适用范围：任何 Agent（DSH / OpenCode / ZCode / 子智能体）在本仓工作。**开工前先读完本文件。**

## 0. 你所在的位置

- 本仓职责：批量中文分词 + 词频统计（CLI `dict-seg` / `dict-seg-merge` 与 Python API）。不做词典治理，不改上游语料。
- 上游 `dict_build_py` → **本仓** → 下游 `dict_ner`；对外契约见 [CONTRACTS.md](./CONTRACTS.md)。
- 只在本仓写；`../yiAgent` 与其他项目仓只读；业务数据/语料只读，不移动、不删除。

## 1. 必读顺序（不得跳读）

1. 本文件 → [HANDOVER.md](./HANDOVER.md) → [CONTRACTS.md](./CONTRACTS.md) → 目标模块与测试。
2. 改代码前先跑通 [HANDOVER](./HANDOVER.md) §4 验证命令；未读 HANDOVER 不改主流程代码。

## 2. 硬纪律（违反即回滚并上报）

1. 凭据/密钥/真实个人隐私数据永不入 git（含历史）；不确定先停。
2. 不 `git push`、不新建/切换分支、不 `amend`/`rebase`/`force push`/重写历史；提交只在本轮授权范围内执行。
3. 不伪造证据：“已验证/已修复”必须附可复现命令与真实输出；没跑就写“未验证”。
4. 只改任务声明范围；不顺手重构/格式化；范围外问题只记录上报。
5. 单一事实源：版本源是 `pyproject.toml`，`dict_seg/__init__.py::__version__` 是发版时同步的副本；列/排序/失败语义只写 [CONTRACTS.md](./CONTRACTS.md)。
6. 破坏性操作（删数据、批量覆盖、改历史、改 remote）命中即停，走人工确认。
7. 文档与代码不一致即缺陷；改 CLI/输出/常量时同批同步 README/CONTRACTS/CHANGELOG。

## 3. 必须停下来问的 5 类

1. 需求歧义（两种理解均合理且现有文档无法裁决）；2. 破坏性/不可逆操作；3. 对外发布/发版；4. 隐私合规；5. 跨仓架构取舍。除这 5 类，自己决策并继续。

## 4. 验证命令

```bash
bash scripts/check.sh                                        # 门禁：pytest 全量，退出码 0 即通过
python3 -c "import dict_seg; print(dict_seg.__version__)"    # 期望 1.4.1
git status --porcelain                                       # 交付前必须为空
```

## 5. 交付自检

- 改动在范围内，`git status` 无意外文件；门禁通过。
- 行为/格式变更已同步 [CONTRACTS.md](./CONTRACTS.md)、[README.md](./README.md)、[CHANGELOG.md](./CHANGELOG.md)。
- [HANDOVER.md](./HANDOVER.md) 五段已刷新（状态快照/待办/决策与坑/验证命令/下一步第一个动作）。
