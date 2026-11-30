# dict_seg 审计回执 — 2026-12-01

> 回执ID：`RCPT-DSEG-20261201-01`｜对应报告：`../yiAgent/reports/w1-dispatch/dict_seg.md`（W1 派发单，源 `audit-20261130.json`）
> 审计轮次：`1`｜整改执行：编码会话（lead/DSH，2026-12-01）｜回执提交：`2026-12-01`｜复验状态：待复验
> 整改基线：`d0c978b6eabbcd7172c367057d143bbdc0c9a22c`（开工 `git rev-parse HEAD`，记录于 `/tmp/dict_seg-baseline.txt`）
> 交付 HEAD：`git log -1 --format=%H -- audit/r01/AUDIT-RECEIPT.md` 的输出（本回执提交）；交付时已核验它等于 `git rev-parse HEAD`
> 说明：本仓为 T2/B-lite（13 tracked 文件），按派发单只做文档/门禁整改，未改业务代码、未动数据。

## 1. 整改总览

| 项 | 数量 | 说明 |
|---|---|---|
| 报告问题总数 | 5 | 派发单 §2 P2×4 + §3 P3×1；P0/P1 均为空 |
| 已闭环 | 5 | 逐条见第 2 节；其中 E-P3-02 为 P3 |
| 部分完成 | 0 | — |
| 未整改 | 0 | — |
| 申请豁免 | 0 | — |

一句话结论：派发单 5 个问题（P2×4、P3×1）已全部闭环，P0/P1 原本为空；治理仓侧无需本仓改动的待办记于 §5.4。

## 2. 问题闭环明细

| 问题ID | 等级 | 整改动作（改了什么） | 修改文件 | commit | 复现/验证命令 | 实际结果 | 自查结论 |
|---|---|---|---|---|---|---|---|
| M-P1-1 | P2 | 新增 B-lite `AGENTS.md`（43 行：红线+停问条件+验证命令，事实指向 README/HANDOVER/CONTRACTS）；HANDOVER 头部改写“不建 AGENTS”旧决策 | `AGENTS.md:1-43`（新增）；`HANDOVER.md:1-9`、`:45-52` | `4136bff` | `python3 scripts/audit_projects.py --projects dict_seg --no-write --fail-on none`；`python3 scripts/check_handover.py --projects dict_seg` | 问题 0 项（P0=0 P1=0 P2=0 P3=0）；handover 不合格 0 | 已闭环 |
| M-P2-2 | P2 | 新增 `scripts/check.sh` 本地门禁（pytest 全量，退出码 0 即通过）；README 测试节改为“改完必须跑” | `scripts/check.sh:1-6`（新增）；`README.md:170-180` | `76295a3` | `python3 scripts/check_test_gate.py --projects dict_seg`；`bash scripts/check.sh` | 缺门禁 0；`94 passed, 1 warning in 26.32s`（exit 0） | 已闭环 |
| M-P2-3 | P2 | 新增一页 `CONTRACTS.md`：输入声明、输出产物、6 条不变量、格式/版本、兼容承诺、失败模式/退出码、超时/幂等、最小可跑样例 | `CONTRACTS.md:1-104`（新增） | `4136bff` | `python3 scripts/check_drift.py --projects dict_seg`；`python3 scripts/audit_projects.py --projects dict_seg --no-write --fail-on none` | 漂移 0 项；audit 问题 0 项 | 已闭环 |
| E-P2-03 | P2 | 版本源表述改为“`pyproject.toml` 唯一源，`__version__` 为副本、发版时同步”；CHANGELOG 头部同步；版本测试断言仍引用 `__version__` 防漂移 | `HANDOVER.md:15`、`:49`、`:66`；`CHANGELOG.md:3`；`CONTRACTS.md:51` | `4136bff` | `grep -n "唯一源" HANDOVER.md CHANGELOG.md CONTRACTS.md`；`sed -n '268,282p' /Users/wainshine/newAI/yiAgent/registry/projects.yaml` | 表述已改；registry 现场已是 `version: "1.4.1"`、`version_source: pyproject.toml`（任务书所称 0.6.1 已不存在） | 已闭环 |
| E-P3-02 | P3 | README 测试节改“命令 + 期望输出 + 快照日期”，删除硬编码 94 用例；声明 `scripts/check.sh` 为 TST-05 冒烟；HANDOVER 验证命令同步 | `README.md:170-180`；`HANDOVER.md:70-77`；`CHANGELOG.md:5-8` | `76295a3`、`4136bff` | `grep -n "94 个用例" README.md`；`grep -n "scripts/check.sh" README.md HANDOVER.md`；`python3 scripts/check_handover.py --projects dict_seg` | 无 94 硬编码（grep exit 1）；两处均声明门禁；handover 不合格 0 | 已闭环 |

## 3. 逐条证据

### M-P1-1（缺 AGENTS.md，DOC-01）

- **原问题与证据**：派发单 §2 记录 `audit-20261130` 检出缺少 `AGENTS.md`；开工复核 `audit_projects.py` 输出 `agents: fail | 缺少 AGENTS.md`。
- **整改后证据**：

