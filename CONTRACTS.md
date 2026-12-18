# dict-seg 对外契约（CONTRACTS）

> 文档ID：`dict-seg-API-001`｜状态：生效 v1.4｜归属：主会话｜生效：`2026-12-01`（v1.4 修订 2026-12-18）
> 关联：[README.md](./README.md)（用法）、[HANDOVER.md](./HANDOVER.md)（状态/坑）、治理规范 `../yiAgent/docs/11-上下游接口.md`
> 本文件是跨仓契约唯一书写处；代码与本文冲突时先停下对齐。B-lite 一页指针：细节以代码与 `tests/` 为准。

## 1. 读谁（输入）

| 上游 | 入口 | 格式 | 失败怎么办 |
|---|---|---|---|
| `dict_build_py`（registry 登记，未在本仓代码内接线） | 用户传给 CLI/`run_pipeline()` 的语料路径；本仓不主动拉取 | 文本文件；目录递归只收 `.txt/.csv/.json/.sql/.md/.html/.htm`（单文件不校验扩展名；merge 按文件名收集 wordfreq，不限扩展名） | 路径不存在：CLI 退出码 2（click），API `FileNotFoundError` |
| 用户 | `--user-dict` 自定义 jieba 词典 | UTF-8 文本词典 | 路径不存在：`FileNotFoundError`（API）/非零退出（CLI） |
| 用户 | 编码 | UTF-8 优先（UTF-8 BOM 自动剥离，检测返回 `utf-8-sig`；64KB 采样末尾截断多字节字符按增量解码容忍）；回退 GB18030 → GBK → Big5 → charset_normalizer；merge 输入同样检测并按 UTF-8 重写（`errors="replace"`） | 检测/读取异常：`WARNING` 并跳过该文件 |

只读声明：对上表输入（语料、用户词典）只读，不修改、不移动、不删除；编码检测只读 64KB 采样。

## 2. 谁读我（输出）

| 消费方 | 产物 | 入口 | 格式/承诺 |
|---|---|---|---|
| `dict_ner`（registry 登记） | 词频表 | `run_pipeline()` 返回的 `output_path` | TSV，UTF-8，`word\tfreq` 或 `word\tpos\tfreq`；兼容承诺见 §5 |
| 下游/人工 | 合并词频表 | `merge_wordfreq_files()` 返回值 | 同上 |

产物清单（稳定文件；均可重建、不入 git）：

| 产物 | 默认路径 | 生成命令 |
|---|---|---|
| 分词词频 | 单文件 `<同目录>/<stem>_<YYYYMMDD>_wordfreq.txt`；目录 `<input_dir>/<dirname>_<YYYYMMDD>_wordfreq.txt` | `dict-seg INPUT` |
| POS 词频 | 同上，后缀 `_pos_wordfreq.txt` | `dict-seg INPUT --pos` |
| 合并词频 | `<input_dir>/merged_<YYYYMMDD>_wordfreq.txt`（POS 同后缀规则） | `dict-seg-merge INPUT_DIR` |

## 3. 不变量

| ID | 不变量 | 验证方式 |
|---|---|---|
| INV-1 | 输出 UTF-8 无 BOM、LF 换行、无表头；列数固定 2（默认）或 3（POS），`\t` 分隔；词内制表/换行替换为空格 | `file -I` + `tests/test_dict_seg.py` |
| INV-2 | 输出按频次列数值降序（默认第 2 列，POS 第 3 列）；同频次行序不作承诺 | `_sort_by_freq_final` + 抽样 |
| INV-3 | 仅保留含中文（U+4E00–U+9FFF）的词，且 `freq >= --min-freq`（默认 5）；非整数频次行跳过 | `_merge_sorted_word_counts` 测试 |
| INV-4 | POS 模式同词只一行，词性取该词频次最高者（并列取先遇到者，不承诺跨版本稳定） | merge 测试 |
| INV-5 | 默认不覆盖已有输出：存在且无 `--force` 时提示并原样返回，退出码 0（静默无操作，已知失败模式，见 §6） | `--force` 测试 |
| INV-6 | 空语料/全部文件被跳过时输出空文件（0 字节），退出码 0 | 空语料测试 |

## 4. 格式与版本

| 项 | 值 |
|---|---|
| 编码 | 输出恒 UTF-8（无 BOM）；输入自动检测 |
| 换行 / 分隔符 | `\n` / `\t` |
| 时区 / 单位 / 坐标系 | 不适用（无时间戳、物理量、空间数据） |
| 格式版本 | 无独立 `schema_version` 字段；当前格式视为 `v1`（`word\tfreq` / `word\tpos\tfreq`） |
| 项目版本 | 唯一源 `pyproject.toml`（当前 1.4.1）；`dict_seg/__init__.py::__version__` 为副本，发版时同步 |

格式演进：新增列、改列序/语义 = 不兼容；新增可选 CLI 参数、新增 Python API = 兼容。

## 5. 兼容承诺

