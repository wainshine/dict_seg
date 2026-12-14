# dict-seg 审计回执 — 2026-12-14

> 回执ID：`RCPT-DSEG-20261214-01`｜对应报告ID：`none`（业务仓自服务自审，无治理侧审计报告；自审不替代 L2）
> 审计轮次：`3`（review-1214，L1 自审/自修/自验）｜整改执行：lead（DSH 主会话，未启用子智能体）｜回执提交：`2026-12-14`｜复验状态：待复验
> 整改基线：`audit-baseline: ed00f67`（review-1214 自审对象 commit）｜整改提交：`5c25646`｜当前 HEAD：`5c25646`（回执提交后的交付 HEAD 见 §6）
> 自检：`python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json --run-tests --history` → `result=PASS`（HEAD `5c25646`、`dirty=false`；6 个 gate exit 0；2026-12-14 20:54）

审计范围与方法：本仓在 `registry/projects.yaml` 已登记（T2、`doc_profile: B-lite`，无 `monitored: false` 即默认监控），按监控仓用 `project_selfcheck.py`，未用只读脚本冒充未接入。按 yiAgent `docs/14-项目注册与接入.md` §14.3.1 自服务闭环执行：读本仓 `AGENTS.md`/`HANDOVER.md`/`CONTRACTS.md`/`README.md`/`CHANGELOG.md` 与治理仓 `AGENTS.md`/`docs/QUICKSTART.md`/`docs/14-项目注册与接入.md` §14.3.1/§14.4 及回执模板；跑 `project_selfcheck --run-tests --history`、`audit_projects`（`--no-write`）、`check_links`、`check_handover`、`check_drift`、`check_secrets --history`、`bash scripts/check.sh`，并做只读实测复现。覆盖 D1 文档/交接、D4 测试门禁、D6 契约、D7 凭据/隐私、D8 版本、D-031 证据形态与 D-032/D-033 Git 规则；本仓无 UI、无数据仓。治理仓只读；未 pull/push/tag/改历史/改 registry/tier/监控。本轮为自审，不替代 L2。

## 1. 整改总览

| 项 | 数量 | 说明 |
|---|---|---|
| 报告问题总数 | 6 | 本轮自审发现 A-01~A-06（无治理报告，ID 为本轮自审定义，不复用 review-1213 编号） |
| 已闭环 | 6 | A-01~A-06 均修复并留证据；代码项补回归 |
| 部分完成 | 0 | — |
| 未整改 | 0 | — |
| 申请豁免 | 0 | — |

一句话结论：本轮自审 P0/P1=0；P2×1（A-01 UTF-8 BOM 输入）与 P3×5（A-02~A-06）全部闭环；`bash scripts/check.sh` 104 passed（exit 0）、`project_selfcheck --run-tests --history` `result=PASS`；历史 review-1213 的 A-09（lightweight tag 待业主）保持未动、未重复计数；本回执为自审，不替代 L2，复验状态待复验。

## 2. 问题闭环明细

> 本轮无治理报告，问题ID（A-01~A-06）为本轮自审定义；文件路径均相对本仓根，行号以交付 HEAD 为准。

