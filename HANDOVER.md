# HANDOVER — dict-seg 代际会话交接

> 文档ID：`dict-seg-HO-001`｜状态：生效｜归属：主会话｜生效：`2026-12-01`
> 更新：`2026-12-18 19:40`｜更新者：lead（DSH 主会话，review-1218 自审/自修/自验）｜会话类型：主会话（自审/自修/自验）
> session-id：`未暴露（DSH Web 会话不提供稳定 ID）`｜goal：review-1218 自审→自修→自验（重跑防自吞、text API、编码边界、merge 边界、分片隔离、sort 参数与契约对齐）｜下一步执行者：审计会话（L2 复验）/业主（A-09 tag 决策）
> writer/until：`lead（DSH）` / `2026-12-19 06:00`｜known_gaps：历史 release tag 仍为 lightweight（A-09，待业主）；编码检测对极端 ASCII 占优的 legacy 混排未穷举；registry `health`/`last_commit` 由治理侧维护
> audit-round：`4`｜audit-baseline：`57d681f`（review-1218 自审对象 commit；上一轮 review-1214 收尾）
> 关联：[README](./README.md)、[AGENTS](./AGENTS.md)、[CONTRACTS](./CONTRACTS.md)、[CHANGELOG](./CHANGELOG.md)、[audit/r01](./audit/r01/AUDIT-RECEIPT.md)、[audit/review-1213](./audit/review-1213/AUDIT-RECEIPT.md)、[audit/review-1214](./audit/review-1214/AUDIT-RECEIPT.md)、[audit/review-1218](./audit/review-1218/AUDIT-RECEIPT.md)

## 1. 状态快照

| 项 | 值 |
|---|---|
| 当前版本 | v1.4.1（唯一源 `pyproject.toml`；`dict_seg/__init__.py::__version__` 为副本，发版时同步） |
| Git 分支 / HEAD | `main` / 以 `git log -1 --oneline` 为准；review-1213/review-1214/review-1218 按 D-033 及业主授权本地 commit，未 push；不要求 GitHub CLI |
| 未提交改动 | 无（交付以 `git status --porcelain` 为空为准） |
| 版本域 | 产品版本（PyPI 风格单包） |
| 最近一次验证 | 2026-12-18：`bash scripts/check.sh` → 116 passed（exit 0）；`project_selfcheck --json --run-tests --history` → PASS；`python3 -m dict_seg --version` 正常；UTF-8 采样边界（A-06）、merge 换行（A-07）、超大文件隔离（A-08）等端到端探针通过 |
| W1 提交 | `76295a3`（门禁/测试节）、`4136bff`（AGENTS/CONTRACTS/HANDOVER）；r01 回执提交以 `git log -1 -- audit/r01/AUDIT-RECEIPT.md` 为准 |
| review-1213 提交 | 自审 `bdd2194`、收尾 `afab6cf`；回执提交以 `git log -1 -- audit/review-1213/AUDIT-RECEIPT.md` 为准 |
| review-1214 提交 | 整改 `5c25646`；回执提交 `57d681f` |
| review-1218 提交 | 整改 `2eedb88`、`4b2cbc0`；回执提交以 `git log -1 --format=%h -- audit/review-1218/AUDIT-RECEIPT.md` 为准（交付时等于 HEAD） |
| 已知失败/报错 | 无新增失败；已知限制见 §3.2 |
| 后台任务 | 无 |
| 环境状态 | Python ≥3.10；依赖见 [pyproject.toml](./pyproject.toml)；`dict_seg` 以 editable 安装 |

**最近完成的事**（按时间倒序）：

