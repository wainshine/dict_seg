# dict-seg 审计回执 — 2026-12-13

> 回执ID：`RCPT-DSEG-20261213-01`｜对应报告ID：`none`（业务仓自服务自审，无治理侧审计报告；自审不替代 L2）
> 审计轮次：`2`（review-1213，L1 自审）｜整改执行：lead（DSH 主会话）｜回执提交：`2026-12-13`｜复验状态：待复验
> 整改基线：`audit-baseline: 643d6e8`（本轮自审对象 commit）；整改 HEAD：`bdd2194`；交付 HEAD：本回执提交（`git log -1 --format=%h -- audit/review-1213/AUDIT-RECEIPT.md`，交付时等于 `git rev-parse --short HEAD`，见 §6）
> 自检：`python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json` → `result=PASS`（P0/P1/P2=0；回执落盘前 HEAD `bdd2194`）

审计范围与方法：本仓在 `registry/projects.yaml` 已登记（T2、`doc_profile: B-lite`，无 `monitored: false` 即默认监控），因此按监控仓使用 `project_selfcheck.py`，未用只读脚本冒充未接入。自审覆盖 D1 文档与交接、D4 测试门禁、D6 契约、D7 凭据、D8 版本；本仓无 UI、无数据仓，D9 仅验证 CLI 最小样例与门禁耗时。方法：`project_selfcheck.py --json` + `audit_projects.py` + 只读脚本 + 实测复现 + 快照。

## 1. 整改总览

| 项 | 数量 | 说明 |
|---|---|---|
| 报告问题总数 | 8 | 本轮 L1 自审发现 A-01~A-08（无治理报告，按自审清单编号） |
| 已闭环 | 5 | A-01~A-05，逐条见第 2 节 |
| 部分完成 | 1 | A-06：README/CONTRACTS 已披露限制，Big5 代码修复待业主批准代码批 |
| 未整改 | 2 | A-07、A-08：需代码批，已登记 HANDOVER §2/§3.2，不阻塞本轮文档交付 |
| 申请豁免 | 0 | — |

一句话结论：本轮自审 P0/P1=0；P2 共 4 项，A-01/A-02/A-03 已闭环、A-06 部分完成（Big5 检测功能修复待代码批）；P3 共 4 项，A-04/A-05 已闭环、A-07/A-08 登记 backlog 未整改；自审不替代 L2，复验状态为待复验。

## 2. 问题闭环明细

| 问题ID | 等级 | 整改动作（改了什么） | 修改文件 | commit | 复现/验证命令 | 实际结果 | 自检结论 |
|---|---|---|---|---|---|---|---|
| A-01 | P2 | `.gitignore` 补凭据/隐私、数据与产物、缓存三节（`.env`/`*.key`/`credentials*.json`/`data/`/`*_wordfreq.txt` 等） | `.gitignore` | `bdd2194` | `git check-ignore -v .env credentials.json data/demo.txt` | 3 条均命中（`.gitignore:13/23/34`） | 已闭环 |
| A-02 | P2 | HANDOVER 按模板补 `writer/until`/`known_gaps`；`audit-round` 1→2；`audit-baseline` 由报告路径改为 commit `643d6e8`；刷新状态快照/待办/下一步 | `HANDOVER.md` | `bdd2194` | `grep -n "writer/until\|audit-round" HANDOVER.md`；`python3 ../yiAgent/scripts/check_handover.py --projects dict_seg --json` | 第 6/7 行命中；`bad=0`、`warnings=[]` | 已闭环 |
| A-03 | P2 | README 架构、CONTRACTS §1 标注纯 Big5 已知限制并指向 HANDOVER §3.2 #1；CONTRACTS 变更记录升 v1.1 | `README.md:86`；`CONTRACTS.md:13`、`:104` | `bdd2194` | `grep -n "Big5" README.md CONTRACTS.md` | 两处均含「已知限制：纯 Big5 文件可能被误判为 UTF-8」 | 已闭环 |
| A-04 | P3 | README「项目结构」补 `audit/` 目录行（与磁盘/已跟踪文件一致） | `README.md:108` | `bdd2194` | `grep -n "audit/" README.md` | 第 108 行命中 | 已闭环 |
| A-05 | P3 | HANDOVER D-002 去掉会过期的「13 tracked 文件」，改为 B-lite 判定口径（≤200 tracked 且无 docs/） | `HANDOVER.md` | `bdd2194` | `grep -n "13 tracked" HANDOVER.md` | 无匹配（exit 1） | 已闭环 |
| A-06 | P2 | 文档已披露限制（同 A-03）；代码修复未做：`_detect_file_encoding` 对纯 Big5 仍返回 utf-8 | `README.md`；`CONTRACTS.md`（文档部分） | `bdd2194`（文档部分） | 纯 Big5 文件 → `_detect_file_encoding()` | `detected: utf-8`，`expected: big5`（功能未修复） | 部分完成 |
| A-07 | P3 | 未改代码：`dict_seg/__main__.py` 无 `if __name__ == "__main__"` 调用，`python3 -m dict_seg` 静默无输出 | — | — | `python3 -m dict_seg --version; echo "exit=$?"` | 无输出、exit 0；`dict-seg --version` 正常 | 未整改 |
| A-08 | P3 | 未改代码：`_sort_by_freq_final` 用 `subprocess.run`，未登记 `_running_sorts`，Ctrl-C 时可能留孤儿 sort | — | — | `grep -n "_running_sorts\|def _sort_by_freq_final" dict_seg/pipeline.py` | append 仅在 607/703；123 行的函数未登记 | 未整改 |

