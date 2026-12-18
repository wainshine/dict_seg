# CHANGELOG

dict-seg 版本历史。版本号唯一源：`pyproject.toml`；`dict_seg/__init__.py::__version__` 为发版时同步的副本（测试断言引用副本防漂移）。

## 未发布（review-1218 自审，2026-12-18）

- 目录输入重跑防自吞（A-01）：`run_pipeline` 与 `merge_wordfreq_files` 收集输入时按 realpath 排除本次 `-o` 输出文件自身；自定义输出位于输入目录时不再把上次输出当输入导致词频翻倍（新增 2 个回归）
- 预分词 text API（A-02）：`count_presegmented_text` / `count_presegmented_text_pos` 按行切分，多行文本中换行不再并入 token；与行式 API 行为一致（新增 2 个回归）
- 包根导出（A-03）：`cut_and_count_text` / `cut_and_count_text_pos` 加入 `dict_seg.__init__` 与 `__all__`，README Python API 补示例（新增 1 个导出回归）
- UTF-8 采样边界（A-06）：64KiB 采样末尾截断多字节字符时改用增量解码容忍，合法 UTF-8 不再被误判为 `cp037` 并输出空文件
- merge 文件边界（A-07）：拼接前若上一文件未以换行结尾则补 `\n`，无尾换行的词频文件不再与下一文件粘连丢记录
- 超大文件同名隔离（A-08）：每个 huge file 使用独立 split 子目录，递归目录下同名文件不再互相覆盖分片
- merge 输入编码（A-09）：按 `_detect_file_encoding` 解码为 UTF-8，GBK 词频文件不再产出乱码/丢失；原 GBK 回归补内容断言
- sort 临时目录与 GNU 识别（A-10）：两处 sort 子进程 `TMPDIR` 指向本轮临时目录；GNU sort 按 `--version` 识别，Linux 上 `--mem`/`--workers` 生效
- 显式单文件输入（A-11）：仅目录输入时按 `wordfreq` 文件名排除，显式单文件不再被静默丢弃
- merge 收集范围（A-12）：按文件名收集 wordfreq，不再受文本扩展名白名单限制（补 `.tsv` 回归）
- CLI 数值校验（A-13）：`--mem`/`--workers`/`--worker-timeout` ≥1、`--min-freq` ≥0，越界由 click exit 2
- 进度流口径（A-14）：CONTRACTS 改为 tqdm 分段进度写 stderr，汇总/告警写 stdout
- 最终 drain 超时异常路径补 `pbar.close()`，对齐 CONTRACTS §6「关闭进度条」（A-05）
- README/CONTRACTS/AGENTS/HANDOVER 轮次与快照对齐（A-04）；回执：[audit/review-1218/AUDIT-RECEIPT.md](./audit/review-1218/AUDIT-RECEIPT.md)（自审，不替代 L2）

## 未发布（review-1214 自审，2026-12-14）

- 修复 UTF-8 BOM 输入（A-01）：编码检测返回 `utf-8-sig` 并在读取时剥离 BOM；`merge_wordfreq_files` 跳过输入 BOM，避免输出带 BOM、首词重复（新增 2 个回归）
- `dict-seg-merge` 输入校验（A-02）：CLI 参数 `file_okay=False`（文件输入 exit 2），API 抛 `NotADirectoryError`（新增 2 个回归）
- README/CONTRACTS 同步：Python API 的 macOS `spawn` 主模块保护说明、BOM 行为、merge 输入失败模式（A-01~A-03）
- 文档轮次对齐（A-04/A-05）：README audit 行与 `merged` 排除描述；HANDOVER `audit-round=3`/`audit-baseline=ed00f67`；AGENTS Git 规则覆盖 review-1214 并补 D-031 证据内嵌规则
- `.gitignore` 按治理模板补齐系统/编辑器、Python 环境/缓存、临时/大文件与敏感样例忽略层（A-06）
- 回执：[audit/review-1214/AUDIT-RECEIPT.md](./audit/review-1214/AUDIT-RECEIPT.md)（自审，不替代 L2）