1. review-1218 自审/自修/自验：目录输入重跑自动排除本次 `-o` 输出（A-01，分词/merge 两侧）；`count_presegmented_text(_pos)` 按行切分（A-02）；`cut_and_count_text(_pos)` 包根导出（A-03）；轮次文档对齐（A-04）；drain 超时补 `pbar.close()`（A-05）；只读复核补修 UTF-8 采样边界（A-06）、merge 文件边界换行（A-07）、huge file 分片重名（A-08）、GBK merge 编码（A-09）、sort TMPDIR/GNU 识别（A-10）、显式 wordfreq 单文件（A-11）等 A-12~A-14；证据见 [audit/review-1218/AUDIT-RECEIPT.md](./audit/review-1218/AUDIT-RECEIPT.md)（自审，不替代 L2）
2. review-1214 自审/自修/自验：修复 UTF-8 BOM 输入（A-01）与 merge 非目录输入报错（A-02）；补 README 平台约束/文档漂移（A-03、A-04）、HANDOVER/AGENTS 轮次与规则对齐（A-05）、`.gitignore` 七层补齐（A-06）；证据见 [audit/review-1214/AUDIT-RECEIPT.md](./audit/review-1214/AUDIT-RECEIPT.md)（自审，不替代 L2）
3. review-1213 未闭环收尾：修复 A-06 纯 Big5 误判、A-07 `python3 -m dict_seg` 模块入口、A-08 最终排序登记 `_running_sorts`；补 `.gitignore` 模型/发布产物规则、AGENTS/HANDOVER Git 规则对齐 D-032/D-033；A-09 历史 lightweight tag 未动、待业主决策（证据见 [回执](./audit/review-1213/AUDIT-RECEIPT.md)）
4. review-1213 自审/自修/自验：补 `.gitignore` 凭据层、HANDOVER 模板字段与快照、README/CONTRACTS 的 Big5 已知限制、README 结构与 D-002 过期计数（证据见 [audit/review-1213/AUDIT-RECEIPT.md](./audit/review-1213/AUDIT-RECEIPT.md)，自审不替代 L2）
5. W1 非代码整改：补 [AGENTS.md](./AGENTS.md)、[CONTRACTS.md](./CONTRACTS.md)、`scripts/check.sh`，重构本文件五段并写 r01 回执（证据见 [audit/r01/AUDIT-RECEIPT.md](./audit/r01/AUDIT-RECEIPT.md)）

## 2. 待办

| 优先级 | 事项 | 下一步动作 | 验收标准 | 阻塞/依赖 |
|---|---|---|---|---|
| P0 | 无 | — | — | — |
| P1 | 无 | — | — | — |
| P2 | review-1218 回执 L2 复验 | 审计会话按回执 §2/§6 复跑命令并抽查问题ID | 证据与结论一致 | 治理侧排期 |
| P2 | review-1213 回执 L2 复验 | 审计会话按回执 §2/§6 复跑命令并抽查问题ID | 证据与结论一致 | 治理侧排期 |
| P2 | review-1214 回执 L2 复验 | 审计会话按回执 §2/§6 复跑命令并抽查问题ID | 证据与结论一致 | 治理侧排期 |
| P2 | W1 回执复验 | 审计会话按 [audit/r01/AUDIT-RECEIPT.md](./audit/r01/AUDIT-RECEIPT.md) 抽查 5 个问题ID | 状态与证据一致 | 无 |
| P2 | 历史 lightweight tag 处置（A-09） | 业主书面决策：接受历史不改写（推荐）或按 GIT-06 授权重建 annotated | 决策留痕；未授权前不动 tag | 业主 |
| P3 | 编码检测极端 ASCII 占优的 legacy 混排 | 有繁体/GBK 混排语料时补样本回归 | 样本矩阵通过 | 无 |

## 3. 决策与坑

以下为代际累积的决策与隐性知识；踩坑优先看 §3.2，改架构前先看 §3.1。

### 3.1 最近决策