| 问题ID | 等级 | 整改动作（改了什么） | 修改文件 | commit | 复现/验证命令 | 实际结果 | 自检结论 |
|---|---|---|---|---|---|---|---|
| A-01 | P2 | UTF-8 BOM 输入被当普通 UTF-8：检测返回 `utf-8`，读取保留 BOM，输出带 BOM 且首词与无 BOM 同词分列两行（违反 INV-1）；修复为检测返回 `utf-8-sig`、读取剥离 BOM，merge 输入拼接跳过 BOM，并补 3 个 BOM 回归 | `dict_seg/pipeline.py:208-210,711-713`; `tests/test_dict_seg.py:269-274,590-604,754-768`; `README.md:86`; `CONTRACTS.md:3,13,107`; `CHANGELOG.md` | `5c25646` | `python3 -m pytest tests/test_dict_seg.py -q -k bom`；`bash scripts/check.sh` | 3 passed（101 deselected）；104 passed（exit 0）；BOM 输出首字节不再含 EF BB BF | 已闭环 |
| A-02 | P3 | `dict-seg-merge` 输入为文件时未校验，进入流水线后报 `RuntimeError: Sort failed: sort: Not a directory`；修复为 API 抛 `NotADirectoryError`、CLI 参数 `file_okay=False`（exit 2），并补 3 个回归 | `dict_seg/pipeline.py:675-676`; `dict_seg/__main__.py:75-76`; `tests/test_dict_seg.py:770-776,971-988`; `CONTRACTS.md:73,107`; `CHANGELOG.md` | `5c25646` | `d=$(mktemp -d); printf '品牌\t5\n' > "$d/a_wordfreq.txt"; dict-seg-merge "$d/a_wordfreq.txt"; echo exit=$?`；`python3 -m pytest tests/test_dict_seg.py -q -k "rejects_file or merge_cli_dir"` | `Error: Invalid value for 'INPUT_PATH': ... is a file.`；`exit=2`；3 passed；104 passed | 已闭环 |
| A-03 | P3 | README 的 Python API 示例在 macOS 顶层调用 `run_pipeline()`（`spawn`）缺主模块保护说明，照抄会触发 multiprocessing `RuntimeError`/子进程重复导入；README 补 macOS 调用注意，CONTRACTS 补平台约束 | `README.md:147`; `CONTRACTS.md:87,107`; `CHANGELOG.md` | `5c25646` | `grep -n "macOS 脚本调用注意" README.md`；`grep -n "平台约束" CONTRACTS.md`；`python3 -c "import multiprocessing as mp; print(mp.get_context().get_start_method())"` | `README.md:147`、`CONTRACTS.md:87` 命中；启动方式 `spawn` | 已闭环 |
| A-04 | P3 | README 文档漂移：项目结构 audit 行仍把 review-1213 写为「本轮」、未列 review-1214；`merged*` 排除描述与代码 `"merged" not in basename` 不一致；同步为名单与代码精确口径 | `README.md:48,108`; `CHANGELOG.md` | `5c25646` | `grep -n "review-1214" README.md`；`sed -n '48p' README.md` | `README.md:108` 列 review-1214；`48` 行写明「文件名含 `wordfreq` 且不含 `merged`」 | 已闭环 |
| A-05 | P3 | HANDOVER 轮次/元信息滞后（audit-round=2、baseline=643d6e8、writer/until 过期、只写 review-1213）；AGENTS Git 规则只覆盖 review-1213 且缺 D-031 证据/回执规则；更新为 audit-round=3/baseline=ed00f67/until=2026-12-15 06:00、补 D-007 与 §3.2/§3.3/§5，AGENTS 升 v1.2 并增第 8 条 | `HANDOVER.md`; `AGENTS.md:3,20,26`; `CHANGELOG.md` | `5c25646` | `sed -n '7p' HANDOVER.md`；`grep -n "自服务回执" AGENTS.md`；`python3 ../yiAgent/scripts/check_handover.py --root /Users/wainshine/newAI --projects dict_seg --json` | `audit-round 3 / baseline ed00f67`；`AGENTS.md:26` 命中；`bad=0`、`warnings=[]` | 已闭环 |
| A-06 | P3 | `.gitignore` 相对治理模板七层缺系统/编辑器、Python 虚拟环境/缓存、临时/大文件、敏感样例等层（核心凭据/数据/模型层已有）；按 `templates/gitignore.template` 补齐并保持已跟踪文件 0 命中 | `.gitignore`; `CHANGELOG.md` | `5c25646` | `git check-ignore -v .venv/x .idea/x .coverage htmlcov/x temp/x release/x x.pdf`；`git ls-files -ci --exclude-standard` | 7 条均命中（`.gitignore:13/25/16/18/108/90/94`）；被忽略的已跟踪文件 0 | 已闭环 |