## 3. 逐条证据

### A-01（`.gitignore` 缺凭据/隐私忽略层，GIT-01/SEC-06）

- **原问题与证据**：r01 回执 §5「范围外发现 3」已记录「`.gitignore` 缺 `.env`/凭据层（audit GIT-01 warn）」，但未修；开工复核 `grep -nE "\.env|凭据" .gitignore` 无命中。`check_secrets --path . --history` 为 0 风险，说明属预防性规则缺口，无现实泄露，因此判 P2 而非 P0。
- **整改后证据**：

```text
命令：git check-ignore -v .env credentials.json data/demo.txt
输出：.gitignore:13:.env	.env
      .gitignore:23:credential*.json	credentials.json
      .gitignore:34:data/	data/demo.txt
时间：2026-12-13 21:18
```

- **回归测试**：`check_secrets.py --path . --fail-on high --quiet` → `0 项风险`；`check_secrets.py --path . --history --history-limit 200` → `0 项风险`。
- **关联变更**：CHANGELOG「review-1213」段第 1 条；CONTRACTS 无需同步（无行为/格式变化）。

### A-02（HANDOVER 字段/快照不符合模板，AUD-14 / AGT-04 / DOC-04）

- **原问题与证据**：开工时 HANDOVER 头部为 `audit-round: 1`、`audit-baseline: ../yiAgent/reports/w1-dispatch/dict_seg.md`（报告路径，非 commit sha），且该文件已不在治理仓 HEAD（`test -e` → ABSENT；`git -C ../yiAgent cat-file -e 28f1333^:reports/w1-dispatch/dict_seg.md` → 存在）；全文无 `writer/until`；`更新`/`最近一次验证` 停在 2026-12-01。对照 `templates/HANDOVER.template.md` 与 `docs/12-Agent协作.md` §10.2。
- **整改后证据**：

```text
命令：grep -n "writer/until\|audit-round\|audit-baseline" HANDOVER.md
输出：6:> writer/until：`lead（DSH）` / `2026-12-13 23:59`｜known_gaps：Big5 检测失效、`python3 -m dict_seg` 无模块入口调用、`_sort_by_freq_final` 未登记 `_running_sorts`（见 §3.2）
      7:> audit-round：`2`｜audit-baseline：`643d6e8`（review-1213 自审对象 commit；W1 派发单原件已移入治理仓 Git 历史 `28f1333^:reports/w1-dispatch/dict_seg.md`）
时间：2026-12-13 21:18

命令：python3 ../yiAgent/scripts/check_handover.py --projects dict_seg --json
输出：{"projects": 1, ..., "bad": 0, "results": [{"project": "dict_seg", ..., "errors": [], "warnings": []}]}
```

- **回归测试**：`project_selfcheck.py --project dict_seg --json` → `check_handover exit=0`、`result=PASS`。
- **关联变更**：CHANGELOG「review-1213」段第 2 条；HANDOVER §2/§3.2/§5 同步本轮结论。

### A-03（README/CONTRACTS 的 Big5 宣称与实测不一致，GOV-L0-6）

- **原问题与证据**：`README.md`「架构」与 `CONTRACTS.md` §1 均把 Big5 列入编码回退链；HANDOVER §3.2 #1 已登记「纯 Big5 繁体文件在 UTF-8 容错分支即被误判为 utf-8」。实测复现见 A-06，属「文档宣称与产物不一致」的文档漂移，判 P2。
- **整改后证据**：