| ID | 决策 | 原因 | 记录位置 |
|---|---|---|---|
| D-009 | review-1218 补审（只读复核子智能体发现的独立缺陷）：UTF-8 采样边界增量解码；merge 文件边界补换行并按检测编码转 UTF-8；huge file 分片按输入序号分目录；sort `TMPDIR` 指向本轮临时目录并按 `--version` 识别 GNU sort；显式单文件不再按 `wordfreq` 名排除；merge 收集不限扩展名；CLI 数值 `IntRange`；进度流口径 | 均为可复现的数据正确性/契约问题；P1 全闭环，P2/P3 同批修；复核子智能体只读、不改项目，结论经主会话复现后计入 | 回执 §2/§4、本文件 §3.2 |
| D-008 | review-1218 自审：目录输入时自动排除本次 `-o` 输出文件自身（分词与 merge 均按 realpath 比对）；`count_presegmented_text(_pos)` 改为按行切分并复用行式 API；`cut_and_count_text(_pos)` 从包根导出；最终 drain 超时异常补 `pbar.close()` | 恢复 CONTRACTS §7 幂等性，避免自定义输出重跑自吞翻倍；text API 与行式 API 一致、与 CHANGELOG「公开 API」口径一致；证据内嵌回执 | 回执 §2/§4、本文件 §3.2 |
| D-007 | review-1214 自审：UTF-8 BOM 输入检测为 `utf-8-sig` 并剥离（含 merge 输入）；merge 非目录输入 CLI exit 2 / API `NotADirectoryError`；README/CONTRACTS/AGENTS/HANDOVER 对齐本轮；`.gitignore` 补七层 | 消除 BOM 导致输出带 BOM/首词重复，避免误用报错不清；证据按 D-031 内嵌 | 回执 §2/§4、本文件 §3.2 |
| D-006 | review-1213 收尾：在本地代码批修复 A-06/A-07/A-08（均加回归）；历史 lightweight tag 不移动/删除，交业主决策；Git 规则按 D-032/D-033 落地 | 业主本轮授权处理回执未闭环项；已发布 tag 改类型属 GIT-06；证据按 D-031 内嵌回执 | 回执 §2/§4、本文件 §3.2 |
| D-005 | review-1213 回执用统一路径 `audit/review-1213/AUDIT-RECEIPT.md`，历史 `audit/r01` 只追加不覆盖；自审不替代 L2 | 治理仓 2026-12-13 统一口径；避免历史证据被改写 | 本文件 §3.3、回执 §1/§4 |
| D-001 | 版本唯一源为 `pyproject.toml`，`__version__` 标为副本 | 对齐治理 VER-02；不动代码即可消除口径冲突，保留版本测试防漂移 | [CONTRACTS.md](./CONTRACTS.md) §4、[CHANGELOG.md](./CHANGELOG.md) |
| D-002 | 采用 B-lite 文档包，不建 `docs/` | T2 小仓且 registry `doc_profile: B-lite`；docs/ 非要求（见治理仓 `docs/01-文档体系.md` §2.1） | 本文件 §3.1 |
| D-003 | 第 4 代"不建 AGENTS.md"决策废止 | 治理 DOC-01 要求 A/B 档必须有 AGENTS；B-lite 上限 60 行 | [AGENTS.md](./AGENTS.md) |
| D-004 | 不建 `project.md`/`DECISIONS.md` | B-lite 不要求；架构事实已在 README「架构」与 CONTRACTS | 本文件 §3.1 |

### 3.2 已知问题/限制

