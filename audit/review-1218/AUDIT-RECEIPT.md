# dict-seg 审计回执 — 2026-12-18

> 回执ID：`RCPT-DSEG-20261218-01`｜对应报告ID：`none`（业务仓自服务自审，无治理侧审计报告；自审不替代 L2）
> 审计轮次：`4`（review-1218，L1 自审/自修/自验）｜整改执行：lead（DSH 主会话；只读复核子智能体 `audit-readonly`，仅提供候选，结论由主会话在基线副本复现）｜回执提交：`2026-12-18`｜复验状态：待复验
> 整改基线：`audit-baseline: 57d681f`（review-1218 自审对象 commit）｜整改提交：`2eedb88`、`4b2cbc0`｜当前 HEAD：`4b2cbc0`（回执提交后的交付 HEAD 见 §6）
> 自检：`python3 ../yiAgent/scripts/project_selfcheck.py --project dict_seg --json --run-tests --history` → `result=PASS`（HEAD `4b2cbc0`、`dirty=false`；6 个 gate exit 0；2026-12-18 19:41）

审计范围与方法：本仓在 `registry/projects.yaml` 已登记（T2、`doc_profile: B-lite`，未标 `monitored: false`，默认监控），按 `project_selfcheck.py` 自检。按 yiAgent `docs/14-项目注册与接入.md` §14.3.1 自服务闭环执行：读本仓 `AGENTS.md`/`HANDOVER.md`/`CONTRACTS.md`/`README.md`/`CHANGELOG.md`、治理仓 `AGENTS.md`/`docs/QUICKSTART.md`/`docs/05-审计规范.md`/`docs/14-项目注册与接入.md` §14.3.1 及 `templates/AUDIT-RECEIPT.template.md`；跑 `project_selfcheck --run-tests --history`、`audit_projects --no-write`、`check_links`、`check_handover`、`check_drift`、`check_secrets --history`、`bash scripts/check.sh`，并做只读实测复现与修复后复跑。

基线（开工时）：本仓 `main` / `57d681f704040bb9f49bcd4ddc1df19a07b1e100`，`git status --short` 为空（**基线清单为空**）；治理仓 `/Users/wainshine/newAI/yiAgent` `main` / `db200e5a3f1a4b0c738a2a85bb9a83bc39889111`，`git status --short` 为空。治理仓全程只读，未改 registry/tier/监控，未 pull/push/改历史。覆盖维度：D1 文档/交接、D2 契约/验收、D3 代码质量（抽样）、D4 测试门禁、D5 产物可复现（无独立数据产物，临时目录只在 /tmp 或系统临时目录）、D6 契约、D7 凭据/隐私、D8 版本/变更、D9 资源与性能（抽样）、D10 可维护性/交接。D3/D9 为 T2 抽样维度；D5 仅核查测试临时产物、证据目录与工作区。只读复核子智能体在 `git archive 57d681f` 的 `/tmp` 副本上工作，未写项目/治理仓；其候选均由主会话逐项复现后定级、修复。

## 1. 整改总览

| 项 | 数量 | 说明 |
|---|---|---|
| 报告问题总数 | 14 | 本轮自审发现 A-01~A-14（无治理报告，ID 为本轮自审定义）；其中 A-06~A-14 来自只读复核并经主会话复现 |
| 已闭环 | 14 | A-01~A-14 均修复并留证据；12 个新增回归（104→116），GBK 既有回归补内容断言 |
| 部分完成 | 0 | — |
| 未整改 | 0 | — |
| 申请豁免 | 0 | — |

一句话结论：本轮新增 P1×4、P2×6、P3×4，全部闭环，最终 P0/P1=0；`bash scripts/check.sh` 116 passed（exit 0）、`project_selfcheck --run-tests --history` `result=PASS`；继承的 review-1213 A-09（历史 lightweight tag 待业主决策）保持未动、另列 §4，不计入本轮 14 项。

## 2. 问题闭环明细

> 本轮无治理报告，问题ID（A-01~A-14）为本轮自审定义；文件路径均相对本仓根，行号以交付 HEAD 为准。