```text
命令：grep -n "Big5" README.md CONTRACTS.md
输出：README.md:86:...编码检测（UTF-8→GB18030→GBK→Big5→charset_normalizer 64KB 采样；已知限制：纯 Big5 文件可能被误判为 UTF-8，见 [HANDOVER](./HANDOVER.md) §3.2 #1）...
      CONTRACTS.md:13:...回退 GB18030 → GBK → Big5 → charset_normalizer（64KB 采样，`errors="replace"`）；已知限制：纯 Big5 文件可能被误判为 UTF-8（见 HANDOVER §3.2 #1，修复需代码批）...
时间：2026-12-13 21:18
```

- **回归测试**：`check_links.py --root .` → 0 断链；`check_drift.py --projects dict_seg` → 漂移 0 项。
- **关联变更**：CONTRACTS §9 变更记录新增 v1.1；CHANGELOG「review-1213」段第 3 条。

### A-04（README 项目结构缺 `audit/`）

- **原问题与证据**：README「项目结构」列到 `tests/`，未列已跟踪的 `audit/`（`git ls-files | grep '^audit/'` → `audit/r01/AUDIT-RECEIPT.md`），属轻微文档漂移，判 P3。
- **整改后证据**：

```text
命令：grep -n "audit/" README.md
输出：108:├── audit/            # 审计回执：r01（W1）、review-1213（本轮自审）
时间：2026-12-13 21:18
```

- **回归测试**：`check_links.py --root .` → 0 断链。
- **关联变更**：CHANGELOG「review-1213」段第 4 条。

### A-05（HANDOVER D-002 硬编码过期计数）

- **原问题与证据**：D-002 写「T2 小仓（13 tracked 文件）」，`git ls-files | wc -l` 实为 17，且回执提交后会继续增长；属「不写会过期数字」的交接文档缺陷，判 P3。
- **整改后证据**：

```text
命令：grep -n "13 tracked" HANDOVER.md; echo "grep_exit=$?"
输出：（无匹配）grep_exit=1
时间：2026-12-13 21:18
```

- **回归测试**：`check_handover.py --projects dict_seg` → `bad=0`、无 warnings。
- **关联变更**：CHANGELOG「review-1213」段第 2 条。

### A-06（Big5 检测功能缺陷：纯 Big5 被误判为 UTF-8）

- **原问题与证据**：HANDOVER §3.2 #1 登记；本轮实测复现：

```text
命令：python3 - <<'EOF'
from dict_seg.pipeline import _detect_file_encoding
text = "繁體中文測試：這是一個用於檢測編碼的範例文件，內容包含標點符號與數字123。\n" * 20
open('/tmp/dict_seg_big5_test.txt','wb').write(text.encode('big5'))
print("detected:", _detect_file_encoding('/tmp/dict_seg_big5_test.txt'))
print("expected: big5")
EOF
输出：detected: utf-8
      expected: big5
时间：2026-12-13 21:14（开工复现）与 21:19（整改后复跑，一致）
```

- **现状与卡点**：`_detect_file_encoding` 在 UTF-8 容错分支按「中文占比 >0.5%」直接返回 `utf-8`（`dict_seg/pipeline.py:204-212`），纯 Big5 采样在该分支即被截胡。修复需改编码检测阈值或前置 `charset_normalizer` 仲裁，并补纯 Big5 回归测试；属代码批，按 HANDOVER §2 需业主批准后立项，本轮只做文档披露（A-03）。
- **回归测试**：现有 `bash scripts/check.sh` → 94 passed，但未覆盖纯 Big5 场景；修复前不宣称已支持。

### A-07（`python3 -m dict_seg` 无模块入口调用）

- **原问题与证据**：

```text
命令：grep -n "if __name__" dict_seg/__main__.py; python3 -m dict_seg --version; echo "exit=$?"
输出：（grep 无匹配）
      （python 无输出）exit=0
命令：dict-seg --version
输出：dict-seg, version 1.4.1
时间：2026-12-13 21:19
```

- **现状**：HANDOVER §3.2 #4 已登记；仅影响模块方式调用，安装后的 `dict-seg`/`dict-seg-merge` 入口正常。修复需代码批（补 `if __name__ == "__main__": main()` 与冒烟用例），本轮不改代码。

### A-08（`_sort_by_freq_final` 未登记 `_running_sorts`）

- **原问题与证据**：

```text
命令：grep -n "_running_sorts\|def _sort_by_freq_final" dict_seg/pipeline.py
输出：28:_running_sorts: list[subprocess.Popen] = []
      90:def _kill_running_sorts():
      ...
      123:def _sort_by_freq_final(input_path: str, output_path: str, use_pos: bool,
      607:        _running_sorts.append(p)
      703:        _running_sorts.append(p)
时间：2026-12-13 21:19
```