## 3. 逐条证据

### A-01（UTF-8 BOM 输入产生带 BOM 输出与重复首词）

- **原问题与证据**（基线 `ed00f67`）：`dict_seg/pipeline.py` 的 `_detect_file_encoding` 只按 UTF-8 解码判断，`b"\xef\xbb\xbf"` 被保留为正文；读取路径用返回的 `utf-8`，BOM 随首词进入计数。自审时用带 `__main__` 保护的临时脚本（`workers=1`）实测：

```text
命令（基线 ed00f67，临时脚本；输入 = b"\xef\xbb\xbf" + "北京\t清华\n北京\t大学\n" 的 UTF-8）：
run_pipeline("/tmp/ds_probe/bom.txt", output_path="/tmp/ds_probe/out.txt",
             pre_seg=True, min_freq=1, force=True, workers=1)
输出（修复前）：
detected: utf-8
raw: b'\xef\xbb\xbf\xe5\x8c\x97\xe4\xba\xac\t1\n\xe6\xb8\x85\xe5\x8d\x8e\t1\n\xe5\xa4\xa7\xe5\xad\xa6\t1\n\xe5\x8c\x97\xe4\xba\xac\t1\n'
说明：输出首字节为 EF BB BF；「北京」因 BOM 前缀分裂为两行，违反 CONTRACTS INV-1「输出 UTF-8 无 BOM」。
时间：2026-12-14 20:47
```

- **整改后证据**：

```text
命令（仓库根）：
python3 - <<'EOF'
import os, tempfile
from dict_seg.pipeline import _detect_file_encoding
p = os.path.join(tempfile.mkdtemp(), "bom.txt")
with open(p, "wb") as f:
    f.write(b"\xef\xbb\xbf" + "你好".encode("utf-8"))
print(_detect_file_encoding(p))
EOF
输出：utf-8-sig

命令：python3 /tmp/ds_probe/probe_after.py
输出（修复后）：
detected: utf-8-sig
raw: b'\xe5\x8c\x97\xe4\xba\xac\t2\n\xe6\xb8\x85\xe5\x8d\x8e\t1\n\xe5\xa4\xa7\xe5\xad\xa6\t1\n'
说明：输出无 BOM，「北京」正确合并为一行（频次 2）。
时间：2026-12-14 20:51-20:54
```

- **改动**：`dict_seg/pipeline.py:208-210` 对 `sample.startswith(b"\xef\xbb\xbf")` 返回 `utf-8-sig`；`dict_seg/pipeline.py:711-713` 的 merge 输入拼接跳过每个文件开头的 BOM。`README.md:86` 编码检测链、`CONTRACTS.md:13` 编码输入口径同步。
- **回归测试**：更新 `test_utf8_bom`（期望 `utf-8-sig` 并验证读取剥离）；新增 `test_utf8_bom_input_stripped`、`test_merge_bom_input_stripped`。`python3 -m pytest tests/test_dict_seg.py -q -k bom` → `3 passed, 101 deselected`；`bash scripts/check.sh` → `104 passed, 1 warning`（exit 0）。
- **关联变更**：CHANGELOG「未发布（review-1214 自审）」；CONTRACTS 升至 v1.3（§9 变更记录）；无版本号变更（不发布）。

### A-02（`dict-seg-merge` 文件输入报错不清晰）

- **原问题与证据**（基线 `ed00f67`）：