| 问题ID | 等级 | 整改动作（改了什么） | 修改文件 | commit | 复现/验证命令 | 实际结果 | 自检结论 |
|---|---|---|---|---|---|---|---|
| A-01 | P1 | 目录输入收集后按 `realpath` 排除本次 `-o` 输出自身（分词/merge 两侧；分词只对目录输入），修复自定义输出重跑自吞翻倍 | `dict_seg/pipeline.py:492-499,725-733`; `tests/test_dict_seg.py:573-585,882-893`; `README.md:48`; `CONTRACTS.md:86,108` | `2eedb88` | `python3 -m pytest tests/test_dict_seg.py -q -k "custom_output_excluded_on_rerun or merge_rerun_excludes_custom_output"` | 2 passed；基线 merge 二跑 品牌10/颜色6、pipe 二跑 4/4；修复后 5/3、3/3 | 已闭环 |
| A-02 | P2 | `count_presegmented_text` / `_pos` 按 `splitlines()` 切行后复用行式 API，多行 text 不再把换行并入 token | `dict_seg/segment.py:83-84,100-101`; `tests/test_dict_seg.py:192-195,209-214` | `2eedb88` | `python3 -m pytest tests/test_dict_seg.py -q -k "multiline_text_splits_lines"` | 2 passed；改前 `{'品牌': 2, '颜色\n材质': 1}` → 改后 `{'品牌': 2, '颜色': 1, '材质': 1}` | 已闭环 |
| A-03 | P2 | `cut_and_count_text(_pos)` 加入包根导入与 `__all__`，README Python API 补示例 | `dict_seg/__init__.py:5,9-13`; `README.md:125-129,142-146`; `tests/test_dict_seg.py:217-222` | `2eedb88` | `python3 -m pytest tests/test_dict_seg.py -q -k "text_helpers_exported"`；`python3 -c "import dict_seg; print(dict_seg.__all__)"` | 1 passed；改前 `[]` → 改后 `['cut_and_count_text', 'cut_and_count_text_pos']` | 已闭环 |
| A-04 | P2 | 轮次元信息对齐 review-1218：HANDOVER `audit-round=4`/`audit-baseline=57d681f`/`writer/until=2026-12-19 06:00`；AGENTS 回执路径与 Git 规则、README audit 行/测试快照、CHANGELOG 新段、CONTRACTS v1.4 | `HANDOVER.md:4-8,18,29,41,56,81-89,105`; `AGENTS.md:3,20,26`; `README.md:108,184`; `CHANGELOG.md:5-20`; `CONTRACTS.md:3,107-108` | `2eedb88`（补充见 `4b2cbc0`） | `sed -n '7p' HANDOVER.md`；`python3 ../yiAgent/scripts/check_handover.py --root /Users/wainshine/newAI --projects dict_seg --json`；`python3 ../yiAgent/scripts/check_links.py --root .` | 改前 `audit-round:3`/`2026-12-15 06:00`；改后 `audit-round 4`/`57d681f`；`bad=0`、`warnings=[]`、0 断链（最终回执提交后复跑） | 已闭环 |
| A-05 | P3 | 最终 drain 超时异常路径补 `pbar.close()`，对齐 CONTRACTS §6「关闭进度条」 | `dict_seg/pipeline.py:637-645` | `2eedb88` | `sed -n '637,645p' dict_seg/pipeline.py`；`bash scripts/check.sh` | except 分支现有 `pbar.close()`；116 passed（exit 0） | 已闭环 |
| A-06 | P1 | UTF-8 64KiB 采样末尾截断多字节字符时改用 `codecs` 增量解码（`final=False`），不再误判 `cp037` 并输出空文件 | `dict_seg/pipeline.py:230-240`; `tests/test_dict_seg.py:321-326` | `4b2cbc0` | `python3 -m pytest tests/test_dict_seg.py -q -k "utf8_truncated_at_sample_boundary"`；端到端见 §3 | 1 passed；改前 `enc=cp037`、输出 0 字节；改后 `enc=utf-8`、输出 36 字节且含 4 个词 | 已闭环 |
| A-07 | P1 | merge 拼接前按块跟踪换行，上一文件未以 `\n` 结尾时补换行，避免与下一文件首行粘连丢记录（同批改为解码后写 UTF-8 的 `_concat_wordfreq_files`） | `dict_seg/pipeline.py:367-384,761`; `tests/test_dict_seg.py:833-845` | `4b2cbc0` | `python3 -m pytest tests/test_dict_seg.py -q -k "missing_trailing_newline"` | 1 passed；改前 `Unique words after merge: 0`、0 字节；改后 2 个词、`品牌\t5`/`颜色\t3` | 已闭环 |
| A-08 | P1 | 递归目录中 huge file 分片改用按输入序号的独立子目录（`split/0000` 等），不再因同名 basename 覆盖前文件 | `dict_seg/pipeline.py:525-533`; `tests/test_dict_seg.py:607-620` | `4b2cbc0` | `python3 -m pytest tests/test_dict_seg.py -q -k "huge_files_same_basename_isolated"` | 1 passed；改前 `乙 40`（甲丢失）；改后 `甲 20 | 乙 20` | 已闭环 |
| A-09 | P2 | merge 输入逐文件走 `_detect_file_encoding` 解码后写 UTF-8；GBK 词频文件不再靠 `replace` 碰运气，原词正确保留；既有 GBK 回归补内容断言 | `dict_seg/pipeline.py:367-384`; `tests/test_dict_seg.py:816-831` | `4b2cbc0` | `python3 -m pytest tests/test_dict_seg.py -q -k "gbk_file"` | 1 passed；改前 `Unique words after merge: 1`、`'һ�廯\t5\n'`；改后 3 个词、`'一体化\t5\n颜色\t3\n品牌\t2\n'` | 已闭环 |
| A-10 | P2 | 两处 sort 子进程 `TMPDIR` 指向本轮 `tmpdir`（受 `--temp-dir` 约束）；GNU sort 改按 `--version` 识别，Linux 的 GNU `sort` 也透传 `-S/--parallel` | `dict_seg/pipeline.py:28-39,137-152,663,694,763,794`; `tests/test_dict_seg.py:973-995`; `CONTRACTS.md:84` | `4b2cbc0` | `python3 -m pytest tests/test_dict_seg.py -q -k "final_sort_uses_tmp_dir"` | 1 passed；`captured["env"]["TMPDIR"] == str(tmp_path)`；改前 `_SORT_IS_GNU = _SORT_BIN == "gsort"` 且 sort env 无 TMPDIR | 已闭环 |
| A-11 | P2 | 仅目录输入时按 `wordfreq` 文件名排除；显式单文件不再被静默丢弃（README 口径对齐实现） | `dict_seg/pipeline.py:490-499`; `tests/test_dict_seg.py:594-605`; `README.md:48` | `4b2cbc0` | `python3 -m pytest tests/test_dict_seg.py -q -k "explicit_wordfreq_file_is_processed"` | 1 passed；改前 `Found 0 text file(s)`/0 字节；改后 `Found 1`、输出品牌/颜色/材质 | 已闭环 |
| A-12 | P3 | merge 改为 `_collect_files(input_path, extensions=None)` 收集全部文件后按文件名过滤，`.tsv` 等非白名单扩展名不再被忽略（与 README/函数文档一致） | `dict_seg/pipeline.py:192-203,725`; `tests/test_dict_seg.py:847-856`; `README.md:48`; `CONTRACTS.md:11` | `4b2cbc0` | `python3 -m pytest tests/test_dict_seg.py -q -k "accepts_non_whitelisted_extension"` | 1 passed；改前 .tsv 输入 `No wordfreq files found.`；改后输出 `品牌\t5\n` | 已闭环 |
| A-13 | P3 | Click `IntRange`：`--mem`/`--workers`/`--worker-timeout` ≥1，`--min-freq` ≥0（两个命令同改），越界为参数错误 exit 2 | `dict_seg/__main__.py:13,16,19,35,84,87,90`; `tests/test_dict_seg.py:1134-1139` | `4b2cbc0` | `python3 -m pytest tests/test_dict_seg.py -q -k "rejects_nonpositive_workers"` | 1 passed；改前 `--workers 0` → exit 1 / `ValueError: Number of processes must be at least 1`；改后 exit 2 / `Error: Invalid value for '--workers' / '-w': 0 is not in the range x>=1.` | 已闭环 |
| A-14 | P3 | CONTRACTS §6 进度流口径改为 tqdm 分段进度写 stderr、汇总/告警写 stdout（代码保持 tqdm 默认 stderr） | `CONTRACTS.md:76` | `4b2cbc0` | `grep -n "tqdm 分段进度" CONTRACTS.md`；`python3 -c "import tqdm; t=tqdm.tqdm(total=1, desc='probe'); t.update(1); t.close()"` 重定向 stdout/stderr | 契约命中；`stdout_probe_count=0 stderr_probe_count=1` | 已闭环 |

