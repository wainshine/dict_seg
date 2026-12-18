# AGENTS.md — dict-seg Agent 准则

> 文档ID：`dict-seg-AGT-001`｜状态：生效 v1.3｜归属：主会话｜生效：`2026-12-01`（v1.3 修订 2026-12-18）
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
2. Git 边界（D-032/D-033）：只禁 `pull`/`push`/`reset`/`checkout`/改历史；本地 `add`/`commit` 允许（作者 `yiAgent` + `AI-Harness`/`AI-Model` trailer）；不要求 GitHub CLI，GitHub Desktop 可用；pull 不是 commit 前置。新编码任务默认 `feat/`/`fix/` 短分支；存量 review-1213/review-1214/review-1218 整改经业主授权可在本地 `main` commit（不 push），不追溯改写历史。
3. 不伪造证据：“已验证/已修复”必须附可复现命令与真实输出；没跑就写“未验证”。
4. 只改任务声明范围；不顺手重构/格式化；范围外问题只记录上报。
5. 单一事实源：版本源是 `pyproject.toml`，`dict_seg/__init__.py::__version__` 是发版时同步的副本；列/排序/失败语义只写 [CONTRACTS.md](./CONTRACTS.md)。
6. 破坏性操作（删数据、批量覆盖、改历史、改 remote）命中即停，走人工确认。
7. 文档与代码不一致即缺陷；改 CLI/输出/常量时同批同步 README/CONTRACTS/CHANGELOG。
8. 自服务回执（D-031/D-005）：本轮 review-1218 回执落 `audit/review-1218/AUDIT-RECEIPT.md`；证据内嵌回执，不新建 `audit/rNN/evidence/` 逐项小文件；历史 `audit/r01`、`audit/review-1213`、`audit/review-1214` 只追加不覆盖；自审不替代 L2。

## 3. 必须停下来问的 5 类

1. 需求歧义（两种理解均合理且现有文档无法裁决）；2. 破坏性/不可逆操作；3. 对外发布/发版；4. 隐私合规；5. 跨仓架构取舍。除这 5 类，自己决策并继续。

## 4. 验证命令

```bash
bash scripts/check.sh                                        # 门禁：pytest 全量，退出码 0 即通过
python3 -c "import dict_seg; print(dict_seg.__version__)"    # 期望 1.4.1
python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json --history  # 治理自检（只读）
git status --porcelain                                       # 交付前必须为空
```

## 5. 交付自检

- 改动在范围内，`git status` 无意外文件；门禁通过。
- 行为/格式变更已同步 [CONTRACTS.md](./CONTRACTS.md)、[README.md](./README.md)、[CHANGELOG.md](./CHANGELOG.md)。
- [HANDOVER.md](./HANDOVER.md) 五段已刷新（状态快照/待办/决策与坑/验证命令/下一步第一个动作）。