## 未发布（review-1213 未闭环收尾，2026-12-14）

- 修复纯 Big5 编码误判：UTF-8 容错分支同时看替换率与 CJK 占比，纯 Big5 回退到 big5（A-06；新增 `test_big5_fallback` 与 UTF-8 坏字节回归）
- `python3 -m dict_seg` 补模块入口调用（A-07；新增 CLI 回归）
- 最终频次排序登记 `_running_sorts`，Ctrl-C 可终止；sort 失败统一 `RuntimeError`（A-08；新增 2 个回归）
- `.gitignore` 补 `models/`、`weights/` 与常见模型/压缩产物（A-11）
- AGENTS/HANDOVER Git 规则对齐 D-032/D-033：只禁 pull/push/reset/checkout/改历史，本地 add/commit 允许（作者 `yiAgent` + trailers）、不要求 GitHub CLI、pull 非 commit 前置（A-10）
- 历史 v1.0.0~v1.4.1 为 lightweight tag：未移动/删除，待业主决策（A-09）
- 回执更新：[audit/review-1213/AUDIT-RECEIPT.md](./audit/review-1213/AUDIT-RECEIPT.md)

## 未发布（review-1213 存量治理自审，2026-12-13）

- `.gitignore` 补凭据/隐私、数据与产物、缓存三节（GIT-01/SEC-06；A-01）
- HANDOVER 按模板补 `writer/until` 与 `known_gaps`，`audit-round` 滚动到 2，`audit-baseline` 改为 commit `643d6e8`；刷新状态快照/待办/下一步，D-002 去掉会过期的 tracked 计数（A-02、A-05）
- README/CONTRACTS 补纯 Big5 编码已知限制，避免宣称与实测不一致（A-03；功能修复待代码批，A-06）
- README「项目结构」补 `audit/`；测试快照日期刷新为 2026-12-13（A-04）
- 回执：[audit/review-1213/AUDIT-RECEIPT.md](./audit/review-1213/AUDIT-RECEIPT.md)；自审不替代 L2

## 未发布（W1 非代码整改，2026-12-01）

- 新增 `scripts/check.sh` 本地门禁（pytest 全量，TST-14）；README 测试节改为「命令 + 期望输出 + 快照日期」并声明 TST-05 冒烟（M-P2-2、E-P3-02）
- 新增 `AGENTS.md`（B-lite ≤60 行）与 `CONTRACTS.md`（一页：输入/输出/不变量/格式/失败模式/超时/样例）；HANDOVER 重构为五段并统一版本源表述（M-P1-1、M-P2-3、E-P2-03）

## v1.4.1（2026-09-03，自审计修复）

第 4 代主会话自审计修复（无行为变更的功能项，纯 bugfix + 测试 + 文档）：

- `merge_wordfreq_files` 读输入加 `errors="replace"`：GBK 等非 UTF-8 词频文件不再 `UnicodeDecodeError` 崩溃（mojibake 词由中文过滤层筛除）
- 版本号单源化：`__init__.py` 新增 `__version__`，`__main__.py` 两处 `@click.version_option` 改为引用（原硬编码 "1.4.0" 有漂移风险）
- 修复环境依赖测试 `test_gnu_sort`/`test_bsd_sort`：`_SORT_BIN` 一并打桩，装了 coreutils（gsort）的机器上不再失败
- 补测试覆盖：`cut_and_count_text_pos` / `count_presegmented_text` / `count_presegmented_text_pos` 三个公开 API（原仅 import 从未调用）、GBK 编码回退、GBK wordfreq 合并回归；测试 87 → 94
- README 修正：文件夹分词排除规则描述与代码对齐（实际只排除文件名含 `wordfreq` 者）；补充自动生成文件名含日期 `{stem}_{YYYYMMDD}_wordfreq.txt` 的说明
- 文档建设：新建 CHANGELOG.md（本文件，版本历史自 README 抽离并补录 v1.3.0）、新建 HANDOVER.md（代际交接）

## v1.4.0（2026-08-06）

