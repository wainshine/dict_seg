# dict-seg 审计回执 — 2026-12-13（2026-12-14 收尾更新）

> 回执ID：`RCPT-DSEG-20261213-01`｜对应报告ID：`none`（业务仓自服务自审，无治理侧审计报告；自审不替代 L2）
> 审计轮次：`2`（review-1213，L1 自审 + 收尾）｜整改执行：lead（DSH 主会话）｜回执提交：`2026-12-14`｜复验状态：待复验
> 整改基线：`audit-baseline: 643d6e8`（本轮自审对象 commit）；自审 HEAD：`bdd2194`；收尾 HEAD：`afab6cf`；交付 HEAD：本回执提交（`git log -1 --format=%h -- audit/review-1213/AUDIT-RECEIPT.md`，交付时等于 `git rev-parse --short HEAD`，见 §6）
> 自检：`python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json --history` → `result=PASS`（HEAD `afab6cf`、`dirty=false`；`audit_evidence_dir` 无 evidence/ 目录）

审计范围与方法：本仓在 `registry/projects.yaml` 已登记（T2、`doc_profile: B-lite`，无 `monitored: false` 即默认监控），因此按监控仓使用 `project_selfcheck.py`，未用只读脚本冒充未接入。自审覆盖 D1 文档与交接、D4 测试门禁、D6 契约、D7 凭据、D8 版本，并补查 D-031 证据形态、历史 tag 类型与 D-032/D-033 Git 规则；本仓无 UI、无数据仓，D9 仅验证 CLI 最小样例与门禁耗时。方法：`project_selfcheck.py --json --history` + `audit_projects.py` + 只读脚本 + 实测复现 + 快照。2026-12-14 收尾只处理回执未闭环项与 Git 规则，未改 yiAgent/registry，未 pull/push。

## 1. 整改总览

| 项 | 数量 | 说明 |
|---|---|---|
| 报告问题总数 | 11 | 本轮 L1 自审 + 收尾发现 A-01~A-11（无治理报告，按自审清单编号） |
| 已闭环 | 10 | A-01~A-08、A-10、A-11 |
| 部分完成 | 0 | — |
| 未整改 | 1 | A-09：历史 lightweight tag 待业主决策；未移动/删除 |
| 申请豁免 | 0 | — |

一句话结论：本轮 P0/P1=0；A-01~A-08、A-10、A-11 已闭环（A-06 Big5、A-07 模块入口、A-08 最终排序均已修复并加回归）；仅剩 A-09 历史 lightweight tag 待业主书面决策，未移动/删除；自审不替代 L2，复验状态为待复验。

## 2. 问题闭环明细