```text
命令（基线 ed00f67，Python API）：
python3 - <<'EOF'
import tempfile, os
from dict_seg.pipeline import merge_wordfreq_files
d = tempfile.mkdtemp(prefix='ds_merge_probe_')
p = os.path.join(d, 'a_wordfreq.txt')
open(p, 'w', encoding='utf-8').write('品牌\t5\n颜色\t3\n')
try:
    merge_wordfreq_files(p, min_freq=1, force=True)
except Exception as e:
    print(type(e).__name__, e)
EOF
输出（修复前）：RuntimeError Sort failed: sort: Not a directory
原因：输入为文件时默认输出路径变成 "<file>/merged_..._wordfreq.txt"，直到外部 sort 才失败；CLI 参数未限制为目录。
时间：2026-12-14 20:48
```

- **整改后证据**：

```text
命令：
rm -rf /tmp/ds_merge_probe_demo && mkdir -p /tmp/ds_merge_probe_demo
printf '品牌\t5\n' > /tmp/ds_merge_probe_demo/a_wordfreq.txt
dict-seg-merge /tmp/ds_merge_probe_demo/a_wordfreq.txt; echo "exit=$?"
输出（修复后）：
Error: Invalid value for 'INPUT_PATH': Directory '/tmp/ds_merge_probe_demo/a_wordfreq.txt' is a file.
exit=2

命令（API）：
python3 - <<'EOF'
from dict_seg.pipeline import merge_wordfreq_files
try:
    merge_wordfreq_files("/tmp/ds_merge_probe_demo/a_wordfreq.txt")
except Exception as e:
    print(type(e).__name__ + ":", e)
EOF
输出：NotADirectoryError: Input must be a directory: /tmp/ds_merge_probe_demo/a_wordfreq.txt
时间：2026-12-14 20:55
```

- **改动**：`dict_seg/pipeline.py:675-676` 在收集前校验「存在但不是目录」；`dict_seg/__main__.py:75-76` 将 `dict-seg-merge` 的位置参数改为 `click.Path(exists=True, file_okay=False, readable=True)`；`dict-seg`（分词）仍允许单文件输入。
- **回归测试**：新增 `test_merge_rejects_file_input`、`test_merge_cli_rejects_file_input`，并新增 `test_merge_cli_dir` 确认目录输入仍成功。`python3 -m pytest tests/test_dict_seg.py -q -k "rejects_file or merge_cli_dir"` → `3 passed, 101 deselected`；`bash scripts/check.sh` → `104 passed`（exit 0）。
- **关联变更**：CONTRACTS §6 增加「merge 输入不是目录」失败模式行、§9 v1.3；CHANGELOG「未发布（review-1214 自审）」。

### A-03（README Python API 缺 macOS spawn 主模块保护说明）

- **原问题与证据**：`dict_seg/pipeline.py:521` 在 macOS 明确使用 `mp.get_context("spawn")`；当前环境 `mp.get_context().get_start_method()` 为 `spawn`。README「Python API」代码块（修复前 122-145 行）在模块顶层直接调用 `run_pipeline(...)`，未说明 Python multiprocessing 的主模块保护要求；自审时按旧示例在 `/tmp` 脚本顶层调用实测触发 `RuntimeError: An attempt has been made to start a new process before the current process has finished its bootstrapping phase`（已停止子进程，未把该复现作为回归以避免 spawn 风暴）。

```text
命令：
grep -n 'get_context("spawn")' dict_seg/pipeline.py
python3 -c "import multiprocessing as mp; print(mp.get_context().get_start_method())"
输出：
521:            ctx = (mp.get_context("spawn") if sys.platform == "darwin"
spawn
时间：2026-12-14 20:48
```

- **整改后证据**：

```text
命令：
grep -n "macOS 脚本调用注意" README.md
grep -n "平台约束" CONTRACTS.md
输出：
147:> **macOS 脚本调用注意**：`run_pipeline()` 在 macOS 使用 `spawn` 多进程；脚本中调用请置于 `if __name__ == "__main__":` 保护下（Python multiprocessing 要求），否则子进程会重复导入主模块并报 `RuntimeError`。`merge_wordfreq_files()` 不启进程池，不受此限制；REPL/管道输入无法定位主模块，建议写入脚本运行。
87:平台约束：macOS 下 `run_pipeline()` 使用 `spawn`；Python 脚本调用须置于 `if __name__ == "__main__":` 下，否则 multiprocessing 抛 `RuntimeError`（`merge_wordfreq_files()` 不启进程池，不受影响）。
时间：2026-12-14 20:55
```