- worker IPC 改造：batch 写入临时输入文件，worker 只接收文件路径（不再 pickle 大列表）
- 过滤并入 merge 单遍扫描（中文过滤 + min_freq + 非整数容错），省一轮全量 I/O
- `--temp-dir` 自定义临时目录（大语料避免撑爆系统盘），开始前磁盘空间不足 WARNING
- `--worker-timeout` 可调 worker 超时（`WORKER_TIMEOUT_S` 常量，默认 600s）
- user-dict 改由 Pool initializer 每 worker 进程加载一次（原每个 batch 重复加载）
- macOS spawn 改用 `get_context("spawn")`，不再强制修改全局 multiprocessing 状态
- `_merge_sorted_word_counts` 非整数 freq 容错（dict-seg-merge 处理脏数据不崩溃）
- 单文件 wordfreq 也走完整 merge 流程（原直接 copy，行为不一致）
- 编码检测回退改 `charset_normalizer.from_bytes` 64KB 采样（原 `from_path` 扫全文件）
- user_dict 路径不存在时提前报 FileNotFoundError
- 在途任务上限 workers×2（原 ×4），降低内存峰值
- `--pre-seg --strip-html` 组合打 WARNING（strip-html 在预分词模式无效）
- 空语料输出空文件（原写 header 行，与正常输出格式不一致）
- sort 进度条仅 tty 环境打印（重定向日志不再刷屏）
- tqdm total 随实际 dispatch 动态上调（不再溢出 100%）
- `_safe_chunks` 包装生成器：文件读取错误真正跳过（原 try/except 对生成器无效，损坏文件会崩溃流水线）
- 背压处 worker 异常时 `pbar.close()` + `pool.terminate()` 后再抛出
- 测试 73 → 87

## v1.3.0（2026-05，超长行治理）

> 本节为补录：当时 README 未单立 v1.3.0 章节，改动被并入了 v1.2.0 列表。

- 新增 `MAX_CHUNK_CHARS`（2M）：`_read_chunks_by_lines` 字符限流，与 `CHUNK_LINES` 双触发
- 超长行自动切 200K 字符子块（`SINGLE_LINE_CHAR_CHUNK`）
- `_is_single_line_file` 检测标准改为平均行长 >64KB（原仅 500MB 探测上限）
- 新增 `_split_file_to_dir`：超长行文件先拆分为 500MB 子文件再走正常流水线
- 删除死代码 `_process_single_line_file`（~72 行）
- 测试 67 → 73

## v1.2.0（2026-05）

- `--pre-seg` 预分词文件词频统计（直接 tab 切分计数，不走 jieba，极快）
- `--pre-seg --pos` 预分词词性标注（词典直接查找，不切分 token，未知标 `x`）
- `count_presegmented` / `count_presegmented_pos` Python API
- `--user-dict` 支持自定义 jieba 词典
- `--version` CLI 选项
- `use_pos` 参数命名（替换 `no_pos` 双否定）
- cgroup-aware `cpu_count()`（容器环境自动限并发）
- worker `.get()` 600s 超时保护
- `_is_single_line_file` 500MB 探测上限（不再全量读取）
- 进度条行数估算基于前 64KB 换行符采样
- 单行文件 bytes/char 估算基于实际编码采样
- 损坏文件/编码检测失败自动跳过（非崩溃）
- 过滤阶段 `int(freq_s)` 容错（跳过非整数行）
- 提取共享 helpers：`_filter_and_sort_final`、`_monitor_sort_progress`
- `merge_wordfreq_files` 增加排序进度监控
- POS 合并 guard `pos_counts` 全覆盖
- `--strip-html` 用 `\n` 拼接行保留边界

## v1.0.0（2026-05-08，首个版本）

- 基于 jieba 的批量中文分词 + 词频统计流水线
- 文件/文件夹递归输入，系统 sort 外部排序，多进程并行
- `--pos` 词性标注模式（`word\tpos\tfreq`）
- `dict-seg-merge` 词频文件合并工具
- 三层过滤：worker 垃圾正则 → merge 中文过滤 → merge min_freq