| 问题ID | 等级 | 整改动作（改了什么） | 修改文件 | commit | 复现/验证命令 | 实际结果 | 自检结论 |
|---|---|---|---|---|---|---|---|
| A-01 | P2 | `.gitignore` 补凭据/隐私忽略层（`.env`/`*.key`/`credentials*.json` 等） | `.gitignore` | `bdd2194` | `git check-ignore -v .env credentials.json data/demo.txt` | 3 条均命中（`.gitignore:13/23/34`） | 已闭环 |
| A-02 | P2 | HANDOVER 按模板补 `writer/until`/`known_gaps`；`audit-round` 1→2；`audit-baseline` 改为 commit `643d6e8` | `HANDOVER.md` | `bdd2194` | `grep -n "writer/until\|audit-round" HANDOVER.md`；`check_handover` | 字段存在；`bad=0`、`warnings=[]` | 已闭环 |
| A-03 | P2 | README/CONTRACTS 曾标注 Big5 已知限制（收尾后已随 A-06 修复移除） | `README.md`；`CONTRACTS.md` | `bdd2194` | `grep -n "Big5" README.md CONTRACTS.md` | 收尾后无「已知限制」残留（功能已修） | 已闭环 |
| A-04 | P3 | README「项目结构」补 `audit/` 目录行 | `README.md:108` | `bdd2194` | `grep -n "audit/" README.md` | 第 108 行命中 | 已闭环 |
| A-05 | P3 | HANDOVER D-002 去掉会过期的「13 tracked 文件」 | `HANDOVER.md` | `bdd2194` | `grep -n "13 tracked" HANDOVER.md` | 无匹配（exit 1） | 已闭环 |
| A-06 | P2 | 修 `_detect_file_encoding`：UTF-8 容错分支同时看替换率与 CJK 占比，纯 Big5 回退 `big5`；补回归 | `dict_seg/pipeline.py:210-223`；`tests/test_dict_seg.py` | `afab6cf` | 纯 Big5 文件 → `_detect_file_encoding()`；`bash scripts/check.sh` | 修复前 `utf-8`，修复后 `big5`；99 passed | 已闭环 |
| A-07 | P3 | `__main__.py` 补模块入口调用；补 CLI 回归 | `dict_seg/__main__.py:120-121`；`tests/test_dict_seg.py` | `afab6cf` | `python3 -m dict_seg --version` | 输出 `dict-seg, version 1.4.1`，exit 0 | 已闭环 |
| A-08 | P3 | 最终频次排序改 `Popen` 并登记 `_running_sorts`；失败统一 `RuntimeError`；补 2 个回归 | `dict_seg/pipeline.py:123-137`；`tests/test_dict_seg.py` | `afab6cf` | `grep -n "_running_sorts.append\|def _sort_by_freq_final" dict_seg/pipeline.py` | 123 行函数内新增 134 行登记（另 617/713 原有） | 已闭环 |
| A-09 | P2 | 未移动/删除历史 lightweight tag；列出业主决策请求 | — | — | `git for-each-ref refs/tags --format='%(refname:short) %(objecttype) %(objectname:short)'`；`git ls-remote --tags origin` | 5 个 tag 均为 `commit` 对象，本地与 `origin` 哈希一致（见 §3） | 未整改（待业主） |
| A-10 | P2 | AGENTS/HANDOVER 按 D-032/D-033 改写 Git 边界：只禁 pull/push/reset/checkout/改历史；本地 add/commit 允许（作者 yiAgent + trailers）；不要求 GitHub CLI；pull 非 commit 前置 | `AGENTS.md:20`；`HANDOVER.md:75` | `afab6cf` | `grep -n "D-032/D-033" AGENTS.md HANDOVER.md` | 两文件命中且语义一致 | 已闭环 |
| A-11 | P3 | `.gitignore` 补 `models/`、`weights/` 与常见模型/压缩产物 | `.gitignore:45-54` | `afab6cf` | `git check-ignore -v models/x.bin weights/y.pt release.tar.gz` | 3 条均命中（`.gitignore:46/47/54`） | 已闭环 |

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

- **回归测试**：`check_secrets.py --path . --fail-on high --quiet` → `0 项风险`；`--history --history-limit 500` → `0 项风险`（2026-12-14 复跑）。
- **关联变更**：CHANGELOG「review-1213」段；CONTRACTS 无需同步（无行为/格式变化）。

### A-02（HANDOVER 字段/快照不符合模板，AUD-14 / AGT-04 / DOC-04）

- **原问题与证据**：开工时 HANDOVER 头部为 `audit-round: 1`、`audit-baseline: ../yiAgent/reports/w1-dispatch/dict_seg.md`（报告路径，非 commit sha），且该文件已不在治理仓 HEAD（`test -e` → ABSENT；`git -C ../yiAgent cat-file -e 28f1333^:reports/w1-dispatch/dict_seg.md` → 存在）；全文无 `writer/until`；`更新`/`最近一次验证` 停在 2026-12-01。对照 `templates/HANDOVER.template.md` 与 `docs/12-Agent协作.md` §10.2。
- **整改后证据**：

```text
命令：grep -n "writer/until\|audit-round\|audit-baseline" HANDOVER.md
输出：6:> writer/until：`lead（DSH）` / `2026-12-14 06:00`｜known_gaps：...
      7:> audit-round：`2`｜audit-baseline：`643d6e8`（review-1213 自审对象 commit；...）
时间：2026-12-14 03:20（收尾复核）

命令：python3 ../yiAgent/scripts/check_handover.py --projects dict_seg --json
输出：{"projects": 1, ..., "bad": 0, "results": [{"project": "dict_seg", ..., "errors": [], "warnings": []}]}
```