| # | 问题 | 状态 / 决策 |
|---|---|---|
| 1 | **Big5 检测失效（原实证）**：纯 Big5 繁体文件在 UTF-8 容错分支被误判为 utf-8，产出 mojibake 后被中文过滤层静默滤掉 | 已修复（2026-12-14，A-06）：UTF-8 容错分支同时看替换率与 CJK 占比，纯 Big5 回退 `big5`；新增 `test_big5_fallback` 与 UTF-8 坏字节回归。极端 ASCII 占优混排未穷举（§2 P3） |
| 2 | `_sort_by_freq_final` 未注册进 `_running_sorts`，Ctrl-C 时该 sort 子进程可能成孤儿 | 已修复（2026-12-14，A-08）：改用 `Popen` + 登记，失败统一 `RuntimeError`；新增 2 个回归 |
| 3 | 目录输入时语料文件名恰好含 `wordfreq` 会被排除 | by design（仅目录输入；显式单文件不再排除，见 A-11），见 [README.md](./README.md) 输出格式节 |
| 4 | `python3 -m dict_seg` 不执行 CLI（`__main__.py` 无模块入口调用） | 已修复（2026-12-14，A-07）：补 `if __name__ == "__main__": main()`；新增 CLI 回归 |
| 5 | ~~skill 快照过期：`~/.agents/skills/dict-seg/` 内嵌 v1.3.0 代码副本~~ | 已闭环（2026-09-03 用户手动删除整个 skill 目录）；若重建 skill，从本仓 v1.4.1+ 生成，勿恢复旧快照 |
| 6 | **历史 release tag 均为 lightweight**：`v1.0.0/v1.2.0/v1.3.0/v1.4.0/v1.4.1` 本地与 `origin` 一致，`git cat-file -t` 为 `commit`；VER-12 要求 annotated | 未修，未移动/删除；待业主书面决策（A-09）。重建 annotated 属删除/重打已发布 tag，须 GIT-06 授权并留痕 |
| 7 | **UTF-8 BOM 输入**：原实现检测为 `utf-8`，读取保留 BOM，输出首词带 U+FEFF 并与无 BOM 同词分列两行 | 已修复（2026-12-14，A-01）：检测返回 `utf-8-sig`；merge 输入跳过 BOM；新增回归 |
| 8 | **`dict-seg-merge` 传入文件**：进入流水线后报 `RuntimeError: Sort failed: sort: Not a directory` | 已修复（2026-12-14，A-02）：CLI `file_okay=False`（exit 2），API `NotADirectoryError`；新增回归 |
| 9 | **目录输入自定义 `-o` 重跑自吞**：自定义输出文件位于输入目录时，第二次运行把上次输出当输入，词频翻倍（默认 `*_wordfreq.txt`/`merged_*` 不受影响） | 已修复（2026-12-18，A-01）：收集后按 realpath 排除本次 `output_path` 自身（分词仅目录输入、merge 总是）；新增 2 个回归 |
| 10 | **预分词 text API 多行不分行**：`count_presegmented_text(_pos)` 只按 `\t` 切分，换行留在 token 内 | 已修复（2026-12-18，A-02）：按行切分后复用行式 API；新增 2 个回归 |
| 11 | **text API 包根导出不一致**：`cut_and_count_text(_pos)` 只在 `dict_seg.segment`，未进 `__init__`/`__all__`（CHANGELOG 称公开 API） | 已修复（2026-12-18，A-03）：包根导出并列入 README；新增 1 个回归 |
| 12 | **UTF-8 64KiB 采样边界**：采样末尾恰好截断多字节字符时严格解码失败，ASCII 占优文件被 charset_normalizer 误判 `cp037`，输出空文件（exit 0） | 已修复（2026-12-18，A-06）：`codecs` 增量解码 `final=False`；新增 1 个边界回归 |
| 13 | **merge 输入文件无尾换行**：直接字节拼接，上一文件末行与下一文件首行粘连成非法频次，整组记录丢失 | 已修复（2026-12-18，A-07）：`_concat_wordfreq_files` 按块读取，文件边界补 `\n`；新增 1 个回归 |
| 14 | **递归目录同名 huge 文件分片覆盖**：`split_dir` 共用且按 basename 命名，后文件覆盖前文件导致词丢失/另一词翻倍 | 已修复（2026-12-18，A-08）：每个 huge file 用独立序号子目录（`split/0000` 等）；新增 1 个回归 |
| 15 | **GBK merge 输入乱码**：`errors="replace"` 解 UTF-8 后部分乱码词穿过中文过滤，原词丢失/输出垃圾 | 已修复（2026-12-18，A-09）：merge 逐文件走 `_detect_file_encoding` 转 UTF-8；GBK 回归补内容断言 |
| 16 | **sort 不受 `--temp-dir` 约束 / Linux GNU sort 未识别**：sort 子进程沿用父 `TMPDIR`；`_SORT_IS_GNU` 只看是否名为 `gsort`，Linux 的 GNU `sort` 丢 `--mem`/`--workers` | 已修复（2026-12-18，A-10）：两处 sort `TMPDIR` 指向本轮 tmpdir（含 `_sort_by_freq_final`）；`--version` 识别 GNU；新增 TMPDIR 回归 |
| 17 | **显式单文件含 `wordfreq` 被静默排除**：README 写「文件夹分词时」，实现却对单文件也过滤，输出 `Found 0` 空文件 exit 0 | 已修复（2026-12-18，A-11）：目录输入才按 `wordfreq` 排除；新增 1 个回归 |
| 18 | **merge 扩展名白名单**：README/函数文档称按文件名收集，实际经 `_collect_files` 只收 `TEXT_EXTENSIONS`，`.tsv` 被忽略 | 已修复（2026-12-18，A-12）：merge 传 `extensions=None` 收集全部文件后按名过滤；新增 1 个回归 |
| 19 | **非正 CLI 数值**：`--workers 0` 等触发运行期 traceback exit 1，违反「2 参数错误（click）」 | 已修复（2026-12-18，A-13）：Click `IntRange`（mem/workers/worker-timeout ≥1、min-freq ≥0）；新增 1 个回归 |
| 20 | **进度流与契约不符**：CONTRACTS 写进度/告警 stdout，但 tqdm 分段进度默认 stderr | 已修复（2026-12-18，A-14）：`CONTRACTS.md:76` 改为 tqdm 分段进度 stderr、汇总/告警 stdout（代码保持现状） |