- **回归/验证**：文档改动无代码回归；`bash scripts/check.sh` → `104 passed`（exit 0）；`check_links --root .` → 0 断链。
- **关联变更**：CHANGELOG「未发布（review-1214 自审）」；CONTRACTS §7 平台约束与 §9 v1.3。

### A-04（README audit 行与 `merged` 排除描述滞后）

- **原问题与证据**（基线 `ed00f67`）：

```text
命令：
grep -n "review-1213（本轮自审）" README.md
sed -n '48p' README.md
grep -n '"merged" not in' dict_seg/pipeline.py
输出（修复前）：
108:├── audit/            # 审计回执：r01（W1）、review-1213（本轮自审）
48:...`merged*` 排除仅存在于 dict-seg-merge（它不收集已合并文件）...
680:                 and "merged" not in os.path.basename(f)]
时间：2026-12-14 20:49
```

- **整改后证据**：

```text
命令：
grep -n "review-1214" README.md
sed -n '48p' README.md
输出：
108:├── audit/            # 审计回执：r01（W1）、review-1213、review-1214（自审）
48:文件夹分词时自动排除文件名含 `wordfreq` 的文件（含默认命名的 `merged_*_wordfreq.txt`），避免循环处理。注意：分词排除只认 `wordfreq` 字样；dict-seg-merge 只收集文件名含 `wordfreq` 且不含 `merged` 的文件（默认合并输出 `merged_*` 不参与再合并）；自定义 `-o` 输出名若不含 `wordfreq`，重跑目录前请自行移出。
时间：2026-12-14 20:55
```

- **回归/验证**：`check_links --root .` → 扫描 7 个 Markdown、相对链接 0 断链；`check_drift --projects dict_seg` → 漂移 0 项。
- **关联变更**：CHANGELOG「未发布（review-1214 自审）」。

### A-05（HANDOVER/AGENTS 轮次与规则元信息滞后）

- **原问题与证据**（基线 `ed00f67`）：

```text
命令：
grep -nE "audit-round|writer/until" HANDOVER.md
grep -n "review-1213" AGENTS.md
输出（修复前）：
6:> writer/until：`lead（DSH）` / `2026-12-14 06:00`｜known_gaps：...
7:> audit-round：`2`｜audit-baseline：`643d6e8`（review-1213 自审对象 commit；...）
20:2. Git 边界（D-032/D-033）：...存量 review-1213 整改经业主授权可在本地 `main` commit（不 push）...
时间：2026-12-14 20:49
```

- **整改后证据**：

```text
命令：
sed -n '7p' HANDOVER.md
grep -n "自服务回执" AGENTS.md
python3 ../yiAgent/scripts/check_handover.py --root /Users/wainshine/newAI --projects dict_seg --json
输出：
7:> audit-round：`3`｜audit-baseline：`ed00f67`（review-1214 自审对象 commit；上一轮 review-1213 收尾；...）
26:8. 自服务回执（D-031/D-005）：本轮 review-1214 回执落 `audit/review-1214/AUDIT-RECEIPT.md`；证据内嵌回执，不新建 `audit/rNN/evidence/` 逐项小文件；历史 `audit/r01`、`audit/review-1213` 只追加不覆盖；自审不替代 L2。
{"projects": 1, "peripheral_exempt": [], "bad": 0, "results": [{"project": "dict_seg", ..., "errors": [], "warnings": []}]}
时间：2026-12-14 20:54-20:55
```