```text
命令：cd /Users/wainshine/newAI/dict_seg && wc -l AGENTS.md
输出：43 AGENTS.md（B-lite 上限 60 行）

命令：cd /Users/wainshine/newAI/yiAgent && python3 scripts/audit_projects.py --projects dict_seg --no-write --fail-on none
输出：完成：1 个项目｜问题 0 项（P0=0 P1=0 P2=0 P3=0）

命令：python3 scripts/check_handover.py --projects dict_seg
输出：check_handover 1.0.0｜项目 1｜不合格 0 / ✅ dict_seg
时间：2026-12-01 00:11
```

- **回归测试**：`bash scripts/check.sh` → `94 passed, 1 warning in 26.32s`（exit 0）。
- **关联变更**：CHANGELOG 未发布段已记；CONTRACTS 为同批新增，AGENTS 内链接可达（`check_links.py` 断链 0）。

### M-P2-2（未发现本地门禁命令，TST-14）

- **原问题与证据**：派发单 §2 记录无本地门禁；开工复核 `check_test_gate.py` 输出 `❌ dict_seg: 未发现 ...`。
- **整改后证据**：

```text
命令：cd /Users/wainshine/newAI/dict_seg && bash scripts/check.sh
输出：94 passed, 1 warning in 26.32s（exit 0；末行即摘要）
时间：2026-12-01 00:10

命令：cd /Users/wainshine/newAI/yiAgent && python3 scripts/check_test_gate.py --projects dict_seg
输出：check_test_gate 1.0.0｜项目 1｜缺门禁/失败 0 / ✅ dict_seg: bash scripts/check.sh
```

- **回归测试**：门禁本身即全量 pytest；未改业务代码，测试数与基线一致。
- **关联变更**：README“测试与验证”节写入“改完必须跑”；CHANGELOG 记录。

### M-P2-3（缺 CONTRACTS.md，API-01）

- **原问题与证据**：派发单 §2 / 开工复核 `check_drift.py` 输出 `[contracts] CONTRACTS.md — registry 登记了上下游，但缺 CONTRACTS.md（API-01）`。
- **整改后证据**：

```text
命令：cd /Users/wainshine/newAI/yiAgent && python3 scripts/check_drift.py --projects dict_seg
输出：check_drift 1.1.0｜漂移 0 项 / ✅ 未发现文档漂移
时间：2026-12-01 00:11

命令：sed -n '86,96p' /Users/wainshine/newAI/dict_seg/CONTRACTS.md
输出：§8 最小可跑样例（--pre-seg 确定性样例，实测输出 北京 2 / 清华 1 / 大学 1）
```

- **回归测试**：按 §8 样例实跑 `dict-seg /tmp/dict_seg_demo.txt --pre-seg --min-freq 1 --force` → exit 0，输出 UTF-8 无 BOM、两列 TSV、频次降序。
- **关联变更**：README 项目结构列入 `CONTRACTS.md`；CHANGELOG 记录。

### E-P2-03（VER-02 与 __version__ 单源实践冲突；registry 版本过期）

- **原问题与证据**：派发单 §2 指出 HANDOVER 写“`__version__` 单源、pyproject 手动同步”与治理 VER-02（唯一源为根 `pyproject.toml`）冲突；另称 registry 版本 0.6.1 过期。
- **整改后证据**：

```text
命令：grep -n "唯一源" HANDOVER.md CHANGELOG.md CONTRACTS.md
输出：HANDOVER.md:15 当前版本 v1.4.1（唯一源 pyproject.toml；__version__ 为副本，发版时同步）
      CHANGELOG.md:3 版本号唯一源：pyproject.toml；__version__ 为发版时同步的副本
      CONTRACTS.md:51 唯一源 pyproject.toml（当前 1.4.1）；__version__ 为副本
时间：2026-12-01 00:11

命令：sed -n '268,282p' /Users/wainshine/newAI/yiAgent/registry/projects.yaml
输出：version: "1.4.1"；version_source: "pyproject.toml（version=1.4.1）"；docs_grade: C；doc_profile: B-lite
```

- **回归测试**：`bash scripts/check.sh` 通过；版本测试仍断言 `__version__`（未改测试），防副本漂移。
- **关联变更**：未改 `dict_seg/__init__.py`、`pyproject.toml`（无需代码批）；registry 部分现场已一致，本仓未改治理仓。

### E-P3-02（README 写死 94 用例、无 TST-05 冒烟声明）

- **原问题与证据**：派发单 §3 记录 README 写死“94 个用例”、无冒烟声明；开工复核 README 测试节仅有 `python3 -m pytest tests/ -v` 与 `94` 数字。
- **整改后证据**：