## 3. 逐条证据

### 基线（57d681f）与修复前门禁

```text
命令（本仓根；设置 GOV_PATH 后）：
export GOV_PATH=/Users/wainshine/newAI/yiAgent
python3 "$GOV_PATH/scripts/project_selfcheck.py" --project dict_seg --repo "$PWD" --json
输出：exit=0；result=PASS；head=57d681f；dirty=false；6 gates exit 0
      audit_projects: issues=0 P0=0 P1=0 P2=0
      audit_evidence_dir: 无 evidence/ 目录
      check_handover: ✅ dict_seg；check_drift: ✅ 未发现文档漂移
      check_secrets: 0 项风险；check_test_gate: 未执行（--run 可验证）

命令：python3 "$GOV_PATH/scripts/project_selfcheck.py" --project dict_seg --repo "$PWD" --json --run-tests --history
输出：exit=0；result=PASS；104 passed, 1 warning in 32.95s

命令：bash scripts/check.sh
输出：exit=0；104 passed, 1 warning in 32.54s

命令：python3 "$GOV_PATH/scripts/check_links.py" --root .
输出：扫描 8 个 Markdown 文件，检查 44 条相对链接/锚点；✅ 未发现断链；exit=0
命令：python3 "$GOV_PATH/scripts/check_handover.py" --root /Users/wainshine/newAI --projects dict_seg --json
输出：bad=0，errors=[]，warnings=[]；exit=0
命令：python3 "$GOV_PATH/scripts/check_drift.py" --root /Users/wainshine/newAI --projects dict_seg
输出：漂移 0 项；exit=0
命令：python3 "$GOV_PATH/scripts/check_secrets.py" --path . --fail-on high --quiet --history
输出：check_secrets: 0 项风险；exit=0
命令：python3 -c "import dict_seg; print(dict_seg.__version__)"；python3 -m dict_seg --version
输出：1.4.1；dict-seg, version 1.4.1
时间：2026-12-18 19:27-19:30
```

### A-01（目录输入自定义 `-o` 重跑自吞，词频翻倍）

- **原问题与证据**（基线 `57d681f`，在 `/tmp` 副本用同一探针）：`run_pipeline` 收集输入时对目录只排除了文件名含 `wordfreq` 的输出，没有排除本次 `-o` 的显式输出；`merge_wordfreq_files` 同样只排除了 `merged*`。于是第二次运行把上次输出当输入，频次翻倍。

```text
命令（/tmp/review-1218/base 为 git archive 57d681f 的只读副本）：
PYTHONPATH=/tmp/review-1218/base python3 /tmp/review-1218/probe_both.py
输出（基线）：
after_1st: 品牌	5 | 颜色	3 |
after_2nd: 品牌	10 | 颜色	6 |
pipe_1st: 大学	3 | 北京	3 |
pipe_2nd: 大学	4 | 北京	4 |
时间：2026-12-18 19:36
```

- **整改后证据**：

```text
命令（本仓根）：
python3 /tmp/review-1218/probe_both.py
输出（修复后）：
after_1st: 品牌	5 | 颜色	3 |
after_2nd: 品牌	5 | 颜色	3 |
pipe_1st: 大学	3 | 北京	3 |
pipe_2nd: 大学	3 | 北京	3 |
时间：2026-12-18 19:36
```

- **回归测试**：新增 `test_custom_output_excluded_on_rerun`、`test_merge_rerun_excludes_custom_output`（`tests/test_dict_seg.py:573-585,882-893`）。`python3 -m pytest tests/test_dict_seg.py -q -k "custom_output_excluded_on_rerun or merge_rerun_excludes_custom_output"` → `2 passed`。
- **关联变更**：`CONTRACTS.md` §7 幂等性、§9 v1.4；`README.md:48` 去掉「重跑目录前请自行移出」手工要求；`CHANGELOG.md` review-1218 段（A-01）。

### A-02（预分词 text API 多行不按行切分）

- **原问题与证据**（基线 `57d681f`）：`count_presegmented_text` 与 `count_presegmented_text_pos` 只按 `\t` 切分，换行留在 token 里。

```text
命令：python3 -c "from dict_seg.segment import count_presegmented_text as c; print(dict(c('品牌\t颜色\n材质\t品牌')))"
输出（基线）：{'品牌': 2, '颜色\n材质': 1}
时间：2026-12-18 19:36
```

- **整改后证据**：

```text
命令（本仓根）：python3 -c "from dict_seg.segment import count_presegmented_text as c; print(dict(c('品牌\t颜色\n材质\t品牌')))"
输出：{'品牌': 2, '颜色': 1, '材质': 1}
时间：2026-12-18 19:37
```

- **回归测试**：新增 `test_multiline_text_splits_lines`（行式与 POS 两个类各 1 个，`tests/test_dict_seg.py:192-195,209-214`）；`-k "multiline_text_splits_lines"` → `2 passed`。
- **关联变更**：`CHANGELOG.md` review-1218 段（A-02）；`dict_seg/segment.py:83-84,100-101`。

