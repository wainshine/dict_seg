# HANDOVER — dict-seg 代际会话交接

> 文档ID：`dict-seg-HO-001`｜状态：生效｜归属：主会话｜生效：`2026-12-01`
> 更新：`2026-12-13 21:25`｜更新者：lead（DSH 主会话，review-1213 自审）｜会话类型：主会话（自审/自修/自验）
> session-id：`未暴露（DSH Web 会话不提供稳定 ID）`｜goal：review-1213 存量治理自审/自修/自验并交付统一回执｜下一步执行者：主会话（收口）/审计会话（L2 复验）
> writer/until：`lead（DSH）` / `2026-12-13 23:59`｜known_gaps：Big5 检测失效、`python3 -m dict_seg` 无模块入口调用、`_sort_by_freq_final` 未登记 `_running_sorts`（见 §3.2）
> audit-round：`2`｜audit-baseline：`643d6e8`（review-1213 自审对象 commit；W1 派发单原件已移入治理仓 Git 历史 `28f1333^:reports/w1-dispatch/dict_seg.md`）
> 关联：[README](./README.md)、[AGENTS](./AGENTS.md)、[CONTRACTS](./CONTRACTS.md)、[CHANGELOG](./CHANGELOG.md)、[audit/r01](./audit/r01/AUDIT-RECEIPT.md)、[audit/review-1213](./audit/review-1213/AUDIT-RECEIPT.md)

## 1. 状态快照

| 项 | 值 |
|---|---|
| 当前版本 | v1.4.1（唯一源 `pyproject.toml`；`dict_seg/__init__.py::__version__` 为副本，发版时同步） |
| Git 分支 / HEAD | `main` / 以 `git log -1 --oneline` 为准；review-1213 按授权本地提交，未 push |
| 未提交改动 | 无（交付以 `git status --porcelain` 为空为准） |
| 版本域 | 产品版本（PyPI 风格单包） |
| 最近一次验证 | 2026-12-13：`bash scripts/check.sh` → 94 passed（exit 0）；`project_selfcheck.py --project dict_seg --json` → PASS；`check_links` 0 断链、`check_drift` 0、`check_secrets`（含 `--history`）0 风险 |
| W1 提交 | `76295a3`（门禁/测试节）、`4136bff`（AGENTS/CONTRACTS/HANDOVER）；r01 回执提交以 `git log -1 -- audit/r01/AUDIT-RECEIPT.md` 为准 |
| review-1213 提交 | 整改 `bdd2194`；回执提交以 `git log -1 -- audit/review-1213/AUDIT-RECEIPT.md` 为准；证据见 [回执 §2/§6](./audit/review-1213/AUDIT-RECEIPT.md) |
| 已知失败/报错 | 无新增失败；已知限制见 §3.2 |
| 后台任务 | 无 |
| 环境状态 | Python ≥3.10；依赖见 [pyproject.toml](./pyproject.toml)；`dict_seg` 以 editable 安装 |

**最近完成的事**（按时间倒序）：

1. review-1213 自审/自修/自验：补 `.gitignore` 凭据层、HANDOVER 模板字段与快照、README/CONTRACTS 的 Big5 已知限制、README 结构与 D-002 过期计数；回执见 [audit/review-1213/AUDIT-RECEIPT.md](./audit/review-1213/AUDIT-RECEIPT.md)（自审，不替代 L2）
2. W1 非代码整改：补 [AGENTS.md](./AGENTS.md)、[CONTRACTS.md](./CONTRACTS.md)、`scripts/check.sh`，重构本文件五段并写 r01 回执（证据见 [audit/r01/AUDIT-RECEIPT.md](./audit/r01/AUDIT-RECEIPT.md)）
3. v1.4.1 自审计：GBK 容错、版本号单源化、补测试（数量以门禁输出为准，见 [CHANGELOG.md](./CHANGELOG.md)）

## 2. 待办

| 优先级 | 事项 | 下一步动作 | 验收标准 | 阻塞/依赖 |
|---|---|---|---|---|
| P0 | 无 | — | — | — |
| P1 | 无 | — | — | — |
| P2 | review-1213 回执 L2 复验 | 审计会话按回执 §2/§6 复跑命令并抽查问题ID | 证据与结论一致 | 治理侧排期 |
| P2 | W1 回执复验 | 审计会话按 [audit/r01/AUDIT-RECEIPT.md](./audit/r01/AUDIT-RECEIPT.md) 抽查 5 个问题ID | 状态与证据一致 | 无 |
| P2 | Big5 检测失效（§3.2 #1） | 需处理繁体语料时立代码批（提高 UTF-8 分支阈值或前置 charset_normalizer 仲裁） | 纯 Big5 文件可正确识别 | 业主批准代码批 |
| P3 | `_sort_by_freq_final` 未登记 `_running_sorts` | 代码批补登记并加 Ctrl-C 回归 | 中断后无残留 sort | 业主批准代码批 |
| P3 | `python3 -m dict_seg` 不触发 CLI | 代码批补 `if __name__ == "__main__": main()` + 冒烟 | 模块方式可运行 | 业主批准代码批 |