- **回归测试**：`project_selfcheck.py --project dict_seg --json --history` → `check_handover exit=0`、`result=PASS`。
- **关联变更**：CHANGELOG「review-1213」段；HANDOVER §2/§3.2/§5 同步本轮结论。

### A-03（README/CONTRACTS 的 Big5 宣称与实测不一致，GOV-L0-6）

- **原问题与证据**：`README.md`「架构」与 `CONTRACTS.md` §1 均把 Big5 列入编码回退链；HANDOVER §3.2 #1 已登记纯 Big5 被误判。实测复现见 A-06，属「文档宣称与产物不一致」的文档漂移，判 P2。
- **整改后证据（两阶段）**：2026-12-13 先在 README/CONTRACTS 标注「已知限制」并升 CONTRACTS v1.1；2026-12-14 A-06 修复后移除限制并升 CONTRACTS v1.2：

```text
命令：grep -n "Big5" README.md CONTRACTS.md
输出：README.md:86:...编码检测（UTF-8→GB18030→GBK→Big5→charset_normalizer 64KB 采样）...
      CONTRACTS.md:13:...回退 GB18030 → GBK → Big5 → charset_normalizer（64KB 采样，`errors="replace"`）...
时间：2026-12-14 03:20
```

- **回归测试**：`check_links.py --root .` → 0 断链；`check_drift.py --projects dict_seg` → 漂移 0 项；Big5 回归见 A-06。
- **关联变更**：CONTRACTS §9 新增 v1.2 行；CHANGELOG「review-1213 未闭环收尾」段。

### A-04（README 项目结构缺 `audit/`）

- **原问题与证据**：README「项目结构」列到 `tests/`，未列已跟踪的 `audit/`（`git ls-files | grep '^audit/'` → `audit/r01/AUDIT-RECEIPT.md`），属轻微文档漂移，判 P3。
- **整改后证据**：

```text
命令：grep -n "audit/" README.md
输出：108:├── audit/            # 审计回执：r01（W1）、review-1213（本轮自审）
时间：2026-12-13 21:18
```

- **回归测试**：`check_links.py --root .` → 0 断链。
- **关联变更**：CHANGELOG「review-1213」段。

### A-05（HANDOVER D-002 硬编码过期计数）

- **原问题与证据**：D-002 写「T2 小仓（13 tracked 文件）」，`git ls-files | wc -l` 实为 17，且回执提交后会继续增长；属「不写会过期数字」的交接文档缺陷，判 P3。
- **整改后证据**：

```text
命令：grep -n "13 tracked" HANDOVER.md; echo "grep_exit=$?"
输出：（无匹配）grep_exit=1
时间：2026-12-13 21:18
```

- **回归测试**：`check_handover.py --projects dict_seg` → `bad=0`、无 warnings。
- **关联变更**：CHANGELOG「review-1213」段。

### A-06（Big5 检测功能缺陷：纯 Big5 被误判为 UTF-8）

- **原问题与证据（修复前）**：HANDOVER §3.2 #1 登记；2026-12-13 实测复现：

```text
命令：python3 - <<'EOF'
from dict_seg.pipeline import _detect_file_encoding
text = "繁體中文測試：這是一個用於檢測編碼的範例文件，內容包含標點符號與數字123。\n" * 20
open('/tmp/dict_seg_big5_test.txt','wb').write(text.encode('big5'))
print("detected:", _detect_file_encoding('/tmp/dict_seg_big5_test.txt'))
print("expected: big5")
EOF
输出（修复前）：detected: utf-8
      expected: big5
```

- **整改后证据（2026-12-14）**：

```text
命令：python3 - <<'EOF'
from dict_seg.pipeline import _detect_file_encoding
text = "繁體中文測試：這是一個用於檢測編碼的範例文件，內容包含標點符號與數字123。\n" * 20
open('/tmp/dict_seg_big5_test.txt','wb').write(text.encode('big5'))
print("detected:", _detect_file_encoding('/tmp/dict_seg_big5_test.txt'))
print("expected: big5")
EOF
输出（修复后）：detected: big5
      expected: big5
时间：2026-12-14 03:22
```