### A-03（text API 包根导出不一致）

- **原问题与证据**（基线 `57d681f`）：`__init__.py` 只导入 `cut_and_count`/`cut_and_count_pos`，没有导入 `cut_and_count_text`/`cut_and_count_text_pos`，但 CHANGELOG v1.4.1 把它们称为「公开 API」。

```text
命令：python3 -c "import dict_seg; print([n for n in ('cut_and_count_text','cut_and_count_text_pos') if hasattr(dict_seg,n)])"
输出（基线）：[]
时间：2026-12-18 19:36
```

- **整改后证据**：

```text
命令（本仓根）：python3 -c "import dict_seg; print([n for n in ('cut_and_count_text','cut_and_count_text_pos') if hasattr(dict_seg,n)])"
输出：['cut_and_count_text', 'cut_and_count_text_pos']
时间：2026-12-18 19:37
```

- **回归测试**：新增 `test_text_helpers_exported`（`tests/test_dict_seg.py:217-222`）；`-k "text_helpers_exported"` → `1 passed`。
- **关联变更**：`dict_seg/__init__.py:5,9-13`；`README.md` Python API 导入与示例；`CHANGELOG.md` review-1218 段（A-03）。

### A-04（轮次文档滞后）

- **原问题与证据**（基线 `57d681f`）：`HANDOVER.md` 仍为 `audit-round: 3`、`audit-baseline: ed00f67`、`writer/until: 2026-12-15 06:00`；`AGENTS.md:26` 仍指 review-1214 回执；`README.md:108` audit 行未列 review-1218；`CHANGELOG.md` 无本轮段。违反治理 `docs/14` §14.3.1 第 6 条「每轮项目须把当前轮次写进本仓 … HANDOVER（日期/轮次/基线/待办/下一步）、AGENTS、README 测试/门禁声明」。

```text
命令：grep -nE "audit-round|writer/until" HANDOVER.md
输出（基线）：6:> writer/until：`lead（DSH）` / `2026-12-15 06:00`...
              7:> audit-round：`3`｜audit-baseline：`ed00f67`...
命令：grep -n "review-1218" README.md AGENTS.md CHANGELOG.md
输出（基线）：（无命中）
时间：2026-12-18 19:28
```

- **整改后证据**：

```text
命令：sed -n '4,8p' HANDOVER.md
输出：> 更新：`2026-12-18 19:40` ... review-1218 ...
      > writer/until：`lead（DSH）` / `2026-12-19 06:00` ...
      > audit-round：`4`｜audit-baseline：`57d681f`...
命令：grep -n "review-1218" README.md AGENTS.md CHANGELOG.md
输出：README.md:108、AGENTS.md:20,26、CHANGELOG.md:5-20 等命中
时间：2026-12-18 19:41
```

- **回归/验证**：`check_handover.py --root /Users/wainshine/newAI --projects dict_seg --json` → `bad=0`、`errors=[]`、`warnings=[]`（最终回执提交后复跑）；`check_links.py --root .` → 0 断链；`check_drift` → 0 项；`project_selfcheck` → PASS。补充：自检时曾报 HANDOVER 1 处 `<idx>` 模板占位符与 1 处 DFT-11 路径缺口，已在本轮提交前改为 `split/0000` 文字并补 `CONTRACTS.md:76`，复跑 warnings=[]。
- **关联变更**：`CONTRACTS.md:3,107-108`（v1.4）、`README.md`、`AGENTS.md`、`CHANGELOG.md`、`HANDOVER.md`。

### A-05（最终 drain 超时未关闭进度条）

- **原问题与证据**（基线 `57d681f`）：`run_pipeline` 的最终 drain 循环 `except Exception: pool.terminate(); raise` 未调用 `pbar.close()`；CONTRACTS §6 的 worker 超时行承诺「关闭进度条、终止 pool、抛异常」。
- **整改后证据**：

```text
命令：sed -n '637,645p' dict_seg/pipeline.py
输出：
                for fut, n in zip(futures, chunks_per_task):
                    try:
                        fut.get(timeout=worker_timeout)
                    except Exception:
                        pbar.close()
                        pool.terminate()
                        raise
                    pbar.update(n)
                pbar.close()
```

- **回归/验证**：无单独回归；`bash scripts/check.sh` → 116 passed（exit 0）；改动仅在异常清理路径，正常路径 `pbar.close()` 仍在循环后。
- **关联变更**：`CHANGELOG.md` review-1218 段（A-05）。

### A-06（UTF-8 64KiB 采样边界截断被误判 cp037，输出空文件）

- **原问题与证据**（基线 `57d681f`）：`_detect_file_encoding` 对 64KiB 采样做严格 `decode("utf-8")`；采样末尾刚好截断一个多字节字符时解码失败，ASCII 占优内容 `cjk_ratio≈0` 走不到 UTF-8 容错分支，最终被 charset_normalizer 判为 `cp037`。输入为合法 UTF-8（`b"A"*65535 + "文\n" + "品牌颜色材质\n"*20`）。

```text
命令（cwd=/tmp/review-1218/base，基线副本）：
python3 -c "from dict_seg.pipeline import _detect_file_encoding as d; print('enc=', d('/tmp/review-1218/verify/utf8_boundary/corpus.txt'))"
输出：enc= cp037
python3 -m dict_seg /tmp/review-1218/verify/utf8_boundary/corpus.txt -o .../out.txt --min-freq 1 -w 1 --force
输出：Found 1 text file(s) (0.0 GB) / Unique words after merge: 0 / Done...
      out_bytes=0
时间：2026-12-18 19:39
```

- **整改后证据**：