- **改动**：`HANDOVER.md` 头部 `audit-round=3`、`audit-baseline=ed00f67`、`writer/until=2026-12-15 06:00`，§1 最近验证/提交、§2 待办、§3.1 D-007、§3.2 已知问题 #7/#8、§3.3 轮次路径、§4 104 passed/自检命令、§5 下一步与 review-1214 关联链接；`AGENTS.md` 升 v1.2，Git 规则覆盖 review-1213/review-1214，新增第 8 条回执/证据规则；`CHANGELOG.md` 增加 review-1214 段。
- **回归/验证**：`check_handover` `bad=0`、`warnings=[]`；`check_links` 0 断链；`bash scripts/check.sh` 104 passed；AGENTS.md 45 行（B-lite ≤60）。
- **关联变更**：CHANGELOG「未发布（review-1214 自审）」。

### A-06（`.gitignore` 相对治理模板缺省层）

- **原问题与证据**（基线 `ed00f67`）：

```text
命令：
git check-ignore -v .venv/x .idea/x .coverage htmlcov/x temp/x release/x x.pdf
echo "ignore_exit=$?"
输出（修复前）：（无输出）
ignore_exit=1
说明：凭据、数据、模型/发布产物层已有（review-1213 A-01/A-11 补过），但模板中的系统/编辑器、Python 虚拟环境/缓存、临时/大文件、敏感样例层缺失；核心风险层未绕过。
时间：2026-12-14 20:49
```

- **整改后证据**：

```text
命令：
git check-ignore -v .venv/x .idea/x .coverage htmlcov/x temp/x release/x x.pdf
git ls-files -ci --exclude-standard
输出：
.gitignore:13:.venv*/	.venv/x
.gitignore:25:.idea/	.idea/x
.gitignore:16:.coverage	.coverage
.gitignore:18:htmlcov/	htmlcov/x
.gitignore:108:temp/	temp/x
.gitignore:90:release/	release/x
.gitignore:94:*.pdf	x.pdf
（第二条命令无输出，已跟踪文件被误忽略数 = 0）
时间：2026-12-14 20:55
```

- **回归/验证**：`check_secrets --path . --fail-on high --quiet --history` → 0 项风险；`project_selfcheck` 的 `audit_projects` → `issues=0 P0=0 P1=0 P2=0`。
- **关联变更**：CHANGELOG「未发布（review-1214 自审）」。

## 4. 未闭环与豁免

| 问题ID | 状态 | 卡点 | 计划完成 | 申请豁免？ |
|---|---|---|---|---|
| — | — | 本轮 A-01~A-06 已全部闭环，无新未闭环项 | — | — |

> 本轮无 P0/P1；无新申请豁免。历史 review-1213 A-09（`v1.0.0~v1.4.1` 为 lightweight tag，本地与 `origin` 一致）仍待业主书面决策，本轮**未移动、未删除、未重建**，不重复开号、不申请豁免；见 [audit/review-1213/AUDIT-RECEIPT.md](../review-1213/AUDIT-RECEIPT.md) §4/§6。

## 5. 残留风险与说明

- **未提交改动**：无。整改提交 `5c25646`；回执与本文件收口改动随回执提交落盘；交付时 `git status --porcelain` 为空（见 §6，回执提交后复核）。
- **环境差异**：验证环境 macOS、Python 3.14、pytest 9.x；macOS `run_pipeline` 使用 `spawn`，jieba 触发 `pkg_resources` deprecation warning（非失败）。当前环境无外部服务/网络依赖。测试耗时约 31s（<60s 冒烟要求）。
- **凭据/隐私/历史**：`check_secrets.py --path . --fail-on high --quiet --history` → 0 项风险；未新增真实个人隐私/凭据/数据；未使用 `--exclude`。本轮未接触历史提交重写或 tag 操作。
- **证据形态（D-031）**：证据全部内嵌本回执 §3，未新建 `audit/rNN/evidence/` 逐项小文件；`project_selfcheck` 的 `audit_evidence_dir` gate → 「无 evidence/ 目录」。
- **继承未闭环（非本轮新增）**：review-1213 A-09（历史 lightweight tag 待业主决策）；本仓 `registry`/`health`/`last_commit` 为治理侧快照，治理仓只读未改（registry 当前 `health: warn`）。本仓无 `docs/requests/`（B-lite 不要求），跨仓工单由主会话在治理仓走。
- **Git/写操作边界**：仅在本地 `main` 提交（GIT-14：作者 `yiAgent` + `AI-Harness:/AI-Model:` trailer；D-033 存量整改本地 main commit，不 push）；未 pull/push/reset/checkout/改历史；未改 registry/tier/监控、未 tag、未改发版产物。治理仓全程只读。
- **自审边界**：本回执为整改方自证（同一会话自审/自修/自验），不对自己签字、不替代 L2；验收以治理侧 `reports/CURRENT.md` /审计台账为准。