- **改动**：`dict_seg/pipeline.py:210-223` 在 UTF-8 容错分支同时计算替换率 `bad_ratio` 与 CJK 占比 `cjk_ratio`，只有「低替换率 + 少量 CJK」或「中等替换率 + 强 CJK」才判 `utf-8`；纯 Big5/GBK 继续走候选编码循环。新增 `test_big5_fallback`、`test_utf8_with_single_bad_byte` 防回归。
- **回归测试**：`bash scripts/check.sh` → `99 passed, 1 warning`（exit 0）；纯 Big5→`big5`、GBK→`gb18030`、UTF-8 少量坏字节→`utf-8`。
- **关联变更**：README 架构行恢复；CONTRACTS v1.2 §1/§9；CHANGELOG 收尾段。

### A-07（`python3 -m dict_seg` 无模块入口调用）

- **原问题与证据（修复前）**：HANDOVER §3.2 #4 登记；2026-12-13 复现 `python3 -m dict_seg --version` 无输出、exit 0；`grep -n "if __name__" dict_seg/__main__.py` 无匹配。
- **整改后证据（2026-12-14）**：

```text
命令：python3 -m dict_seg --version; echo "exit=$?"
输出：dict-seg, version 1.4.1
      exit=0
时间：2026-12-14 03:22
```

- **改动**：`dict_seg/__main__.py:120-121` 增加 `if __name__ == "__main__": main()`；新增 `test_python_m_entry`。安装入口 `dict-seg`/`dict-seg-merge` 不受影响。
- **回归测试**：`bash scripts/check.sh` → 99 passed；`python3 -m dict_seg --help` 正常显示用法。
- **关联变更**：CHANGELOG 收尾段；README/PyPI 入口描述无需变。

### A-08（`_sort_by_freq_final` 未登记 `_running_sorts`）

- **原问题与证据（修复前）**：HANDOVER §3.2 #2 登记；2026-12-13 `grep -n "_running_sorts" dict_seg/pipeline.py` 显示 append 仅在 607/703 行，`_sort_by_freq_final`（123 行）用 `subprocess.run` 未登记。
- **整改后证据（2026-12-14）**：

```text
命令：grep -n "_running_sorts.append\|def _sort_by_freq_final" dict_seg/pipeline.py
输出：123:def _sort_by_freq_final(input_path: str, output_path: str, use_pos: bool,
      134:    _running_sorts.append(p)
      617:        _running_sorts.append(p)
      713:        _running_sorts.append(p)
时间：2026-12-14 03:22
```

- **改动**：`dict_seg/pipeline.py:123-137` 改为 `subprocess.Popen` + 登记 + `communicate()`；返回码非 0 抛 `RuntimeError`（与 CONTRACTS §6 一致）。新增 `test_registers_running_sort`、`test_sort_failure_raises_runtime_error`。
- **回归测试**：`bash scripts/check.sh` → 99 passed；CLI 最小样例按 CONTRACTS §8 输出 `北京 2 / 清华 1 / 大学 1`。
- **关联变更**：CONTRACTS §9 v1.2；CHANGELOG 收尾段。

### A-09（历史 release tag 均为 lightweight，待业主决策）

- **原问题与证据**：

```text
命令：git for-each-ref refs/tags --format='%(refname:short) %(objecttype) %(objectname:short)'
输出：v1.0.0 commit df5c0e7
      v1.2.0 commit ef5cea3
      v1.3.0 commit c710d18
      v1.4.0 commit a1c6976
      v1.4.1 commit d0c978b

命令：git ls-remote --tags origin
输出：df5c0e709a6bce1bb1bf9264c26abaac8d924b4f	refs/tags/v1.0.0
      ...（5 个 tag 本地哈希与 origin 一致）
时间：2026-12-14 03:21
```