```text
命令（本仓根）：
python3 -c "from dict_seg.pipeline import _detect_file_encoding as d; print('enc=', d('/tmp/review-1218/verify/utf8_boundary/corpus.txt'))"
输出：enc= utf-8
python3 -m dict_seg .../corpus.txt -o .../out_after.txt --min-freq 1 -w 1 --force
输出：Found 1 text file(s) (0.0 GB) / Unique words after merge: 4 / Done...
      out_bytes=36；前几行为 颜色\t20 / 材质\t20 / 品牌\t20
时间：2026-12-18 19:40
```

- **回归测试**：新增 `test_utf8_truncated_at_sample_boundary`（`tests/test_dict_seg.py:321-326`）；`-k "utf8_truncated_at_sample_boundary"` → `1 passed`；既有 `test_utf8_with_single_bad_byte`、`test_gbk_fallback`、`test_big5_fallback` 仍通过。
- **关联变更**：`dict_seg/pipeline.py:230-240`；`CONTRACTS.md:13`；`CHANGELOG.md` review-1218 段（A-06）。

### A-07（merge 输入无尾换行导致文件粘连丢记录）

- **原问题与证据**（基线 `57d681f`）：`merge_wordfreq_files` 直接用 `shutil.copyfileobj` 拼接字节；`a_wordfreq.txt = "品牌\t5"`（无尾换行）与 `b_wordfreq.txt = "颜色\t3\n"` 拼成 `品牌\t5颜色\t3\n`，两条合法记录被当成非整数频次丢弃。

```text
命令（cwd=/tmp/review-1218/base，基线副本）：
python3 -c "from dict_seg.pipeline import merge_wordfreq_files as m; print(m('/tmp/review-1218/verify/newline/freqs', output_path='.../out.txt', min_freq=1, force=True))"
输出：Found 2 wordfreq file(s) (0.00 GB) / Unique words after merge: 0 / Done...
      out_bytes=0
时间：2026-12-18 19:39
```

- **整改后证据**：

```text
命令（本仓根）：
python3 -c "from dict_seg.pipeline import merge_wordfreq_files as m; print(m('/tmp/review-1218/verify/newline/freqs', output_path='.../out_after.txt', min_freq=1, force=True))"
输出：Unique words after merge: 2
      out 文件内容：品牌\t5 / 颜色\t3
时间：2026-12-18 19:40
```

- **回归测试**：新增 `test_merge_adds_missing_trailing_newline`（`tests/test_dict_seg.py:833-845`）；`-k "missing_trailing_newline"` → `1 passed`。
- **关联变更**：新增 `_concat_wordfreq_files`（`dict_seg/pipeline.py:367-384`），merge 拼接改用它（`pipeline.py:761`）；`CHANGELOG.md`（A-07）。

### A-08（递归目录同名 huge 文件分片互相覆盖）

- **原问题与证据**（基线 `57d681f`）：`_split_file_to_dir` 用 `basename` 生成 `part_p0001.txt`，而 `run_pipeline` 对所有 huge file 共用一个 `split/`，递归目录中 `a/part.txt` 与 `b/part.txt` 的分片路径完全相同、后写覆盖前写。探针在 `/tmp` 副本中把 `_is_single_line_file` 打桩为 True 以进入 huge 分支（文件内容 `甲 甲\n`×10、`乙 乙\n`×10）：

```text
命令：PYTHONPATH=/tmp/review-1218/base python3 /tmp/review-1218/verify_collision.py
输出（基线）：collision_result: 乙	40 |
时间：2026-12-18 19:39
```

- **整改后证据**：

```text
命令（本仓根）：python3 /tmp/review-1218/verify_collision.py
输出：collision_result: 甲	20 | 乙	20 |
时间：2026-12-18 19:40
```

- **回归测试**：新增 `test_huge_files_same_basename_isolated`（`tests/test_dict_seg.py:607-620`）；`-k "huge_files_same_basename_isolated"` → `1 passed`（用 monkeypatch 强制走拆分分支；产出 `{"甲":20,"乙":20}`）。
- **关联变更**：`dict_seg/pipeline.py:525-533`；`HANDOVER.md` #14；`CHANGELOG.md`（A-08）。

### A-09（GBK merge 输入乱码/丢词）

- **原问题与证据**（基线 `57d681f`）：`merge_wordfreq_files` 以 `utf-8, errors="replace"` 读入，GBK 字节产生的 `U+FFFD` 乱码词可能含 CJK 而通过 `_has_chinese`；既有测试只验证「不崩溃、文件存在」。
  - 输入 `a_wordfreq.txt` 以 GBK 写 `一体化\t5\n颜色\t3\n品牌\t2\n`。

```text
命令（cwd=/tmp/review-1218/base，基线副本）：
python3 -c "from dict_seg.pipeline import merge_wordfreq_files as m; m('/tmp/review-1218/verify/gbk/freqs', output_path='.../out.txt', min_freq=1, force=True)"
输出：Unique words after merge: 1
python3 -c "print(repr(open('/tmp/review-1218/verify/gbk/out.txt', encoding='utf-8').read()))"
输出（基线）：'һ�廯\t5\n'
时间：2026-12-18 19:39
```

- **整改后证据**：

```text
命令（本仓根）：
python3 -c "from dict_seg.pipeline import merge_wordfreq_files as m; m('/tmp/review-1218/verify/gbk/freqs', output_path='.../out_after.txt', min_freq=1, force=True)"
输出：Unique words after merge: 3
python3 -c "print(repr(open('/tmp/review-1218/verify/gbk/out_after.txt', encoding='utf-8').read()))"
输出：'一体化\t5\n颜色\t3\n品牌\t2\n'
时间：2026-12-18 19:40
```

- **回归测试**：强化 `test_merge_gbk_file_no_crash`（`tests/test_dict_seg.py:816-831`），增加 `rows == {"品牌": "5", "颜色": "3"}` 断言；`-k "gbk_file"` → `1 passed`。
- **关联变更**：`_concat_wordfreq_files` 调用 `_detect_file_encoding` 并统一写 UTF-8（`dict_seg/pipeline.py:367-384`）；`CONTRACTS.md:13`；`CHANGELOG.md`（A-09）。

### A-10（sort 不受 `--temp-dir` 约束；Linux GNU sort 未识别）