### 3.3 后代注意事项

- 发版检查清单：① [pyproject.toml](./pyproject.toml) `version` ② `__init__.py::__version__` 副本同步 ③ [CHANGELOG.md](./CHANGELOG.md) 新章节 ④ [README.md](./README.md) 标题版本与测试节快照 ⑤ 打 annotated tag。版本测试断言引用 `__version__`，无需改测试。
- 改架构/常量/CLI 后须同批同步 [README.md](./README.md) 与 [CONTRACTS.md](./CONTRACTS.md)。
- 审计回执只追加：历史 [audit/r01](./audit/r01/AUDIT-RECEIPT.md) 不改；新轮次落 `audit/` 下的轮次目录（如 review-1213、review-1214、review-1218；D-005/D-007/D-008），自审不替代 L2。
- 证据形态（D-031）：证据内嵌回执 §3，不新建 `audit/rNN/evidence/` 逐项小文件；确有附件只允许单一 `EVIDENCE.md`；历史目录保留不删。
- Git 边界（D-032/D-033）：只禁 `pull`/`push`/`reset`/`checkout`/改历史；本地 `add`/`commit` 允许（作者 `yiAgent` + `AI-Harness`/`AI-Model` trailer）；不要求 GitHub CLI，GitHub Desktop 可用；pull 不是 commit 前置。发版/tag/合 main 仍人工。
- 目录输入时本次 `-o` 输出文件自身会自动排除（分词/merge），重跑无须手动移出；`wordfreq` 文件名排除与 merge 的 `merged` 排除仍是 by design。
- merge 输入按文件检测编码统一转 UTF-8（GBK 不再靠替换字符碰运气）；huge file 分片目录含输入序号；sort 的 `TMPDIR` 指向本轮 tmpdir。
- W1 派发单原件已移入治理仓 Git 历史 `28f1333^:reports/w1-dispatch/dict_seg.md`；本仓只留回执。

## 4. 验证命令

```bash
bash scripts/check.sh                                        # 门禁：pytest 全量，退出码 0 即通过；快照 2026-12-18 116 passed
python3 -m pytest tests/ -q                                  # 等价直跑
python3 -c "import dict_seg; print(dict_seg.__version__)"    # 期望 1.4.1
python3 -m dict_seg --version                                # 模块入口冒烟（期望 1.4.1）
python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json --run-tests --history  # 只读自检（含实跑门禁）
git status --porcelain                                       # 交付前应为空
```

## 5. 下一步第一个动作

主会话/审计会话按 [audit/review-1218/AUDIT-RECEIPT.md](./audit/review-1218/AUDIT-RECEIPT.md) §6 复跑验收命令；业主对 A-09 历史 lightweight tag 作书面决策（推荐保留历史不改写；如重建 annotated 走 GIT-06）。