## 6. 验收记录

| 复验项 | 做法 | 结果 |
|---|---|---|
| 抽查 A-01 修改 | `python3 -m pytest tests/test_dict_seg.py -q -k bom`；`bash scripts/check.sh` | 3 passed；104 passed（exit 0） |
| 抽查 A-02 修改 | `d=$(mktemp -d); printf '品牌\t5\n' > "$d/a_wordfreq.txt"; dict-seg-merge "$d/a_wordfreq.txt"; echo exit=$?`；回归 `-k "rejects_file or merge_cli_dir"` | 清晰参数错误 + `exit=2`；3 passed |
| 抽查 A-03 修改 | `grep -n "macOS 脚本调用注意" README.md`；`grep -n "平台约束" CONTRACTS.md`；`python3 -c "import multiprocessing as mp; print(mp.get_context().get_start_method())"` | README.md:147、CONTRACTS.md:87；`spawn` |
| 抽查 A-04 修改 | `grep -n "review-1214" README.md`；`sed -n '48p' README.md`；`python3 ../yiAgent/scripts/check_links.py --root .` | audit 行列入 review-1214；`merged` 描述与代码一致；0 断链 |
| 抽查 A-05 修改 | `sed -n '7p' HANDOVER.md`；`python3 ../yiAgent/scripts/check_handover.py --root /Users/wainshine/newAI --projects dict_seg --json` | `audit-round 3`/`baseline ed00f67`；`bad=0`、`warnings=[]` |
| 抽查 A-06 修改 | `git check-ignore -v .venv/x .idea/x .coverage htmlcov/x temp/x release/x x.pdf`；`git ls-files -ci --exclude-standard` | 7 条命中；已跟踪文件误忽略 0 |
| 复现证据有效性 | 上述命令可在本仓根/治理仓根独立运行；输出与 §2/§3 一致；证据时间 2026-12-14 | 通过 |
| 是否引入新问题 | `python3 ../yiAgent/scripts/audit_projects.py --root /Users/wainshine/newAI --projects dict_seg --no-write --skip-size --fail-on none`；`bash scripts/check.sh` | 问题 0 项（P0/P1/P2/P3=0）；104 passed（exit 0） |
| 自检 | `python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json --run-tests --history` @ HEAD `5c25646` | `result=PASS`；6 个 gate exit 0；`dirty=false`；`audit_evidence_dir` 无 evidence/ 目录 |
| 树状态 | `git status --porcelain`（回执提交后复核） | 交付时为空 |
| 回执交付 HEAD | 回执提交后 `git log -1 --format=%h -- audit/review-1214/AUDIT-RECEIPT.md` 应等于 `git rev-parse --short HEAD` | 交付时核验 |

- 复验人：审计会话/业主（独立 L2，待指派）｜复验日期：待定｜结论：待复验（自审：P0/P1=0，A-01~A-06 全部闭环）
- 签字：不需要人工 md 签字；本回执是整改方自证，不得替代 L2、不代表 L3 签收。