## 3. 决策与坑

以下为代际累积的决策与隐性知识；踩坑优先看 §3.2，改架构前先看 §3.1。

### 3.1 最近决策

| ID | 决策 | 原因 | 记录位置 |
|---|---|---|---|
| D-005 | review-1213 回执用统一路径 `audit/review-1213/AUDIT-RECEIPT.md`，历史 `audit/r01` 只追加不覆盖；自审不替代 L2 | 治理仓 2026-12-13 统一口径；避免历史证据被改写，代码类已知缺口不在本轮夹带 | 本文件 §3.3、回执 §1/§4 |
| D-001 | 版本唯一源为 `pyproject.toml`，`__version__` 标为副本 | 对齐治理 VER-02；不动代码即可消除口径冲突，保留版本测试防漂移 | [CONTRACTS.md](./CONTRACTS.md) §4、[CHANGELOG.md](./CHANGELOG.md) |
| D-002 | 采用 B-lite 文档包，不建 `docs/` | T2 小仓且 registry `doc_profile: B-lite`；docs/ 非要求（见治理仓 `docs/01-文档体系.md` §2.1） | 本文件 §3.1 |
| D-003 | 第 4 代"不建 AGENTS.md"决策废止 | 治理 DOC-01 要求 A/B 档必须有 AGENTS；B-lite 上限 60 行 | [AGENTS.md](./AGENTS.md) |
| D-004 | 不建 `project.md`/`DECISIONS.md` | B-lite 不要求；架构事实已在 README「架构」与 CONTRACTS | 本文件 §3.1 |

### 3.2 已知问题/限制

| # | 问题 | 状态 / 决策 |
|---|---|---|
| 1 | **Big5 检测失效（实证）**：纯 Big5 繁体文件在 UTF-8 容错分支即被误判为 utf-8，产出 mojibake 后被中文过滤层静默滤掉 | 未修。review-1213 A-06 部分完成：README/CONTRACTS 已标注限制；修复需代码批（提高 UTF-8 分支阈值或用 charset_normalizer 前置仲裁） |
| 2 | `_sort_by_freq_final` 未注册进 `_running_sorts`，Ctrl-C 时该 sort 子进程可能成孤儿 | 未修，低危（此时数据量已很小，sort 很快结束）；review-1213 A-08 登记，代码批补登记 |
| 3 | 语料文件名恰好含 `wordfreq` 会被排除 | by design，见 [README.md](./README.md) 输出格式节 |
| 4 | `python3 -m dict_seg` 不执行 CLI（`__main__.py` 无模块入口调用） | 未修（review-1213 A-07）；用 `dict-seg` 命令入口，代码批补模块入口 |
| 5 | ~~skill 快照过期：`~/.agents/skills/dict-seg/` 内嵌 v1.3.0 代码副本~~ | 已闭环（2026-09-03 用户手动删除整个 skill 目录）；若重建 skill，从本仓 v1.4.1+ 生成，勿恢复旧快照 |

### 3.3 后代注意事项

- 发版检查清单：① [pyproject.toml](./pyproject.toml) `version` ② `__init__.py::__version__` 副本同步 ③ [CHANGELOG.md](./CHANGELOG.md) 新章节 ④ [README.md](./README.md) 标题版本与测试节快照 ⑤ 打 tag。版本测试断言引用 `__version__`，无需改测试。
- 改架构/常量/CLI 后须同批同步 [README.md](./README.md) 与 [CONTRACTS.md](./CONTRACTS.md)。
- 审计回执只追加：历史 [audit/r01](./audit/r01/AUDIT-RECEIPT.md) 不改；新轮次用 `audit/review-1213/`（D-005），自审不替代 L2。
- 提交前确认业主本轮授权；禁止 push、建/切分支、amend/rebase/force push。

## 4. 验证命令

```bash
bash scripts/check.sh                                        # 门禁：pytest 全量，退出码 0 即通过（TST-14/TST-05）
python3 -m pytest tests/ -q                                  # 等价直跑；快照 2026-12-13
python3 -c "import dict_seg; print(dict_seg.__version__)"    # 期望 1.4.1
python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json  # 只读自检；期望 result=PASS
git status --porcelain                                       # 交付前应为空
```

## 5. 下一步第一个动作

主会话只读复跑 [audit/review-1213/AUDIT-RECEIPT.md](./audit/review-1213/AUDIT-RECEIPT.md) 的 §6 验收命令；业主决定是否开代码批（§2 的 Big5、sort 登记、`-m` 入口三项）。