- **现状**：`_sort_by_freq_final`（123-133 行）直接 `subprocess.run`，未 `append` 到 `_running_sorts`，Ctrl-C 时该 sort 可能成孤儿。HANDOVER §3.2 #2 已登记，低危 backlog；修复需代码批（登记 + Ctrl-C 回归），本轮不改代码。

## 4. 未闭环与豁免

| 问题ID | 状态 | 卡点 | 计划完成 | 申请豁免？ |
|---|---|---|---|---|
| A-06 | 部分完成 | Big5 编码检测修复属代码批，需业主批准；且需补纯 Big5 回归测试 | 业主批准代码批后（HANDOVER §2 P2） | 否（不申请豁免，已登记限制） |
| A-07 | 未整改 | `__main__.py` 补模块入口属代码批 | 业主批准代码批后（HANDOVER §2 P3） | 否 |
| A-08 | 未整改 | `_running_sorts` 登记属代码批，低危 backlog | 下一代码批（HANDOVER §2 P3） | 否 |

> 无 P0/P1；未闭环项均为代码批范围，按 HANDOVER 登记，不阻塞本轮文档/交接交付。A-06 的状态是「部分完成」而非「已闭环」，避免把未验证的编码修复包装成完成。

## 5. 残留风险与说明

- **未提交改动**：无。交付前 `git status --porcelain` 为空（见 §6）；本轮所有改动已提交（整改 `bdd2194`，回执见本提交）。
- **环境差异**：验证环境为 macOS、Python 3.14、pytest 9.x；jieba 触发 `pkg_resources` deprecation warning（非失败）。若有 `gsort` 则外部排序走 GNU sort，否则 BSD sort；两者均已由测试桩覆盖。
- **范围外发现（未计入本轮问题数）**：
  1. 治理仓 `registry/projects.yaml` 中本仓 `health: warn`、`last_commit: 2026-12-01` 为治理侧快照；本仓只读未改 registry，建议业主/主会话按本轮 PASS 结论按需刷新（结构性变更不由本仓发起）。
  2. `docs/requests/` 不存在：B-lite 不要求 `docs/`（`docs/01-文档体系.md` §2.1），跨仓工单按 CONTRACTS §5 由主会话在治理仓走。
  3. 历史 [audit/r01/AUDIT-RECEIPT.md](../r01/AUDIT-RECEIPT.md) 保持原样、只追加不覆盖；其中「13 tracked 文件」等历史快照不追改。
  4. 本回执为整改方自证（同一会话完成自审/自修/自验），不对自己签字；L2 独立审计与验收结论以治理仓 `reports/CURRENT.md`/审计台账为准。
- **凭据/隐私**：`check_secrets.py --path . --fail-on high` 与 `--history --history-limit 200` 均为 0 项风险；未接触任何凭据、个人隐私或 P0 事项。
- **破坏性/结构性操作**：无；未改 tier/监控/registry，未 push、未建/切分支、未 amend/rebase。

## 6. 验收记录

| 复验项 | 做法 | 结果 |
|---|---|---|
| 抽查 A-01 修改 | `git check-ignore -v .env credentials.json data/demo.txt` | 通过（三条规则命中） |
| 抽查 A-02 修改 | `python3 ../yiAgent/scripts/check_handover.py --projects dict_seg --json` | 通过（`bad=0`，errors/warnings 空） |
| 抽查 A-03 修改 | `grep -n "Big5" README.md CONTRACTS.md`；复跑 Big5 检测 | 文档已披露（通过）；功能复现仍为 utf-8（A-06 部分完成，未宣称已修） |
| 复现证据有效性 | 上述命令均可独立运行；输出与 §2/§3 一致；时间快照 2026-12-13 | 通过 |
| 是否引入新问题 | `python3 ../yiAgent/scripts/audit_projects.py --projects dict_seg --no-write --fail-on none`；`bash scripts/check.sh` | 问题 0 项（P0/P1/P2/P3=0）；94 passed（exit 0） |
| 自检 | `python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json` | `result=PASS`；5 个 gate exit 0（HEAD `bdd2194`，dirty=false） |
| 树状态 | `git status --porcelain` | 交付时为空（本回执提交后复核） |
| 回执最后提交 | `git log -1 --format=%h -- audit/review-1213/AUDIT-RECEIPT.md` == `git rev-parse --short HEAD` | 交付时核验（本回执所在提交即 HEAD） |

- 复验人：审计会话/业主（独立 L2，待指派）｜复验日期：待定｜结论：待复验
- 签字：不需要人工 md 签字；本回执是整改方自证，不得替代 L2、不代表 L3 签收。
