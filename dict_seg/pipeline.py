import collections
import collections.abc
import codecs
import os
import re
import shutil
import sys
import time
import threading
import subprocess
import tempfile
import multiprocessing as mp
from datetime import date

import tqdm

from .config import (
    DEFAULT_MEM_MB, WORKERS, MIN_FREQ, CHUNK_LINES, CHUNKS_PER_BATCH,
    SINGLE_LINE_CHAR_CHUNK, BYTE_BUF, TEXT_EXTENSIONS, OUTPUT_FILE_SUFFIX,
    OUTPUT_FILE_SUFFIX_POS, MAX_CHUNK_CHARS, WORKER_TIMEOUT_S,
)
from .segment import cut_and_count, cut_and_count_pos
from .segment import count_presegmented, count_presegmented_pos

_SORT_BIN = "gsort" if shutil.which("gsort") else "sort"


def _is_gnu_sort(binary: str) -> bool:
    if binary == "gsort":
        return True
    try:
        version = subprocess.run([binary, "--version"],
                                 capture_output=True, text=True, timeout=5)
        return "GNU" in (version.stdout or "")
    except (OSError, subprocess.SubprocessError):
        return False


_SORT_IS_GNU = _is_gnu_sort(_SORT_BIN)
_CHINESE_RE = re.compile(r"[\u4E00-\u9FFF]")

_running_sorts: list[subprocess.Popen] = []