```text
命令：cd /Users/wainshine/newAI/dict_seg && grep -n "94 个用例" README.md
输出：（无输出，exit 1）
时间：2026-12-01 00:11

命令：grep -n "scripts/check.sh" README.md HANDOVER.md
输出：README.md:175 bash scripts/check.sh     # 本地门禁：pytest 全量；退出码 0 即通过
      HANDOVER.md:73 bash scripts/check.sh     # 门禁：pytest 全量，退出码 0 即通过（TST-14/TST-05）

命令：python3 scripts/check_handover.py --projects dict_seg
输出：不合格 0（五段齐全、验证命令段可执行）
```

- **回归测试**：`bash scripts/check.sh` 实测 26.32s（<60s），无网络依赖，只写系统临时目录，满足 TST-05。
- **关联变更**：README“测试与验证”节；HANDOVER §4；CHANGELOG 未发布段。

## 4. 未闭环与豁免

| 问题ID | 状态 | 卡点 | 计划完成 | 申请豁免？ |
|---|---|---|---|---|
| — | — | 无未闭环项 | — | 否 |

> 5 个问题ID均已闭环；无 P0/P1；无豁免申请。

## 5. 残留风险与说明

- **未提交改动**：无。交付前 `git status --porcelain` 为空（见 §6 复验命令）。
- **交付复核（2026-12-01 00:13）**：`audit_projects` 问题 0 项；`check_handover` 不合格 0；`check_drift` 0；`check_links` 0；`bash scripts/check.sh` 94 passed；`git status --porcelain` 空；`git log -1 -- audit/r01/AUDIT-RECEIPT.md` == `git rev-parse HEAD`。
- **环境差异**：验证环境 macOS / Python 3.14 / pytest 9.0.3；jieba 触发 `pkg_resources` deprecation warning（非失败）。若有 `gsort` 则外部排序用 GNU sort，否则 BSD sort；两者均已由测试桩覆盖。
- **范围外发现（未修，未计入本回执问题数）**：
  1. `python3 -m dict_seg` 只加载模块、不执行 CLI（`dict_seg/__main__.py` 无 `if __name__ == "__main__"` 调用）；`dict-seg` 控制台入口正常。需代码批，非本次文档范围。
  2. `_sort_by_freq_final` 未登记 `_running_sorts`，Ctrl-C 时可能留孤儿 sort（HANDOVER §3.2 已登记）。
  3. `.gitignore` 缺 `.env`/凭据层（audit GIT-01 warn）；派发单未列入，未顺手改。
  4. `docs/requests/` 缺失（audit API-10 warn）；B-lite 不要求 docs/，按治理仓待办处理。

### 5.4 治理仓待办（只读，未改 `yiAgent`）

| ID | 事项 | 现状/证据 | 建议 |
|---|---|---|---|
| M-P2-1 | 缺少 `docs/`（DOC-06） | B-lite 不要求 docs/：`yiAgent/docs/01-文档体系.md:39` 定义 B-lite 为“≤200 tracked 文件且无 docs/”，DOC-06 只约束 A/B 档；本仓 tracked=13、registry `doc_profile: B-lite` | 无需动作；如升级 A/B 档再补 |
| E-P2-03（registry 部分） | registry 版本 0.6.1 过期 | `registry/projects.yaml:274-275` 现场已是 `version: "1.4.1"`、`version_source: "pyproject.toml（version=1.4.1）"` | 无需动作；如需刷新 `last_commit`（当前 2026-09-04）由治理侧处理 |
| W1 验收登记 | 本仓交付 HEAD/回执未进验收台账 | `yiAgent/reports/w1-dispatch/ACCEPTANCE.md` 首批 4 仓未含 dict_seg | 主会话复验后在治理仓登记 |
| 环境核对 | 任务书称治理仓 commit `e88a5c5`，实际为 `25d079f`（v0.7.1-5-g25d079f） | `git -C yiAgent rev-parse HEAD` | 主会话核对，本仓只读未改 |

## 6. 审计方复验

| 复验项 | 做法 | 结果 |
|---|---|---|
| 抽查 M-P1-1 | `python3 scripts/check_handover.py --projects dict_seg`，并读 `AGENTS.md` | 待复验（本仓自测：不合格 0） |
| 抽查 M-P2-2 | `cd dict_seg && bash scripts/check.sh` | 待复验（本仓自测：94 passed，exit 0） |
| 抽查 M-P2-3 | `python3 scripts/check_drift.py --projects dict_seg` | 待复验（本仓自测：漂移 0） |
| 复核全量 | `python3 scripts/audit_projects.py --projects dict_seg --no-write --fail-on none` | 待复验（本仓自测：问题 0 项） |
| 复现证据有效性 | 上述命令均可独立运行；输出与 §2/§3 一致 | 待复验 |
| 是否引入新问题 | 同 audit 命令 | 待复验（本仓自测：无新增） |
| 树状态 | `git status --porcelain` | 待复验（交付时为空） |
| 回执最后提交 | `git log -1 --format=%H -- audit/r01/AUDIT-RECEIPT.md` == `git rev-parse HEAD` | 待复验（交付时已核验） |

- 复验人：审计会话（待指派）｜复验日期：待定｜结论：待复验
- 签字：业主/审计负责人（待签）；**整改方不对自己签字。**