- **原问题与证据**（基线 `57d681f`）：代码检查（`git show 57d681f:dict_seg/pipeline.py | grep -n`）显示 `_SORT_IS_GNU = _SORT_BIN == "gsort"`，只有可执行文件名 `gsort` 才加 `-S/--parallel`；Linux 默认 GNU `sort` 名为 `sort`，`--mem/--workers` 被静默忽略。两处 sort 的 env 只有 `LC_ALL=C`，未把 `TMPDIR` 指向本轮 `temp_dir`（`--temp-dir` 只作用于自建临时目录）。只读复核另用替换 `sort` 的探针确认 `TMPDIR` 未被覆盖、Linux 命名场景无 `-S/--parallel`。

```text
命令：git show 57d681f:dict_seg/pipeline.py | grep -n "_SORT_IS_GNU = \|sort_env = {"
输出（基线）：25:_SORT_IS_GNU = _SORT_BIN == "gsort"
              615:        sort_env = {**os.environ, "LC_ALL": "C"}
              716:        sort_env = {**os.environ, "LC_ALL": "C"}
时间：2026-12-18 19:41
```

- **整改后证据**：

```text
命令：grep -n "_is_gnu_sort\|TMPDIR" dict_seg/pipeline.py | head -15
输出：
28:def _is_gnu_sort(binary: str) -> bool:
39:_SORT_IS_GNU = _is_gnu_sort(_SORT_BIN)
144:        sort_env["TMPDIR"] = tmp_dir
663:        sort_env = {**os.environ, "LC_ALL": "C", "TMPDIR": tmpdir}
763:        sort_env = {**os.environ, "LC_ALL": "C", "TMPDIR": tmpdir}
时间：2026-12-18 19:41
```

- **回归测试**：新增 `test_final_sort_uses_tmp_dir`（`tests/test_dict_seg.py:973-995`）验证 `_sort_by_freq_final(..., tmp_dir=...)` 把 `TMPDIR` 传给 sort；`-k "final_sort_uses_tmp_dir"` → `1 passed`。既有 `test_gnu_sort`/`test_bsd_sort` 仍通过。
- **关联变更**：`dict_seg/pipeline.py:28-39,137-152,663,694,763,794`；`CONTRACTS.md:84`；`CHANGELOG.md`（A-10）。
- **说明**：`_is_gnu_sort` 用 `subprocess.run([binary, "--version"], timeout=5)` 并检查输出含 `GNU`；BSD sort 不支持 `-S/--parallel` 时仍按原设计忽略内存预算（CONTRACTS §7 已注明）。TMPDIR 已由环境传入两处 sort。

### A-11（显式单文件输入文件名含 `wordfreq` 被静默排除）

- **原问题与证据**（基线 `57d681f`）：`run_pipeline` 对 `_collect_files` 的结果无条件做 `"wordfreq" not in basename` 过滤；显式传入 `wordfreq_corpus.txt` 得到 `Found 0 text file(s)` 与 0 字节输出，exit 0。README 原文写的是「文件夹分词时」排除。

```text
命令（cwd=/tmp/review-1218/base，基线副本）：
python3 -m dict_seg /tmp/review-1218/verify/explicit/wordfreq_corpus.txt -o .../out.txt --pre-seg --min-freq 1 --force -w 1
输出：Found 0 text file(s) (0.0 GB) / No content to process. / out_bytes=0
时间：2026-12-18 19:39
```

- **整改后证据**：

```text
命令（本仓根）：
python3 -m dict_seg /tmp/review-1218/verify/explicit/wordfreq_corpus.txt -o .../out_after.txt --pre-seg --min-freq 1 --force -w 1
输出：Found 1 text file(s) (0.0 GB) / Done: .../out_after.txt
      文件内容：品牌	2 / 颜色	1 / 材质	1
时间：2026-12-18 19:40
```

- **回归测试**：新增 `test_explicit_wordfreq_file_is_processed`（`tests/test_dict_seg.py:594-605`）；`-k "explicit_wordfreq_file_is_processed"` → `1 passed`。
- **关联变更**：`dict_seg/pipeline.py:490-499`；`README.md:48` 补「显式单文件输入不做此排除」；`HANDOVER.md` #3、#17；`CHANGELOG.md`（A-11）。

### A-12（merge 实际受扩展名白名单限制）

- **原问题与证据**（基线 `57d681f`）：`merge_wordfreq_files` 调用 `_collect_files(input_path)`，目录模式只收 `TEXT_EXTENSIONS`，因此 `a_wordfreq.tsv` 不会被收集，返回 `No wordfreq files found.`；README 与函数 docstring 只声明按文件名收集，未声明扩展名限制。

```text
命令（cwd=/tmp/review-1218/base，基线副本；目录只有 a_wordfreq.tsv）：
python3 -c "from dict_seg.pipeline import merge_wordfreq_files as m; print(repr(m('/tmp/review-1218/verify/ext/freqs', output_path='/tmp/review-1218/verify/ext/base_out3.tsv', min_freq=1, force=True)))"
输出：No wordfreq files found. / '/tmp/review-1218/verify/ext/base_out3.tsv'（该路径未创建）
时间：2026-12-18 19:42
```

- **整改后证据**：

```text
命令（本仓根）：
python3 -c "from dict_seg.pipeline import merge_wordfreq_files as m; print(m('/tmp/review-1218/verify/ext/freqs', min_freq=1, force=True))"
输出：/tmp/review-1218/verify/ext/freqs/merged_20261218_wordfreq.txt（成功生成）
时间：2026-12-18 19:40
```

- **回归测试**：新增 `test_merge_accepts_non_whitelisted_extension`（`tests/test_dict_seg.py:847-856`），断言 `.tsv` 输出 `品牌\t5\n`；`-k "accepts_non_whitelisted_extension"` → `1 passed`。
- **关联变更**：`_collect_files` 增加可选 `extensions` 参数（默认 `TEXT_EXTENSIONS`，`dict_seg/pipeline.py:192-203`），merge 传 `extensions=None`（`pipeline.py:725`）；`CONTRACTS.md:11`；`README.md:48`；`CHANGELOG.md`（A-12）。