def _split_file_to_dir(filepath: str, output_dir: str,
                       approx_bytes: int = 500 * 1024 * 1024) -> list[str]:
    encoding = _detect_file_encoding(filepath)
    char_limit = max(100_000, approx_bytes // 3)
    chunk_paths: list[str] = []
    part = 0
    carryover = b""
    out = None
    acc_chars = 0
    basename = os.path.splitext(os.path.basename(filepath))[0]
    with open(filepath, "rb") as fin:
        while True:
            data = fin.read(BYTE_BUF)
            if not data:
                if carryover and out:
                    text = carryover.decode(encoding, errors="replace")
                    out.write(text.encode("utf-8"))
                break
            segment = carryover + data
            try:
                text = segment.decode(encoding)
                carryover = b""
            except UnicodeDecodeError:
                for cut in range(-1, -5, -1):
                    try:
                        text = segment[:cut].decode(encoding)
                        carryover = segment[cut:]
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    text = segment.decode(encoding, errors="replace")
                    carryover = b""
            for i in range(0, len(text), char_limit):
                piece = text[i:i + char_limit]
                encoded = piece.encode("utf-8")
                if out is None or acc_chars + len(piece) > char_limit:
                    if out:
                        out.close()
                    part += 1
                    path = os.path.join(output_dir, f"{basename}_p{part:04d}.txt")
                    chunk_paths.append(path)
                    out = open(path, "wb")
                    acc_chars = 0
                out.write(encoded)
                acc_chars += len(piece)
    if out:
        out.close()
    return chunk_paths


def _make_sort_cmd(mem_mb: int, workers: int, *args: str) -> list[str]:
    cmd = [_SORT_BIN]
    if _SORT_IS_GNU:
        cmd.extend(["-S", f"{mem_mb}M", f"--parallel={workers}"])
    cmd.extend(args)
    return cmd


def _kill_running_sorts():
    for p in _running_sorts:
        try:
            p.terminate()
            p.wait(timeout=5)
        except Exception:
            try:
                p.kill()
                p.wait(timeout=2)
            except Exception:
                pass
    _running_sorts.clear()


def _monitor_sort_progress(p: subprocess.Popen, output_path: str,
                           input_path: str, label: str = "Sorting") -> None:
    if not sys.stderr.isatty():
        while p.poll() is None:
            time.sleep(3)
        return
    in_size = os.path.getsize(input_path)
    t0 = time.time()
    while p.poll() is None:
        out_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
        pct = out_size / in_size * 100 if in_size > 0 else 0
        elapsed = time.time() - t0
        print(f"\r    {label}... {pct:.0f}% ({elapsed:.0f}s)",
              end="", flush=True)
        time.sleep(3)
    elapsed = time.time() - t0
    print(f"\r    {label}... 100% ({elapsed:.0f}s)", flush=True)


def _sort_by_freq_final(input_path: str, output_path: str, use_pos: bool,
                        mem_mb: int, workers: int,
                        tmp_dir: str | None = None) -> None:
    print("  Sorting by frequency descending...")
    sort_key = "-k2,2" if not use_pos else "-k3,3"
    sort_env = {**os.environ, "LC_ALL": "C"}
    if tmp_dir:
        sort_env["TMPDIR"] = tmp_dir
    p = subprocess.Popen(
        _make_sort_cmd(mem_mb, workers,
                       "-t", "\t", sort_key, "-nr",
                       "-o", output_path, input_path),
        stderr=subprocess.PIPE, text=True,
        env=sort_env,
    )
    _running_sorts.append(p)
    _, stderr = p.communicate()
    if p.returncode != 0:
        raise RuntimeError(f"Sort failed: {stderr}")


def _init_worker(user_dict: str | None) -> None:
    if user_dict:
        import jieba
        jieba.load_userdict(user_dict)


def _write_batch_input(lines: list[str], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(line if line.endswith("\n") else line + "\n"
                     for line in lines)


def _segment_worker(args: tuple[str, str, bool, bool, bool]) -> None:
    in_path, tmp_path, use_pos, strip_html, pre_seg = args
    try:
        with open(in_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        if pre_seg:
            counter = (count_presegmented_pos(lines) if use_pos
                       else count_presegmented(lines))
        elif not use_pos:
            counter = cut_and_count(lines, strip_html=strip_html)
        else:
            counter = cut_and_count_pos(lines, strip_html=strip_html)
        _write_counter_to_file(counter, tmp_path, use_pos)
    finally:
        try:
            os.remove(in_path)
        except OSError:
            pass


# ── File collection ──────────────────────────────────────────────

def _collect_files(path: str,
                   extensions: set[str] | None = TEXT_EXTENSIONS) -> list[str]:
    if os.path.isfile(path):
        return [path]
    if os.path.isdir(path):
        result = []
        for root, _dirs, files in os.walk(path):
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if extensions is None or ext in extensions:
                    result.append(os.path.join(root, f))
        return sorted(result)
    raise FileNotFoundError(f"Path not found: {path}")


def _make_output_path(input_path: str, suffix: str | None = None) -> str:
    suf = suffix or OUTPUT_FILE_SUFFIX
    today = date.today().strftime("%Y%m%d")
    if os.path.isfile(input_path):
        stem = os.path.splitext(os.path.basename(input_path))[0]
        return os.path.join(
            os.path.dirname(input_path) or ".",
            f"{stem}_{today}_{suf}",
        )
    else:
        name = os.path.basename(input_path.rstrip("/"))
        return os.path.join(input_path, f"{name}_{today}_{suf}")


# ── Encoding detection ───────────────────────────────────────────

def _detect_file_encoding(filepath: str) -> str:
    with open(filepath, "rb") as f:
        sample = f.read(64 * 1024)

    # UTF-8 BOM 是 UTF-8 签名而非正文；按 utf-8-sig 读取时自动剥离
    if sample.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"

    try:
        # 采样可能截断末尾多字节字符；final=False 只判真实非法字节
        text = codecs.getincrementaldecoder("utf-8")().decode(
            sample, final=False)
        if "\ufffd" not in text:
            return "utf-8"
    except UnicodeDecodeError:
        text = sample.decode("utf-8", errors="replace")
        n = len(text)
        if n:
            bad_ratio = text.count("\ufffd") / n
            cjk_ratio = sum(1 for c in text
                            if 0x4E00 <= ord(c) <= 0x9FFF) / n
            # 纯 Big5/GBK 在 UTF-8 下替换率很高，不能因为偶发 CJK 就判 utf-8
            if ((bad_ratio <= 0.05 and cjk_ratio > 0.005)
                    or (bad_ratio <= 0.2 and cjk_ratio > 0.1)):
                return "utf-8"

    candidates = ["gb18030", "gbk", "big5"]
    best_enc = "utf-8"
    best_ratio = 0.0

    for enc in candidates:
        try:
            text = sample.decode(enc, errors="replace")
            ch = sum(1 for c in text
                 if 0x4E00 <= ord(c) <= 0x9FFF)
            ratio = ch / len(text) if len(text) > 0 else 0
            if ratio > best_ratio:
                best_ratio = ratio
                best_enc = enc
        except (UnicodeDecodeError, LookupError):
            continue

    if best_ratio > 0.01:
        return best_enc

    try:
        import charset_normalizer
        result = charset_normalizer.from_bytes(sample)
        best = result.best()
        if best and best.encoding:
            return best.encoding
    except Exception:
        pass

    return best_enc


# ── Single-line file detection ───────────────────────────────────

def _is_single_line_file(filepath: str) -> bool:
    size = os.path.getsize(filepath)
    if size < 100 * 1024 * 1024:
        return False
    max_probe = 500 * 1024 * 1024
    with open(filepath, "rb") as f:
        count = 0
        bytes_read = 0
        while bytes_read < max_probe:
            data = f.read(4 * 1024 * 1024)
            if not data:
                break
            bytes_read += len(data)
            count += data.count(b"\n")
            if count > 10:
                if bytes_read / count > 65536:
                    return True
                return False
    return count <= 10


# ── Multi-line chunked read ──────────────────────────────────────

def _read_chunks_by_lines(path: str, n: int, encoding: str = "utf-8") -> "collections.abc.Generator[list[str], None, None]":
    chunk: list[str] = []
    chunk_chars = 0
    max_line_chars = SINGLE_LINE_CHAR_CHUNK
    with open(path, "r", encoding=encoding, errors="replace") as f:
        for line in f:
            if len(line) > max_line_chars:
                for i in range(0, len(line), max_line_chars):
                    sub = line[i:i + max_line_chars]
                    chunk.append(sub)
                    chunk_chars += len(sub)
                    if len(chunk) >= n or chunk_chars >= MAX_CHUNK_CHARS:
                        yield chunk
                        chunk = []
                        chunk_chars = 0
            else:
                chunk.append(line)
                chunk_chars += len(line)
                if len(chunk) >= n or chunk_chars >= MAX_CHUNK_CHARS:
                    yield chunk
                    chunk = []
                    chunk_chars = 0
        if chunk:
            yield chunk


def _safe_chunks(path: str, n: int, encoding: str = "utf-8"):
    """Yield chunks like _read_chunks_by_lines, but log-and-stop on read errors.

    _read_chunks_by_lines is a generator: the open() happens on first
    next(), so a try/except around its call site never catches read
    failures. This wrapper catches them mid-iteration instead.
    """
    try:
        yield from _read_chunks_by_lines(path, n, encoding=encoding)
    except Exception:
        print(f"  WARNING: Cannot read {path}, skipping.")


# ── Temp file I/O ────────────────────────────────────────────────

def _write_counter_to_file(counter: "collections.Counter", path: str, use_pos: bool = True) -> None:
    with open(path, "w", encoding="utf-8") as f:
        if not use_pos:
            for w, c in counter.items():
                w = w.replace("\t", " ").replace("\n", " ").replace("\r", " ")
                f.write(f"{w}\t{c}\n")
        else:
            for (w, pos), c in counter.items():
                w = w.replace("\t", " ").replace("\n", " ").replace("\r", " ")
                pos = pos.replace("\t", " ").replace("\n", " ").replace("\r", " ")
                f.write(f"{w}\t{pos}\t{c}\n")


def _concat_temp_files(paths: list[str], output_path: str) -> None:
    with open(output_path, "wb") as out:
        for tp in paths:
            with open(tp, "rb") as f:
                shutil.copyfileobj(f, out)
            os.remove(tp)


def _concat_wordfreq_files(paths: list[str], output_path: str) -> None:
    """Concatenate wordfreq inputs as UTF-8 with clean line boundaries."""
    with open(output_path, "wb") as out:
        ended_with_newline = True
        for path in paths:
            try:
                enc = _detect_file_encoding(path)
                with open(path, "r", encoding=enc, errors="replace",
                          newline="") as fin:
                    chunk = fin.read(BYTE_BUF)
                    if chunk and not ended_with_newline:
                        out.write(b"\n")
                    while chunk:
                        out.write(chunk.encode("utf-8"))
                        ended_with_newline = chunk.endswith("\n")
                        chunk = fin.read(BYTE_BUF)
            except Exception:
                print(f"  WARNING: Cannot read {path}, skipping.")


def _has_chinese(word: str) -> bool:
    return _CHINESE_RE.search(word) is not None


def _warn_if_low_disk(path: str, needed_bytes: int) -> None:
    try:
        free = shutil.disk_usage(path).free
    except OSError:
        return
    if free < needed_bytes:
        print(f"  WARNING: low disk space on {path}: "
              f"{free / 1e9:.1f} GB free, "
              f"~{needed_bytes / 1e9:.1f} GB may be needed")


# ── Merge sorted word-count files ────────────────────────────────

def _merge_sorted_word_counts(input_path: str, output_path: str,
                              use_pos: bool = True,
                              min_freq: int = 1) -> int:
    count = 0
    with open(input_path, "r", encoding="utf-8", errors="replace") as fin, \
         open(output_path, "w", encoding="utf-8") as fout:
        prev_word = None
        total_freq = 0
        pos_counts: dict[str, int] = {}

        def flush() -> None:
            nonlocal count
            if total_freq < min_freq or not _has_chinese(prev_word):
                return
            if not use_pos:
                fout.write(f"{prev_word}\t{total_freq}\n")
            else:
                best_pos = (max(pos_counts, key=pos_counts.get)
                            if pos_counts else "?")
                fout.write(f"{prev_word}\t{best_pos}\t{total_freq}\n")
            count += 1

        for line in fin:
            line = line.rstrip("\n\r")
            if not line:
                continue
            parts = line.split("\t")
            word = parts[0]
            if not use_pos:
                if len(parts) < 2:
                    continue
                try:
                    freq = int(parts[1])
                except ValueError:
                    continue
                if word == prev_word:
                    total_freq += freq
                else:
                    if prev_word is not None:
                        flush()
                    prev_word = word
                    total_freq = freq
            else:
                if len(parts) < 3:
                    continue
                try:
                    cnt = int(parts[2])
                except ValueError:
                    continue
                pos = parts[1]
                if word == prev_word:
                    total_freq += cnt
                    pos_counts[pos] = pos_counts.get(pos, 0) + cnt
                else:
                    if prev_word is not None:
                        flush()
                    prev_word = word
                    total_freq = cnt
                    pos_counts = {pos: cnt}
        if prev_word is not None:
            flush()
    return count


# ── Main pipeline ────────────────────────────────────────────────

def run_pipeline(
    input_path: str,
    output_path: str | None = None,
    mem_mb: int = DEFAULT_MEM_MB,
    workers: int = WORKERS,
    min_freq: int = MIN_FREQ,
    use_pos: bool = False,
    strip_html: bool = False,
    user_dict: str | None = None,
    pre_seg: bool = False,
    force: bool = False,
    temp_dir: str | None = None,
    worker_timeout: int = WORKER_TIMEOUT_S,
) -> str:
    if user_dict and not os.path.isfile(user_dict):
        raise FileNotFoundError(f"User dict not found: {user_dict}")
    if pre_seg and strip_html:
        print("  WARNING: --strip-html has no effect in --pre-seg mode, "
              "ignoring.")
        strip_html = False
    txt_files = _collect_files(input_path)
    # Exclude existing wordfreq output so it doesn't feed back in
    if os.path.isdir(input_path):
        txt_files = [f for f in txt_files
                     if "wordfreq" not in os.path.basename(f)]
    # A custom -o inside the input directory must not be re-ingested on rerun
    if output_path is not None and os.path.isdir(input_path):
        out_real = os.path.realpath(output_path)
        txt_files = [f for f in txt_files
                     if os.path.realpath(f) != out_real]
    total_size = sum(os.path.getsize(fp) for fp in txt_files)
    print(f"Found {len(txt_files)} text file(s) "
          f"({total_size / 1e9:.1f} GB)")

    if output_path is None:
        output_path = _make_output_path(input_path,
                                         OUTPUT_FILE_SUFFIX_POS if use_pos else None)
    if os.path.exists(output_path) and not force:
        print(f"  Output exists: {output_path}. Use --force to overwrite.")
        return output_path

    if temp_dir:
        os.makedirs(temp_dir, exist_ok=True)
    _warn_if_low_disk(temp_dir or tempfile.gettempdir(), total_size * 2)

    tmpdir = tempfile.mkdtemp(prefix="dict_seg_", dir=temp_dir)
    chunk_tmp_dir = os.path.join(tmpdir, "chunks")
    os.makedirs(chunk_tmp_dir, exist_ok=True)
    merged_path = os.path.join(tmpdir, "merged.txt")

    try:
        # ── Stage 1: Segment and count ───────────────────────────
        huge_files = [f for f in txt_files if _is_single_line_file(f)]
        normal_files = [f for f in txt_files if f not in huge_files]

        if huge_files:
            for idx, hf in enumerate(huge_files):
                split_dir = os.path.join(tmpdir, "split", f"{idx:04d}")
                os.makedirs(split_dir, exist_ok=True)
                print(f"  Splitting: {os.path.basename(hf)} "
                      f"({os.path.getsize(hf) / 1e9:.1f} GB) into 500MB chunks...")
                chunks = _split_file_to_dir(hf, split_dir)
                normal_files.extend(chunks)
                print(f"    -> {len(chunks)} chunk files")

        tmp_paths: list[str] = []
        batch_id = 0

        if normal_files:
            total_chunks = 0
            file_encodings: dict[str, str] = {}
            failed_files: list[str] = []
            for fp in normal_files:
                try:
                    enc = _detect_file_encoding(fp)
                except Exception:
                    print(f"  WARNING: Cannot detect encoding for {fp}, skipping.")
                    failed_files.append(fp)
                    continue
                file_encodings[fp] = enc
                size = os.path.getsize(fp)
                est_lines = max(1, size // 200)
                try:
                    with open(fp, "rb") as sf:
                        head = sf.read(65536)
                except Exception:
                    head = b""
                if head:
                    nl = head.count(b"\n")
                    if nl >= 5:
                        est_lines = max(1, int(size * nl / len(head)))
                total_chunks += (est_lines + CHUNK_LINES - 1) // CHUNK_LINES

            if failed_files:
                normal_files = [f for f in normal_files if f not in failed_files]

            max_pending = max(2, workers * 2)

            ctx = (mp.get_context("spawn") if sys.platform == "darwin"
                   else mp.get_context())
            with ctx.Pool(processes=workers, initializer=_init_worker,
                          initargs=(user_dict,)) as pool:
                pbar = tqdm.tqdm(total=total_chunks, desc="  Segmenting",
                                unit="chunk")
                futures: collections.deque = collections.deque()
                chunks_per_task: collections.deque = collections.deque()
                batch_lines: list[str] = []
                batch_chunks: int = 0
                dispatched_chunks: int = 0

                for fp in normal_files:
                    enc = file_encodings[fp]
                    for chunk in _safe_chunks(fp, CHUNK_LINES, enc):
                        batch_lines.extend(chunk)
                        batch_chunks += 1

                        if batch_chunks >= CHUNKS_PER_BATCH:
                            in_path = os.path.join(
                                chunk_tmp_dir, f"in_{batch_id:06d}.txt")
                            _write_batch_input(batch_lines, in_path)
                            tmp_path = os.path.join(
                                chunk_tmp_dir, f"chunk_{batch_id:06d}.txt")
                            tmp_paths.append(tmp_path)
                            batch_id += 1

                            if len(futures) >= max_pending:
                                try:
                                    futures.popleft().get(
                                        timeout=worker_timeout)
                                except Exception:
                                    pbar.close()
                                    pool.terminate()
                                    raise
                                pbar.update(chunks_per_task.popleft())

                            futures.append(pool.apply_async(
                                _segment_worker,
                                ((in_path, tmp_path, use_pos,
                                  strip_html, pre_seg),),
                            ))
                            chunks_per_task.append(batch_chunks)
                            dispatched_chunks += batch_chunks
                            if dispatched_chunks > pbar.total:
                                pbar.total = dispatched_chunks
                                pbar.refresh()
                            batch_lines = []
                            batch_chunks = 0

                if batch_lines:
                    in_path = os.path.join(
                        chunk_tmp_dir, f"in_{batch_id:06d}.txt")
                    _write_batch_input(batch_lines, in_path)
                    tmp_path = os.path.join(
                        chunk_tmp_dir, f"chunk_{batch_id:06d}.txt")
                    tmp_paths.append(tmp_path)
                    batch_id += 1
                    futures.append(pool.apply_async(
                        _segment_worker,
                        ((in_path, tmp_path, use_pos, strip_html,
                          pre_seg),),
                    ))
                    chunks_per_task.append(batch_chunks)
                    dispatched_chunks += batch_chunks
                    if dispatched_chunks > pbar.total:
                        pbar.total = dispatched_chunks
                        pbar.refresh()

                for fut, n in zip(futures, chunks_per_task):
                    try:
                        fut.get(timeout=worker_timeout)
                    except Exception:
                        pbar.close()
                        pool.terminate()
                        raise
                    pbar.update(n)
                pbar.close()

        # ── Stage 2: Concat + sort + merge ───────────────────────
        if not tmp_paths:
            print("  No content to process.")
            open(output_path, "w", encoding="utf-8").close()
            return output_path

        merged_unsorted = os.path.join(tmpdir, "merged_unsorted.txt")
        print(f"  Concatenating {len(tmp_paths)} chunk files...")
        _concat_temp_files(tmp_paths, merged_unsorted)

        total_intermediate = 0
        if os.path.exists(merged_unsorted):
            total_intermediate = os.path.getsize(merged_unsorted)
        print(f"  Intermediate data: {total_intermediate / 1e9:.2f} GB")

        print(f"  Sorting by word (mem={mem_mb}M, workers={workers})...")
        sort_env = {**os.environ, "LC_ALL": "C", "TMPDIR": tmpdir}
        p = subprocess.Popen(
            _make_sort_cmd(mem_mb, workers,
                           "-t", "\t", "-k1,1",
                           "-o", merged_path, merged_unsorted),
            stderr=subprocess.PIPE, text=True, env=sort_env)
        _running_sorts.append(p)

        t = threading.Thread(
            target=_monitor_sort_progress,
            args=(p, merged_path, merged_unsorted, "Sorting"),
            daemon=True)
        t.start()

        _, stderr = p.communicate()
        t.join(timeout=1)
        if p.returncode != 0:
            raise RuntimeError(f"Sort failed: {stderr}")

        try:
            os.remove(merged_unsorted)
        except OSError:
            pass

        print(f"  Merging same-word counts "
              f"(Chinese-only, min_freq >= {min_freq})...")
        merged_unsorted2 = os.path.join(tmpdir, "merged_unsorted2.txt")
        word_count = _merge_sorted_word_counts(merged_path, merged_unsorted2,
                                               use_pos, min_freq)
        print(f"  Unique words after merge: {word_count}")

        _sort_by_freq_final(merged_unsorted2, output_path, use_pos,
                            mem_mb, workers, tmpdir)

        print(f"Done: {output_path}")
        return output_path

    finally:
        _kill_running_sorts()
        shutil.rmtree(tmpdir, ignore_errors=True)


# ── Wordfreq merge ───────────────────────────────────────────────

def merge_wordfreq_files(
    input_path: str,
    output_path: str | None = None,
    mem_mb: int = DEFAULT_MEM_MB,
    workers: int = WORKERS,
    min_freq: int = MIN_FREQ,
    use_pos: bool = False,
    force: bool = False,
    temp_dir: str | None = None,
) -> str:
    """Merge multiple _wordfreq.txt files from a directory into one.

    Collects all files containing 'wordfreq' in the name (excluding
    'merged*') from input_path, then concatenates, sorts, merges
    same-word counts, filters, and outputs one combined frequency file.
    """
    if os.path.exists(input_path) and not os.path.isdir(input_path):
        raise NotADirectoryError(f"Input must be a directory: {input_path}")
    txt_files = _collect_files(input_path, extensions=None)
    txt_files = [f for f in txt_files
                 if "wordfreq" in os.path.basename(f)
                 and "merged" not in os.path.basename(f)]
    # A custom -o containing 'wordfreq' would otherwise be merged into itself
    if output_path is not None:
        out_real = os.path.realpath(output_path)
        txt_files = [f for f in txt_files
                     if os.path.realpath(f) != out_real]
    if not txt_files:
        print("  No wordfreq files found.")
        return output_path or ""

    total_size = sum(os.path.getsize(fp) for fp in txt_files)
    print(f"Found {len(txt_files)} wordfreq file(s) "
          f"({total_size / 1e9:.2f} GB)")

    if output_path is None:
        today = date.today().strftime("%Y%m%d")
        suf = OUTPUT_FILE_SUFFIX_POS if use_pos else OUTPUT_FILE_SUFFIX
        output_path = os.path.join(input_path, f"merged_{today}_{suf}")

    if os.path.exists(output_path) and not force:
        print(f"  Output exists: {output_path}. Use --force to overwrite.")
        return output_path

    if temp_dir:
        os.makedirs(temp_dir, exist_ok=True)
    _warn_if_low_disk(temp_dir or tempfile.gettempdir(), total_size * 2)

    tmpdir = tempfile.mkdtemp(prefix="dict_seg_merge_", dir=temp_dir)
    merged_path = os.path.join(tmpdir, "merged.txt")

    try:
        merged_unsorted = os.path.join(tmpdir, "merged_unsorted.txt")
        print(f"  Concatenating {len(txt_files)} wordfreq files...")
        _concat_wordfreq_files(txt_files, merged_unsorted)

        sort_env = {**os.environ, "LC_ALL": "C", "TMPDIR": tmpdir}
        p = subprocess.Popen(
            _make_sort_cmd(mem_mb, workers,
                           "-t", "\t", "-k1,1",
                           "-o", merged_path, merged_unsorted),
            stderr=subprocess.PIPE, text=True, env=sort_env)
        _running_sorts.append(p)

        mt = threading.Thread(
            target=_monitor_sort_progress,
            args=(p, merged_path, merged_unsorted, "Sorting"),
            daemon=True)
        mt.start()

        _, stderr = p.communicate()
        mt.join(timeout=1)
        if p.returncode != 0:
            raise RuntimeError(f"Sort failed: {stderr}")

        try:
            os.remove(merged_unsorted)
        except OSError:
            pass

        print(f"  Merging same-word counts "
              f"(Chinese-only, min_freq >= {min_freq})...")
        merged_unsorted2 = os.path.join(tmpdir, "merged_unsorted2.txt")
        word_count = _merge_sorted_word_counts(merged_path, merged_unsorted2,
                                               use_pos, min_freq)
        print(f"  Unique words after merge: {word_count}")

        _sort_by_freq_final(merged_unsorted2, output_path, use_pos,
                            mem_mb, workers, tmpdir)

        print(f"Done: {output_path}")
        return output_path

    finally:
        _kill_running_sorts()
        shutil.rmtree(tmpdir, ignore_errors=True)
