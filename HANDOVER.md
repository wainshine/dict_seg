# HANDOVER — dict-seg 代际会话交接

> 用途：每代主会话**开始先读本文件**，结束前更新本文件。
> 文档分工：README.md = 用户向（安装/用法/架构/修改入口）；CHANGELOG.md = 版本历史；本文件 = 代际状态与已知问题。不建 project.md/AGENTS.md（第 4 代决策：项目规模不需要第四文档）。

## 当前状态（第 4 代会话结束时快照）

- 版本：v1.4.1（`dict_seg/__init__.py::__version__` 单源；`pyproject.toml` 发版时手动同步）
- 测试：**94 passed**（`python3 -m pytest tests/ -v`）
- 分支：`main`，与 origin 同步；本代改动**由用户自行提交**，提交后打 tag `v1.4.1`（第 4 代惯例：Agent 不主动执行 git mutation）
- 安装：editable（`pip install -e .`），`import dict_seg` 指向本仓库
- 分发：~~`~/.agents/skills/dict-seg/` Agent skill~~ **已由用户手动删除（2026-09-03），项目当前无 skill 分发渠道**

## 第 4 代已完成

1. 全项目自审计（代码↔文档一致性、bug 排查、测试匹配性），报告见会话记录
2. 修复 `merge_wordfreq_files` 非 UTF-8 输入崩溃（`errors="replace"` + GBK 回归测试）
3. 修复环境依赖测试 `test_gnu_sort`（gsort 机器上必败问题）
4. 补 7 个测试：3 个从未被调用的公开 API、GBK 编码回退、GBK merge 回归（87→94）
5. 版本号单源化（`__version__`）
6. README 修正：排除规则描述与代码对齐、文件名日期说明、测试数
7. 新建 CHANGELOG.md（补录 v1.3.0 断链）、HANDOVER.md（本文件）
8. 发布 v1.4.1：版本号三处同步、CHANGELOG 定名、版本测试断言改为引用 `__version__` 防漂移

## 已知问题 / 限制（按优先级）

| # | 问题 | 状态 / 决策 |
|---|------|------------|
| 1 | ~~**skill 快照过期**：`~/.agents/skills/dict-seg/scripts/` 内嵌 v1.3.0 代码副本~~ | **已闭环（2026-09-03）**：用户手动删除整个 skill 目录。若后代想重建 skill，直接从本仓库 v1.4.1+ 生成，勿恢复旧快照 |
| 2 | **Big5 检测失效（实证）**：纯 Big5 繁体文件在 UTF-8 容错分支即被误判为 utf-8，产出 mojibake 后被中文过滤层静默滤掉。启发式限制，README 回退链中的 Big5 实际难以到达 | 未修。若未来需处理繁体语料再立项（可考虑提高 UTF-8 分支阈值或用 charset_normalizer 前置仲裁） |
| 3 | `_sort_by_freq_final` 未注册进 `_running_sorts`，Ctrl-C 时该 sort 子进程可能成孤儿 | 未修，低危（此时数据量已很小，sort 很快结束） |
| 4 | 语料文件名恰好含 `wordfreq` 会被排除 | by design，README 已说明 |

## 后代注意事项

- 发版检查清单：① `__init__.py::__version__` ② `pyproject.toml` version ③ CHANGELOG.md 新增章节 ④ README 测试数量与标题版本号 ⑤ 打 git tag（版本测试断言引用 `__version__`，无需改测试）
- 改架构/常量/CLI 后须同步 README 对应章节（README 与代码的一致性在第 4 代已全量校准，请保持）
- 提交 git 前确认用户授权（本会话惯例：不主动执行 git mutation）

## 下一步建议（无强制优先级）

- 视需求决定是否修复 Big5 检测（已知问题 #2）
- 若用户有新语料场景（如繁体、更多文件类型），先评估 `_detect_file_encoding` 与 `TEXT_EXTENSIONS`