- **兼容**：新增 CLI 选项/Python API、放宽输入编码、新增输出文件而不改既有列。
- **不兼容**：改列名/列序/分隔符/编码/排序语义、删除或改名 CLI/API、改默认过滤或 `min_freq` 默认值 → 必须先发跨仓通知（本仓 B-lite 不设 `docs/requests/`，由主会话在治理仓走工单）、同步 CHANGELOG/CONTRACTS，下游签收后再发版。
- **弃用**：先标弃用并保留至少 1 个版本，再删除；CHANGELOG 与本文双处登记。
- **下游签收**：截至 v1.0 仅有 registry 依赖登记，未收到 `dict_ner` 书面签收；登记若与实际不符，由主会话修正 registry，不改本仓代码。

## 6. 失败模式与退出码

| 场景 | 检测 | 对外表现 |
|---|---|---|
| 输出已存在且无 `--force` | `os.path.exists` | 提示 + 退出码 0，不覆盖（静默降级，已登记） |
| 单文件编码检测/读取失败 | 异常捕获 | `WARNING` + 跳过该文件，继续 |
| 临时盘空间不足 | `shutil.disk_usage` | `WARNING`，不中止 |
| worker 超时（默认 600s/batch） | `future.get(timeout)` | 关闭进度条、终止 pool、抛异常，CLI 非零退出 |
| 系统 sort 失败 | sort 返回码非 0 | `RuntimeError`，CLI 非零退出 |
| `--user-dict` 不存在 | `os.path.isfile` | `FileNotFoundError`，CLI 非零退出 |
| 输入路径不存在 | click `exists=True` | 退出码 2 |
| merge 输入不是目录 | click `file_okay=False` / `os.path.isdir` | CLI 退出码 2；API `NotADirectoryError` |
| 无 wordfreq 输入（merge） | 文件收集为空 | 打印提示，返回 `""` 或给定路径，退出码 0 |

退出码约定：0 成功；2 参数错误（click，含越界数值）；1 运行期未捕获异常。汇总/告警写 stdout（`WARNING:` 前缀），tqdm 分段进度写 stderr，异常 traceback 写 stderr。

## 7. 超时、重试与幂等

| 项 | 值 |
|---|---|
| worker 超时 | 默认 600s/batch，`--worker-timeout` 可调；超时中止任务，不自动重试 |
| sort 超时 | 无超时（外部 `sort`/`gsort` 进程）；Ctrl-C 时终止已登记 sort |
| sort 资源参数 | GNU sort 按 `--version` 识别并透传 `--mem`/`--workers`（`-S`/`--parallel`；BSD sort 不支持则忽略内存预算）；两处 sort 子进程的 `TMPDIR` 均指向本轮临时目录（受 `--temp-dir` 约束） |
| 重试 | 无自动重试；失败需人工重跑 |
| 幂等性 | 同一输入重跑可重建同一词频集合（同频次行序不承诺）；目录输入时本次 `-o` 输出文件自身自动排除、不计入输入；`--force` 覆盖输出 |

平台约束：macOS 下 `run_pipeline()` 使用 `spawn`；Python 脚本调用须置于 `if __name__ == "__main__":` 下，否则 multiprocessing 抛 `RuntimeError`（`merge_wordfreq_files()` 不启进程池，不受影响）。

## 8. 最小可跑样例

```bash
printf '北京\t清华\n北京\t大学\n' > /tmp/dict_seg_demo.txt
dict-seg /tmp/dict_seg_demo.txt --pre-seg --min-freq 1 --force
# 输出：/tmp/dict_seg_demo_<YYYYMMDD>_wordfreq.txt
# 内容（UTF-8、无表头、频次降序）：
# 北京	2
# 清华	1
# 大学	1
```

期望：退出码 0；输出两列 TSV、无 BOM、按频次降序。回归覆盖见 `bash scripts/check.sh`。

## 9. 变更记录

| 版本 | 日期 | 变更 | 类型 |
|---|---|---|---|
| v1.4 | 2026-12-18 | 目录输入自动排除本次 `-o` 输出文件自身；预分词 text API 按行切分；`cut_and_count_text(_pos)` 包根导出；UTF-8 采样边界增量解码；merge 文件边界补换行并检测编码；超大文件分片独立目录；sort TMPDIR/GNU 识别；显式 wordfreq 单文件不再排除；merge 不限扩展名；CLI 数值校验；进度流口径对齐（review-1218 A-01~A-14） | 行为修复/API 补充/文档修订 |
| v1.3 | 2026-12-14 | UTF-8 BOM 输入自动剥离（含 merge 输入）；merge 输入非目录改为清晰报错；补 Python API 平台约束（review-1214 A-01/A-02/A-03） | 行为修复/文档修订 |
| v1.2 | 2026-12-14 | 纯 Big5 回退修复；最终排序失败统一 `RuntimeError`（review-1213 收尾 A-06/A-08） | 行为修复 |
| v1.1 | 2026-12-13 | 编码行补 Big5 已知限制（review-1213 自审 A-03） | 文档修订 |
| v1.0 | 2026-12-01 | 首版：按 W1 M-P2-3 从代码与测试提取 | 新建 |