### A-13（非正 CLI 数值返回运行期 exit 1）

- **原问题与证据**（基线 `57d681f`）：`--workers 0` 未被 click 校验，进入 `Pool(processes=0)` 抛 `ValueError: Number of processes must be at least 1`，exit 1；CONTRACTS §6 约定参数错误 exit 2。

```text
命令（cwd=/tmp/review-1218/base，基线副本）：
python3 -m dict_seg /tmp/review-1218/verify/cli/corpus.txt -o /tmp/.../x_base.txt --pre-seg --min-freq 1 --force -w 0
输出：exit=1；末行 ValueError: Number of processes must be at least 1
时间：2026-12-18 19:42
```

- **整改后证据**：

```text
命令（本仓根）：
python3 -m dict_seg /tmp/review-1218/verify/cli/corpus.txt -o /tmp/.../x.txt --pre-seg --min-freq 1 --force -w 0
输出：exit=2；Error: Invalid value for '--workers' / '-w': 0 is not in the range x>=1.
时间：2026-12-18 19:42
```

- **回归测试**：新增 `test_cli_rejects_nonpositive_workers`（`tests/test_dict_seg.py:1134-1139`）；`-k "rejects_nonpositive_workers"` → `1 passed`。两命令的 `--mem`/`--workers`/`--min-freq` 与主命令 `--worker-timeout` 已使用 `click.IntRange`（`dict_seg/__main__.py:13,16,19,35,84,87,90`）。
- **关联变更**：`dict_seg/__main__.py`；`CONTRACTS.md:76`「参数错误（click，含越界数值）」；`CHANGELOG.md`（A-13）。

### A-14（进度流与契约口径不一致）

- **原问题与证据**（基线 `57d681f`）：`CONTRACTS.md:76` 写「进度/告警写 stdout」，但 `tqdm.tqdm(...)` 未指定 `file`，默认写 stderr；`README`/CLI 行为与契约不一致，属文档漂移，修复方式为对齐契约文字（不改代码行为，避免破坏已有 CLI 输出）。

```text
命令：python3 -c "import tqdm; t=tqdm.tqdm(total=1, desc='probe'); t.update(1); t.close()" > out 2> err
输出（基线行为）：stdout_probe_count=0 stderr_probe_count=1
时间：2026-12-18 19:42
```

- **整改后证据**：

```text
命令：grep -n "tqdm 分段进度" CONTRACTS.md
输出：76:退出码约定：0 成功；2 参数错误（click，含越界数值）；1 运行期未捕获异常。汇总/告警写 stdout（`WARNING:` 前缀），tqdm 分段进度写 stderr，异常 traceback 写 stderr。
时间：2026-12-18 19:41
```

- **回归/验证**：纯文档修订，无代码回归；`bash scripts/check.sh` → 116 passed（exit 0）；`check_drift` 0；`check_links` 0 断链。
- **关联变更**：`CONTRACTS.md:76`；`CHANGELOG.md`（A-14）；`HANDOVER.md` #20。

## 4. 未闭环与豁免

| 问题ID | 状态 | 卡点 | 计划完成 | 申请豁免？ |
|---|---|---|---|---|
| —（本轮 A-01~A-14） | 已全部闭环 | 无需新开未闭环项；待 L2 复验 | — | — |
| 继承：review-1213 A-09（P2，不计入本轮 14 项） | 未整改（待业主） | 历史 release tag `v1.0.0/v1.2.0/v1.3.0/v1.4.0/v1.4.1` 为 lightweight；本地与 `origin` 一致；改 tag 类型属 GIT-06 需业主书面授权 | 业主书面决策后（推荐保留历史不改写） | 否（未申请豁免；本轮未移动/删除/重建任何 tag） |

> 本轮无 P0/P1；无新申请豁免。历史 review-1213 A-09 仍待业主书面决策，本轮未动 tag，不重复计为本轮新增。

## 5. 残留风险与说明

- **未提交改动**：无。本轮整改提交 `2eedb88`（A-01~A-05）、`4b2cbc0`（A-06~A-14）；回执与收口改动随回执提交落盘；交付时 `git status --short` 为空（见 §6，回执提交后复核）。
- **基线工作区**：开工时 `git status --short` 为空，故本轮无基线残留；所有未提交改动均来自本轮并已按文件 `git add`（未用 `git add -A`，未提交 `.DS_Store`/缓存/临时文件）。
- **环境差异**：验证环境 macOS、Python 3.14、pytest 9.x；`run_pipeline` 走 `spawn`，jieba 触发 `pkg_resources` deprecation warning（非失败）。测试耗时约 35-53s（<60s 冒烟）；无网络/外部服务依赖。
- **直接执行说明**：按提示词字面在 bash 中执行 `GOV_PATH=/Users/wainshine/newAI/yiAgent python3 "$GOV_PATH/scripts/project_selfcheck.py" ...` 时，`$GOV_PATH` 在临时赋值生效前被展开，会报 `can't open file '/scripts/project_selfcheck.py'`（exit 2）；随后用 `export GOV_PATH=/Users/wainshine/newAI/yiAgent` 后同一脚本正常运行（exit 0）。属 shell 变量展开方式，不是本仓或治理仓缺陷；本回执所有自检命令均在导出 `GOV_PATH` 后执行。
- **凭据/隐私/历史**：`check_secrets.py --path . --fail-on high --quiet --history` → 0 项风险；未新增真实个人隐私/凭据/数据；未使用 `--exclude`。本轮未 `pull/push/reset/checkout/tag`/改历史。
- **证据形态（D-031）**：证据全部内嵌本回执 §3，未新建 `audit/rNN/evidence/` 逐项小文件；`project_selfcheck` 的 `audit_evidence_dir` gate → 「无 evidence/ 目录」。
- **自审边界/只读复核**：本回执为整改方自证（同一主会话自审/自修/自验），不替代 L2；另启用只读子智能体 `audit-readonly` 在 `/tmp` 的 `git archive 57d681f` 副本上做对抗性复核，其发现 A-06~A-14 均经主会话独立复现、定级、修复；子智能体未写项目/治理仓，治理仓全程只读。
- **继承未闭环/范围外**：review-1213 A-09 历史 lightweight tag 待业主决策（本轮未动）。registry 的 `health`/`last_commit` 为治理侧快照（当前仍为 `warn`/`2026-12-13`），本轮治理仓只读、未改；不属本仓可改文件。D2 无独立 REQ 清单（B-lite），以 CONTRACTS 不变量与既有验收项抽样覆盖。
- **未穷举项（P3 级残余，不新增本轮问题号）**：极端编码混排、超长行跨分片边界的词切分精度、BSD sort 不支持 `-S` 时的内存预算（已写入 CONTRACTS §7 平台约束）等仍属已知限制；未在本轮扩大样本。保留在 `HANDOVER.md` §2/§3.2 供后续轮次跟踪。