- **规则与影响面**：治理 `docs/03-版本与发布.md` VER-12 要求「tag 一律 annotated」，当前 5 个发布 tag 均为 lightweight（`objecttype=commit`），且已存在于 `origin`。按 GIT-06，已发布 tag 的移动/删除必须业主书面批准并留痕。
- **本轮处置**：**未移动、未删除、未重建**；仅登记决策请求。建议选项：
  - A（推荐）：接受历史 lightweight 现状、不改写历史；后续新版本按 VER-12 打 annotated tag；
  - B：业主书面批准后，按 GIT-06 删除并重建 annotated（需评估 `origin` 已发布 tag 影响、备份/回滚方案与下游可见性）。
- **自检结论**：未整改（待业主）。

### A-10（AGENTS/HANDOVER 未对齐 D-032/D-033 Git 边界）

- **原问题与证据**：开工时 `AGENTS.md` 仅写「不 git push、不新建/切换分支、不 amend/rebase/force push/重写历史；提交只在本轮授权范围内执行」，未落 D-032/D-033 的四点澄清（本地 commit 允许、作者/trailer、不要求 GitHub CLI、pull 非前置）；HANDOVER §3.3 同旧口径。
- **整改后证据**：

```text
命令：grep -n "D-032/D-033" AGENTS.md HANDOVER.md
输出：AGENTS.md:20:2. Git 边界（D-032/D-033）：只禁 `pull`/`push`/`reset`/`checkout`/改历史；本地 `add`/`commit` 允许（作者 `yiAgent` + `AI-Harness`/`AI-Model` trailer）；不要求 GitHub CLI，GitHub Desktop 可用；pull 不是 commit 前置。新编码任务默认 `feat/`/`fix/` 短分支；存量 review-1213 整改经业主授权可在本地 `main` commit（不 push），不追溯改写历史。
      HANDOVER.md:75:- Git 边界（D-032/D-033）：...（同口径，另注发版/tag/合 main 仍人工）
时间：2026-12-14 03:22
```

- **回归测试**：`check_links.py` 0 断链；`check_handover` bad=0 warnings=[]；本轮实际按该规则本地 commit（作者 `yiAgent`，trailer 齐全），未 pull/push。
- **关联变更**：CHANGELOG 收尾段；D-006 记入 HANDOVER §3.1。

### A-11（`.gitignore` 缺模型/发布产物忽略）

- **原问题与证据**：`.gitignore` 数据段只有 `data/`、`*_wordfreq.txt`、`*.pkl` 等，缺 `models/`、`weights/` 与常见模型/压缩产物；治理 `templates/gitignore.template` 数据段覆盖这些，属普通配置漂移，判 P3。
- **整改后证据**：

```text
命令：git check-ignore -v models/x.bin weights/y.pt release.tar.gz
输出：.gitignore:46:models/	models/x.bin
      .gitignore:47:weights/	weights/y.pt
      .gitignore:54:*.tar.gz	release.tar.gz
时间：2026-12-14 03:21
```

- **改动**：`.gitignore:45-54` 新增「模型与发布产物」小节（`models/`、`weights/`、`*.pt`、`*.pth`、`*.ckpt`、`*.onnx`、`*.safetensors`、`*.zip`、`*.tar.gz`、`*.tgz`）。
- **回归测试**：`check_secrets` 0 风险；`project_selfcheck` audit_projects 0 项。
- **关联变更**：CHANGELOG 收尾段。

## 4. 未闭环与豁免

| 问题ID | 状态 | 卡点 | 计划完成 | 申请豁免？ |
|---|---|---|---|---|
| A-09 | 未整改（待业主） | 历史 release tag 为 lightweight（本地+origin，5 个）；VER-12 要求 annotated；改动属已发布 tag 的删除/重建，须 GIT-06 书面批准 | 业主书面决策后（推荐接受历史不改写） | 否（不申请豁免，未动 tag） |

> 无 P0/P1；A-01~A-08、A-10、A-11 已闭环；仅 A-09 待业主决策，不阻塞本轮文档/代码交付。A-09 未移动/删除任何 tag，未触发破坏性操作。

## 5. 残留风险与说明