## 6. 验收记录

| 复验项 | 做法 | 结果 |
|---|---|---|
| 修复前基线自检 | `project_selfcheck --project dict_seg --repo "$PWD" --json` @ `57d681f` | `result=PASS`；6 gates exit 0；`dirty=false` |
| 修复前项目门禁 | `bash scripts/check.sh` @ `57d681f` | 104 passed，1 warning，exit 0（32.54s） |
| 抽查 A-01 | `python3 -m pytest tests/test_dict_seg.py -q -k "custom_output_excluded_on_rerun or merge_rerun_excludes_custom_output"`；`/tmp` 探针 | 2 passed；修复前 5→10、3→4，修复后 5/3、3/3 |
| 抽查 A-02 | `python3 -m pytest tests/test_dict_seg.py -q -k "multiline_text_splits_lines"` | 2 passed；输出 `{'品牌': 2, '颜色': 1, '材质': 1}` |
| 抽查 A-03 | `python3 -m pytest tests/test_dict_seg.py -q -k "text_helpers_exported"` | 1 passed；`__all__` 含两个 text 名称 |
| 抽查 A-04 | `check_handover --json`；`check_links`；`sed -n '4,8p' HANDOVER.md` | `bad=0`、warnings=[]；0 断链；audit-round 4 / baseline 57d681f |
| 抽查 A-05 | `sed -n '637,645p' dict_seg/pipeline.py` | 异常分支有 `pbar.close()` |
| 抽查 A-06 | `python3 -m pytest tests/test_dict_seg.py -q -k "utf8_truncated_at_sample_boundary"`；端到端探针 | 1 passed；`enc=cp037` → `utf-8`；0 字节 → 36 字节、4 词 |
| 抽查 A-07 | `python3 -m pytest tests/test_dict_seg.py -q -k "missing_trailing_newline"`；merge 探针 | 1 passed；`Unique words 0` → 2，`out_bytes=0` → 有内容 |
| 抽查 A-08 | `python3 -m pytest tests/test_dict_seg.py -q -k "huge_files_same_basename_isolated"`；collision 探针 | 1 passed；`乙 40` → `甲 20 / 乙 20` |
| 抽查 A-09 | `python3 -m pytest tests/test_dict_seg.py -q -k "gbk_file"`；GBK merge 探针 | 1 passed；`'һ�廯\t5\n'` → `'一体化\t5\n颜色\t3\n品牌\t2\n'` |
| 抽查 A-10 | `python3 -m pytest tests/test_dict_seg.py -q -k "final_sort_uses_tmp_dir"` | 1 passed；`env["TMPDIR"]` 等于传入临时目录 |
| 抽查 A-11 | `python3 -m pytest tests/test_dict_seg.py -q -k "explicit_wordfreq_file_is_processed"` | 1 passed；`Found 0` → `Found 1`、输出 3 词 |
| 抽查 A-12 | `python3 -m pytest tests/test_dict_seg.py -q -k "accepts_non_whitelisted_extension"` | 1 passed；`.tsv` 输出 `品牌\t5\n` |
| 抽查 A-13 | `python3 -m pytest tests/test_dict_seg.py -q -k "rejects_nonpositive_workers"`；直接 CLI | 1 passed；exit 1/ValueError → exit 2/Click 错误 |
| 抽查 A-14 | `grep -n "tqdm 分段进度" CONTRACTS.md`；tqdm 重定向探针 | 契约命中；stdout 0 / stderr 1 |
| 修复后项目门禁 | `bash scripts/check.sh` @ `4b2cbc0` | 116 passed，1 warning，exit 0（40.05s） |
| 修复后自检 | `project_selfcheck --project dict_seg --repo "$PWD" --json --run-tests --history` @ `4b2cbc0`（回执提交前） | `result=PASS`；6 gates exit 0；`dirty=false`；116 passed |
| 新增回归合计 | `python3 -m pytest tests/test_dict_seg.py -q -k "..."` | 首轮 5 passed + 补修 8 passed（含 1 个既有 GBK 回归加强） |
| 是否引入新问题 | `audit_projects.py --projects dict_seg --no-write --skip-size --fail-on none`；`check_links`；`check_drift`；`check_secrets --history` | 问题 0 项（P0/P1/P2/P3=0）；0 断链；漂移 0；0 风险 |
| 树状态 | `git status --short`（回执提交后复核） | 交付时为空（基线清单为空） |
| 回执交付 HEAD | 回执提交后 `git log -1 --format=%h -- audit/review-1218/AUDIT-RECEIPT.md` 应等于 `git rev-parse --short HEAD` | 交付时核验 |

- 复验人：审计会话/业主（独立 L2，待指派）｜复验日期：待定｜结论：待复验（自审：P0/P1=0，A-01~A-14 全部闭环）
- 签字：不需要人工 md 签字；本回执是整改方自证，不得替代 L2、不代表 L3 签收。