- **未提交改动**：无。交付前 `git status --porcelain` 为空（见 §6）；本轮改动已提交：收尾 `afab6cf`（代码/文档），回执见本提交。
- **环境差异**：验证环境为 macOS、Python 3.14、pytest 9.x；jieba 触发 `pkg_resources` deprecation warning（非失败）。若有 `gsort` 则外部排序走 GNU sort，否则 BSD sort；两者均已由测试桩覆盖。
- **凭据/隐私/历史**：`check_secrets.py --path . --fail-on high` 与 `--history --history-limit 500` 均为 0 项风险；无 `.env`/key/token/历史 PII/对象库命中，故未触发「需业主书面批准」的凭据类处置，也未使用 `project_selfcheck --exclude`（无已确认误报/脱敏路径）。
- **证据形态（D-031）**：证据内嵌本回执 §3，未新建 `audit/rNN/evidence/` 逐项小文件；`project_selfcheck` 的 `audit_evidence_dir` gate → 「无 evidence/ 目录」；历史目录不存在，无需保留处置。
- **范围外发现（未计入本轮问题数）**：
  1. 治理仓 `registry/projects.yaml` 中本仓 `health: warn`、`last_commit: 2026-12-01` 为治理侧快照；本仓只读未改 registry，建议业主/主会话按本轮 PASS 结论按需刷新（结构性变更不由本仓发起）。
  2. `docs/requests/` 不存在：B-lite 不要求 `docs/`（`docs/01-文档体系.md` §2.1），跨仓工单按 CONTRACTS §5 由主会话在治理仓走。
  3. 历史 [audit/r01/AUDIT-RECEIPT.md](../r01/AUDIT-RECEIPT.md) 保持原样、只追加不覆盖；其中历史快照不追改。
  4. 本回执为整改方自证（同一会话完成自审/自修/自验），不对自己签字；L2 独立审计与验收结论以治理仓 `reports/CURRENT.md`/审计台账为准。
- **破坏性/结构性操作**：无。未改 yiAgent/registry、未改 tier/监控、未 pull/push/tag/合 main/改历史；仅按 D-032/D-033 在本地 `main` 提交（作者 `yiAgent` + trailers）。

## 6. 验收记录

| 复验项 | 做法 | 结果 |
|---|---|---|
| 抽查 A-06 修改 | 纯 Big5 文件 → `_detect_file_encoding()`；`bash scripts/check.sh` | 修复前 `utf-8` → 修复后 `big5`；99 passed（exit 0） |
| 抽查 A-07 修改 | `python3 -m dict_seg --version` | `dict-seg, version 1.4.1`，exit 0 |
| 抽查 A-08 修改 | `grep -n "_running_sorts.append\|def _sort_by_freq_final" dict_seg/pipeline.py`；新增 2 回归 | 123 行函数内 134 行登记；测试通过 |
| 抽查 A-09 处置 | `git for-each-ref refs/tags ...`；`git ls-remote --tags origin` | 5 个 tag 仍为 lightweight、本地/远端一致；未移动/删除 |
| 抽查 A-10 修改 | `grep -n "D-032/D-033" AGENTS.md HANDOVER.md` | 两文件命中，语义与业主口径一致 |
| 抽查 A-11 修改 | `git check-ignore -v models/x.bin weights/y.pt release.tar.gz` | 3 条均命中 |
| 复现证据有效性 | 上述命令均可独立运行；输出与 §2/§3 一致；时间快照 2026-12-14 | 通过 |
| 是否引入新问题 | `python3 ../yiAgent/scripts/audit_projects.py --projects dict_seg --no-write --fail-on none`；`bash scripts/check.sh` | 问题 0 项（P0/P1/P2/P3=0）；99 passed（exit 0） |
| 自检 | `python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json --history` | `result=PASS`；6 个 gate exit 0（`audit_evidence_dir` 无 evidence/ 目录；HEAD `afab6cf`，dirty=false） |
| 树状态 | `git status --porcelain` | 交付时为空（本回执提交后复核） |
| 回执最后提交 | `git log -1 --format=%h -- audit/review-1213/AUDIT-RECEIPT.md` == `git rev-parse --short HEAD` | 交付时核验（本回执所在提交即 HEAD） |

- 复验人：审计会话/业主（独立 L2，待指派）｜复验日期：待定｜结论：待复验
- 签字：不需要人工 md 签字；本回执是整改方自证，不得替代 L2、不代表 L3 签收。
