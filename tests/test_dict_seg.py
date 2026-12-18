"""Tests for dict_seg — batch Chinese word segmentation + word frequency counting."""

import collections
import io
import os
import subprocess
import sys
import tempfile

import pytest
from click.testing import CliRunner

from dict_seg.config import (
    TEXT_EXTENSIONS, MIN_FREQ, CHUNK_LINES, CHUNKS_PER_BATCH, WORKERS,
    OUTPUT_FILE_SUFFIX, OUTPUT_FILE_SUFFIX_POS,
)
from dict_seg.segment import _is_garbage, cut_and_count, cut_and_count_pos
from dict_seg.segment import cut_and_count_text, cut_and_count_text_pos
from dict_seg.segment import count_presegmented, count_presegmented_text
from dict_seg.segment import count_presegmented_pos, count_presegmented_text_pos
from dict_seg.pipeline import (
    _collect_files,
    _make_output_path,
    _detect_file_encoding,
    _is_single_line_file,
    _merge_sorted_word_counts,
    _has_chinese,
    _write_counter_to_file,
    _make_sort_cmd,
    _sort_by_freq_final,
    _read_chunks_by_lines,
    _split_file_to_dir,
    _segment_worker,
    _write_batch_input,
)
from dict_seg.__main__ import main, merge


# ── segment.py tests ──────────────────────────────────────────────

class TestIsGarbage:
    def test_pure_digits_long(self):
        assert _is_garbage("12345")               # 5 digits
        assert _is_garbage("35190107271")          # 11 digits

    def test_pure_digits_short(self):
        assert not _is_garbage("1234")             # 4 digits
        assert not _is_garbage("1")

    def test_mixed_digits(self):
        assert not _is_garbage("abc12345")         # not pure digits
        assert not _is_garbage("T恤12345")

    def test_pure_ascii_long(self):
        assert _is_garbage("abcdefghijkl")           # 12 chars
        assert _is_garbage("T1Z0eVXy8iXXXXXXXX")     # mixed alnum 19

    def test_pure_ascii_short(self):
        assert not _is_garbage("abc")               # 3 chars
        assert not _is_garbage("item_url")          # 8 chars

    def test_chinese(self):
        assert not _is_garbage("品牌")
        assert not _is_garbage("T恤")
        assert not _is_garbage("4S店")


class TestCutAndCount:
    def test_basic(self):
        counter = cut_and_count(["我来到北京清华大学"])
        assert counter["来到"] >= 1
        assert counter["北京"] >= 1
        assert counter["清华大学"] >= 1

    def test_empty_lines(self):
        counter = cut_and_count([""])
        assert len(counter) == 0

    def test_garbage_filtered(self):
        counter = cut_and_count(["item_id 35190107271 T1Z0eVXy8iXXXXXXXX"])
        assert "35190107271" not in counter
        assert "T1Z0eVXy8iXXXXXXXX" not in counter
        # jieba splits "item_id" into "item" / "_" / "id"
        assert "item" in counter or "id" in counter

    def test_chinese_kept(self):
        counter = cut_and_count(["品牌 颜色 材质"])
        assert "品牌" in counter
        assert "颜色" in counter
        assert "材质" in counter


class TestCutAndCountText:
    def test_single_string(self):
        counter = cut_and_count_text("我来到北京清华大学")
        assert counter["来到"] >= 1
        assert counter["北京"] >= 1

    def test_with_html_strip(self):
        counter = cut_and_count_text("<p>你好世界</p><script>var x=1;</script>", strip_html=True)
        assert "你好世界" in counter or "你好" in counter
        assert "var" not in counter


class TestPosCutAndCount:
    def test_pos_mode(self):
        counter = cut_and_count_pos(["我来到北京清华大学"])
        keys = list(counter.keys())
        assert len(keys) > 0
        assert isinstance(keys[0], tuple)
        assert len(keys[0]) == 2  # (word, pos)


class TestCutAndCountTextPos:
    def test_single_string_pos(self):
        counter = cut_and_count_text_pos("我来到北京清华大学")
        keys = list(counter.keys())
        assert len(keys) > 0
        assert all(isinstance(k, tuple) and len(k) == 2 for k in keys)


class TestCountPresegmented:
    def test_basic(self):
        counter = count_presegmented(["品牌\t颜色\t材质\t"])
        assert counter["品牌"] == 1
        assert counter["颜色"] == 1
        assert counter["材质"] == 1

    def test_strips_whitespace(self):
        counter = count_presegmented([" 品牌 \t 颜色 "])
        assert counter["品牌"] == 1
        assert counter["颜色"] == 1

    def test_garbage_filtered(self):
        counter = count_presegmented(["item_id\t35190107271\tT1Z0eVXy8iXXXXXXXX\t品牌"])
        assert "35190107271" not in counter
        assert "T1Z0eVXy8iXXXXXXXX" not in counter
        assert "品牌" in counter

    def test_empty_tokens_skipped(self):
        counter = count_presegmented(["\t\t品牌\t\t"])
        assert len(counter) == 1
        assert counter["品牌"] == 1

    def test_multiple_lines(self):
        counter = count_presegmented(["品牌\t颜色", "品牌\t材质"])
        assert counter["品牌"] == 2
        assert counter["颜色"] == 1
        assert counter["材质"] == 1


class TestCountPresegmentedPos:
    def test_known_word_gets_pos(self):
        counter = count_presegmented_pos(["品牌\t颜色\t材质"])
        assert len(counter) > 0
        for (w, pos), _ in counter.items():
            assert isinstance(w, str)
            assert isinstance(pos, str)

    def test_unknown_word_gets_x(self):
        counter = count_presegmented_pos(["abcd1234xyz"])
        assert len(counter) > 0
        key = list(counter.keys())[0]
        assert key[0] == "abcd1234xyz"
        assert key[1] == "x"

    def test_garbage_filtered(self):
        counter = count_presegmented_pos(["35190107271\tT1Z0eVXy8iXXXXXXXX\t品牌\t颜色"])
        keys = {k[0] for k in counter.keys()}
        assert "35190107271" not in keys
        assert "T1Z0eVXy8iXXXXXXXX" not in keys
        assert "品牌" in keys or "颜色" in keys

    def test_counter_keys_are_tuples(self):
        counter = count_presegmented_pos(["测试\t品牌"])
        for k in counter.keys():
            assert isinstance(k, tuple)
            assert len(k) == 2


class TestCountPresegmentedText:
    def test_basic(self):
        counter = count_presegmented_text("品牌\t颜色\t品牌")
        assert counter["品牌"] == 2
        assert counter["颜色"] == 1

    def test_garbage_filtered(self):
        counter = count_presegmented_text("35190107271\t品牌")
        assert "35190107271" not in counter
        assert counter["品牌"] == 1

    def test_multiline_text_splits_lines(self):
        counter = count_presegmented_text("品牌\t颜色\n材质\t品牌")
        assert counter == {"品牌": 2, "颜色": 1, "材质": 1}


class TestCountPresegmentedTextPos:
    def test_basic(self):
        counter = count_presegmented_text_pos("品牌\t颜色")
        words = {k[0] for k in counter.keys()}
        assert "品牌" in words

    def test_unknown_word_gets_x(self):
        counter = count_presegmented_text_pos("abcd1234xyz")
        key = list(counter.keys())[0]
        assert key[0] == "abcd1234xyz"
        assert key[1] == "x"

    def test_multiline_text_splits_lines(self):
        counter = count_presegmented_text_pos("品牌\t颜色\n材质\t品牌")
        brand_total = sum(v for (w, _pos), v in counter.items() if w == "品牌")
        assert brand_total == 2
        assert all("\n" not in key[0] for key in counter)


class TestPublicExports:
    def test_text_helpers_exported(self):
        import dict_seg

        for name in ("cut_and_count_text", "cut_and_count_text_pos"):
            assert name in dict_seg.__all__
            assert callable(getattr(dict_seg, name))


# ── pipeline.py: utility function tests ───────────────────────────

class TestCollectFiles:
    def test_single_file(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello")
        assert _collect_files(str(f)) == [str(f)]

    def test_directory(self, tmp_path):
        (tmp_path / "a.txt").write_text("a")
        (tmp_path / "b.csv").write_text("b")
        (tmp_path / "img.jpg").write_text("jpg")  # not in TEXT_EXTENSIONS
        result = _collect_files(str(tmp_path))
        assert len(result) == 2
        for p in result:
            assert p.endswith(".txt") or p.endswith(".csv")

    def test_nonexistent(self):
        with pytest.raises(FileNotFoundError):
            _collect_files("/nonexistent/path/xyz")

    def test_empty_dir(self, tmp_path):
        d = tmp_path / "empty"
        d.mkdir()
        assert _collect_files(str(d)) == []


class TestHasChinese:
    def test_pure_chinese(self):
        assert _has_chinese("品牌")
        assert _has_chinese("清华大学")

    def test_mixed(self):
        assert _has_chinese("T恤")
        assert _has_chinese("4S店")
        assert _has_chinese("PH值")

    def test_no_chinese(self):
        assert not _has_chinese("abc")
        assert not _has_chinese("123")
        assert not _has_chinese("item_id")


class TestMakeOutputPath:
    def test_file_input(self, tmp_path):
        f = tmp_path / "corpus.txt"
        f.write_text("dummy")
        path = _make_output_path(str(f))
        assert "corpus_" in path
        assert path.endswith("wordfreq.txt")

    def test_directory_input(self):
        path = _make_output_path("/data/mydir/")
        assert "mydir_" in path
        assert path.endswith("wordfreq.txt")


class TestDetectEncoding:
    def test_utf8_clean(self, tmp_path):
        f = tmp_path / "utf8.txt"
        f.write_text("你好世界", encoding="utf-8")
        assert _detect_file_encoding(str(f)) == "utf-8"

    def test_utf8_bom(self, tmp_path):
        f = tmp_path / "bom.txt"
        f.write_bytes(b'\xef\xbb\xbf' + "你好".encode("utf-8"))
        assert _detect_file_encoding(str(f)) == "utf-8-sig"
        with open(str(f), encoding="utf-8-sig") as fh:
            assert fh.read() == "你好"

    def test_gbk_fallback(self, tmp_path):
        # GBK bytes: utf-8 fails, gb18030/gbk candidate wins by CJK ratio
        f = tmp_path / "gbk.txt"
        f.write_bytes("品牌颜色材质测试文本\n".encode("gbk") * 50)
        enc = _detect_file_encoding(str(f))
        assert enc in ("gb18030", "gbk")
        with open(str(f), encoding=enc) as fh:
            assert "品牌" in fh.read()

    def test_big5_fallback(self, tmp_path):
        # 纯 Big5：UTF-8 解码替换率高，不能仅凭偶发 CJK 误判为 utf-8
        f = tmp_path / "big5.txt"
        f.write_bytes("繁體中文測試：這是一個用於檢測編碼的範例文件。"
                      .encode("big5") * 20)
        enc = _detect_file_encoding(str(f))
        assert enc in ("big5", "cp950")
        with open(str(f), encoding=enc) as fh:
            assert "繁體中文" in fh.read()

    def test_utf8_with_single_bad_byte(self, tmp_path):
        # 合法 UTF-8 少量坏字节仍应判 utf-8（不能误伤既有容错）
        f = tmp_path / "utf8-bad.txt"
        f.write_bytes("你好世界，这是一个正常的中文测试文本。".encode("utf-8")
                      + bytes([0xFF]))
        assert _detect_file_encoding(str(f)) == "utf-8"

    def test_utf8_truncated_at_sample_boundary(self, tmp_path):
        # 64KiB 采样恰好截断“文”的首字节：仍是合法 UTF-8，不能误判 cp037
        f = tmp_path / "utf8-boundary.txt"
        f.write_bytes(b"A" * 65535 + "文\n".encode("utf-8")
                      + "品牌\n".encode("utf-8"))
        assert _detect_file_encoding(str(f)) == "utf-8"


class TestIsSingleLineFile:
    def test_small_file(self, tmp_path):
        f = tmp_path / "small.txt"
        f.write_text("line1\n" * 100)
        assert not _is_single_line_file(str(f))

    def test_file_under_100mb(self, tmp_path):
        # Any file under 100 MB is not single-line
        f = tmp_path / "tiny.txt"
        f.write_text("single line")
        assert not _is_single_line_file(str(f))


class TestMergeSortedWordCounts:
    def test_basic_merge(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("品牌\t3\n颜色\t2\n颜色\t1\n材质\t5\n", encoding="utf-8")
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=False)
        assert count == 3
        result = out.read_text(encoding="utf-8").strip().split("\n")
        lines = {l.split("\t")[0]: int(l.split("\t")[1]) for l in result}
        assert lines["品牌"] == 3
        assert lines["颜色"] == 3  # 2+1
        assert lines["材质"] == 5

    def test_merge_pos(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("品牌\tn\t3\n品牌\tn\t2\n颜色\tn\t5\n", encoding="utf-8")
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=True)
        assert count == 2
        # Output format: word\tpos\tfreq
        result = out.read_text(encoding="utf-8")
        assert "品牌\tn\t5" in result
        assert "颜色\tn\t5" in result

    def test_empty_input(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("", encoding="utf-8")
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=False)
        assert count == 0

    def test_blank_lines_skipped(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("\n\n品牌\t3\n\n颜色\t2\n", encoding="utf-8")
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=False)
        assert count == 2

    def test_malformed_line_skipped(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("品牌\t3\nbadline\n颜色\t2\n", encoding="utf-8")
        # len(parts) guard prevents IndexError; malformed line silently skipped
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=False)
        assert count == 2
        result = out.read_text(encoding="utf-8")
        assert "badline" not in result

    def test_non_integer_freq_skipped(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("品牌\tabc\n颜色\t2\n", encoding="utf-8")
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=False)
        assert count == 1
        result = out.read_text(encoding="utf-8")
        assert "品牌" not in result
        assert "颜色" in result

    def test_non_integer_freq_skipped_pos(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("品牌\tn\txyz\n颜色\tn\t2\n", encoding="utf-8")
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=True)
        assert count == 1
        result = out.read_text(encoding="utf-8")
        assert "品牌" not in result
        assert "颜色\tn\t2" in result

    def test_min_freq_filter(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("品牌\t5\n颜色\t2\n材质\t1\n", encoding="utf-8")
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=False,
                                          min_freq=3)
        assert count == 1
        result = out.read_text(encoding="utf-8")
        assert "品牌" in result
        assert "颜色" not in result
        assert "材质" not in result

    def test_non_chinese_filtered(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("hello\t10\n品牌\t2\n", encoding="utf-8")
        count = _merge_sorted_word_counts(str(inp), str(out), use_pos=False,
                                          min_freq=1)
        assert count == 1
        result = out.read_text(encoding="utf-8")
        assert "hello" not in result
        assert "品牌" in result


class TestWriteCounterToFile:
    def test_no_pos(self, tmp_path):
        counter = collections.Counter({"品牌": 5, "颜色": 3})
        p = tmp_path / "out.txt"
        _write_counter_to_file(counter, str(p), use_pos=False)
        lines = p.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 2
        assert "\t" in lines[0]

    def test_pos_mode(self, tmp_path):
        counter = collections.Counter({("品牌", "n"): 5, ("颜色", "n"): 3})
        p = tmp_path / "out.txt"
        _write_counter_to_file(counter, str(p), use_pos=True)
        lines = p.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 2
        # Intermediate format: word\tpos\tfreq
        assert lines[0].count("\t") == 2
        assert "\t" in lines[0]

    def test_tab_escaping(self, tmp_path):
        counter = collections.Counter({"wo\trd": 1})
        p = tmp_path / "out.txt"
        _write_counter_to_file(counter, str(p), use_pos=False)
        line = p.read_text(encoding="utf-8").strip()
        assert line.count("\t") == 1  # only the separator, word tab replaced
        assert "wo rd" in line


class TestMakeSortCmd:
    def test_gnu_sort(self, monkeypatch):
        # Patch both: _SORT_BIN is resolved at import time from PATH,
        # so a machine with coreutils installed must not affect the test
        monkeypatch.setattr("dict_seg.pipeline._SORT_BIN", "gsort")
        monkeypatch.setattr("dict_seg.pipeline._SORT_IS_GNU", True)
        cmd = _make_sort_cmd(1024, 8, "-k1", "-o", "out", "in")
        assert cmd[0] == "gsort"
        assert "-S" in cmd
        assert "1024M" in cmd
        assert "--parallel=8" in cmd

    def test_bsd_sort(self, monkeypatch):
        monkeypatch.setattr("dict_seg.pipeline._SORT_BIN", "sort")
        monkeypatch.setattr("dict_seg.pipeline._SORT_IS_GNU", False)
        cmd = _make_sort_cmd(1024, 8, "-k1", "-o", "out", "in")
        assert cmd[0] == "sort"
        assert "-S" not in cmd
        assert "--parallel" not in cmd


# ── Integration tests ─────────────────────────────────────────────

class TestEndToEnd:
    def test_small_corpus(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "corpus.txt"
        f.write_text(
            "他来到了网易杭研大厦\n"
            "小明硕士毕业于中国科学院计算所\n"
            "我来到北京清华大学\n"
            "乒乓球拍卖完了\n"
            "中国科学技术大学\n",
            encoding="utf-8",
        )
        out = tmp_path / "out.txt"
        result = run_pipeline(str(f), output_path=str(out), min_freq=1)
        assert result == str(out)
        assert out.exists()
        lines = out.read_text(encoding="utf-8").split("\n")
        assert len(lines) > 5

    def test_min_freq_filter(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "corpus.txt"
        content = "品牌 品牌 品牌\n颜色 颜色\n材质\n"  # 品牌=3, 颜色=2, 材质=1
        f.write_text(content, encoding="utf-8")
        out = tmp_path / "out.txt"
        run_pipeline(str(f), output_path=str(out), min_freq=2)
        lines = out.read_text(encoding="utf-8").split("\n")
        words = {l.split("\t")[0] for l in lines if l.strip()}
        assert "品牌" in words
        assert "颜色" in words
        assert "材质" not in words  # freq=1 < 2

    def test_overwrite_protection(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "corpus.txt"
        # Repeat to pass min_freq=5
        f.write_text("测试文本 测试文本 测试文本 测试文本 测试文本\n", encoding="utf-8")
        out = tmp_path / "out.txt"
        out.write_text("existing", encoding="utf-8")

        # Without force, should return without overwriting
        run_pipeline(str(f), output_path=str(out), workers=1, force=False)
        content1 = out.read_text(encoding="utf-8")
        assert content1 == "existing"  # not overwritten

        # With force, should overwrite
        run_pipeline(str(f), output_path=str(out), workers=1, force=True)
        content2 = out.read_text(encoding="utf-8")
        assert "测试" in content2

    def test_pos_suffix(self, tmp_path):
        from dict_seg.pipeline import run_pipeline
        from dict_seg.config import OUTPUT_FILE_SUFFIX_POS

        f = tmp_path / "corpus.txt"
        f.write_text("测试测试测试测试测试测试\n" * 10, encoding="utf-8")
        out = run_pipeline(str(f), use_pos=True, workers=1, min_freq=1, force=True)
        assert OUTPUT_FILE_SUFFIX_POS in out

    def test_pos_output_format(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "corpus.txt"
        f.write_text("测试测试测试测试测试测试\n" * 10, encoding="utf-8")
        out = run_pipeline(str(f), use_pos=True, workers=1, min_freq=1, force=True)
        lines = open(out, encoding="utf-8").readlines()
        assert len(lines) > 0
        # POS format: word\tpos\tfreq (3 columns)
        cols = lines[0].rstrip("\n").split("\t")
        assert len(cols) == 3

    def test_wordfreq_excluded_from_dir(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        d = tmp_path / "corpus_dir"
        d.mkdir()
        (d / "a.txt").write_text("测试文本\n" * 10, encoding="utf-8")
        (d / "b.txt").write_text("品牌颜色\n" * 10, encoding="utf-8")
        (d / "c_wordfreq.txt").write_text("existing\t100\n", encoding="utf-8")

        out = run_pipeline(str(d), workers=1, min_freq=1, force=True)
        # c_wordfreq.txt should be excluded, only a.txt and b.txt processed
        result = open(out, encoding="utf-8").read()
        assert "existing" not in result

    def test_custom_output_excluded_on_rerun(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        d = tmp_path / "corpus"
        d.mkdir()
        (d / "a.txt").write_text("北京 大学 北京 大学 北京 大学\n",
                                 encoding="utf-8")
        out = d / "custom_out.txt"

        def counts():
            return {w: int(f) for w, f in
                    (line.split("\t") for line in
                     out.read_text(encoding="utf-8").strip().split("\n"))}

        run_pipeline(str(d), output_path=str(out), workers=1, min_freq=1,
                     force=True)
        first = counts()
        run_pipeline(str(d), output_path=str(out), workers=1, min_freq=1,
                     force=True)
        assert counts() == first

    def test_explicit_wordfreq_file_is_processed(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "wordfreq_corpus.txt"
        f.write_text("品牌\t颜色\n品牌\t材质\n", encoding="utf-8")
        out = tmp_path / "out.txt"
        run_pipeline(str(f), output_path=str(out), pre_seg=True, workers=1,
                     min_freq=1, force=True)
        content = out.read_text(encoding="utf-8")
        assert "品牌" in content
        assert "颜色" in content
        assert "材质" in content

    def test_huge_files_same_basename_isolated(self, tmp_path, monkeypatch):
        from dict_seg import pipeline as pl

        d = tmp_path / "corpus"
        (d / "a").mkdir(parents=True)
        (d / "b").mkdir()
        (d / "a" / "part.txt").write_text("甲 甲\n" * 10, encoding="utf-8")
        (d / "b" / "part.txt").write_text("乙 乙\n" * 10, encoding="utf-8")
        monkeypatch.setattr(pl, "_is_single_line_file", lambda p: True)
        out = tmp_path / "out.txt"
        pl.run_pipeline(str(d), output_path=str(out), min_freq=1, force=True,
                        workers=1)
        rows = {w: int(f) for w, f in
                (line.split("\t") for line in
                 out.read_text(encoding="utf-8").strip().split("\n"))}
        assert rows == {"甲": 20, "乙": 20}

    def test_custom_temp_dir(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "corpus.txt"
        f.write_text("测试文本\n" * 10, encoding="utf-8")
        tdir = tmp_path / "mytemp"
        out = tmp_path / "out.txt"
        result = run_pipeline(str(f), output_path=str(out), workers=1,
                              min_freq=1, force=True, temp_dir=str(tdir))
        assert result == str(out)
        assert out.exists()
        # temp working dir cleaned up afterwards
        assert list(tdir.iterdir()) == []

    def test_missing_user_dict_raises(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "corpus.txt"
        f.write_text("测试文本\n", encoding="utf-8")
        with pytest.raises(FileNotFoundError):
            run_pipeline(str(f), user_dict=str(tmp_path / "nope.dict"))

    def test_pre_seg_strip_html_warns(self, tmp_path, capsys):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "tokens.txt"
        f.write_text("品牌\t颜色\n" * 5, encoding="utf-8")
        out = tmp_path / "out.txt"
        run_pipeline(str(f), output_path=str(out), pre_seg=True,
                     strip_html=True, workers=1, min_freq=1, force=True)
        assert "WARNING" in capsys.readouterr().out
        assert "品牌" in out.read_text(encoding="utf-8")

    def test_empty_corpus_no_header(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        d = tmp_path / "empty_dir"
        d.mkdir()
        out = tmp_path / "out.txt"
        run_pipeline(str(d), output_path=str(out), workers=1, force=True)
        # empty output: no header line, consistent with normal output format
        assert out.read_text(encoding="utf-8") == ""

    def test_utf8_bom_input_stripped(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "bom.txt"
        f.write_bytes(b"\xef\xbb\xbf"
                      + "北京\t清华\n北京\t大学\n".encode("utf-8"))
        out = tmp_path / "out.txt"
        run_pipeline(str(f), output_path=str(out), pre_seg=True,
                     min_freq=1, force=True, workers=1)
        data = out.read_bytes()
        assert not data.startswith(b"\xef\xbb\xbf")
        lines = data.decode("utf-8").strip().split("\n")
        rows = [line.split("\t") for line in lines]
        assert all("\ufeff" not in cell for row in rows for cell in row)
        counts = {row[0]: int(row[1]) for row in rows}
        assert counts == {"北京": 2, "清华": 1, "大学": 1}

    def test_multi_batch_backpressure(self, tmp_path, monkeypatch):
        from dict_seg import pipeline as pl

        # Force 1 chunk per batch -> multiple batches, exercises backpressure
        monkeypatch.setattr(pl, "CHUNKS_PER_BATCH", 1)
        f = tmp_path / "corpus.txt"
        f.write_text("品牌 颜色 材质\n" * 12000, encoding="utf-8")
        out = tmp_path / "out.txt"
        result = pl.run_pipeline(str(f), output_path=str(out), workers=1,
                                 min_freq=1, force=True)
        assert result == str(out)
        content = out.read_text(encoding="utf-8")
        assert "品牌" in content
        assert "颜色" in content

    def test_unreadable_file_skipped(self, tmp_path):
        from dict_seg.pipeline import _safe_chunks

        # Non-existent file: generator raises on first next(), wrapper swallows
        chunks = list(_safe_chunks(str(tmp_path / "ghost.txt"), 100))
        assert chunks == []


class TestMergeWordfreq:
    def test_merge_non_pos(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\t5\n颜色\t3\n", encoding="utf-8")
        (d / "b_wordfreq.txt").write_text("品牌\t2\n材质\t4\n", encoding="utf-8")

        out = merge_wordfreq_files(str(d), min_freq=1, force=True)
        result = {}
        for line in open(out, encoding="utf-8"):
            w, f = line.strip().split("\t")
            result[w] = int(f)
        assert result["品牌"] == 7
        assert result["颜色"] == 3
        assert result["材质"] == 4

    def test_merge_pos(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\tn\t5\n颜色\tn\t3\n", encoding="utf-8")
        (d / "b_wordfreq.txt").write_text("品牌\tn\t2\n材质\tn\t4\n", encoding="utf-8")

        out = merge_wordfreq_files(str(d), use_pos=True, min_freq=1, force=True)
        lines = [l.strip().split("\t") for l in open(out, encoding="utf-8")]
        assert len(lines[0]) == 3  # word\tpos\tfreq

    def test_merge_suffix_pos(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files
        from dict_seg.config import OUTPUT_FILE_SUFFIX_POS

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\tn\t5\n", encoding="utf-8")
        (d / "b_wordfreq.txt").write_text("品牌\tn\t2\n", encoding="utf-8")

        out = merge_wordfreq_files(str(d), use_pos=True, min_freq=1, force=True)
        assert OUTPUT_FILE_SUFFIX_POS in out

    def test_merge_e2e_pos(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\tn\t5\n颜色\tn\t3\n", encoding="utf-8")
        (d / "b_wordfreq.txt").write_text("品牌\tn\t2\n材质\tn\t4\n", encoding="utf-8")

        out = merge_wordfreq_files(str(d), use_pos=True, min_freq=1, force=True)
        assert os.path.exists(out)
        for line in open(out, encoding="utf-8"):
            cols = line.strip().split("\t")
            assert len(cols) == 3  # word\tpos\tfreq

    def test_merge_no_overwrite(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\t5\n", encoding="utf-8")
        (d / "b_wordfreq.txt").write_text("颜色\t3\n", encoding="utf-8")
        existing = d / "merged_wordfreq.txt"
        existing.write_text("preserve", encoding="utf-8")

        merge_wordfreq_files(str(d), output_path=str(existing), force=False)
        assert existing.read_text(encoding="utf-8") == "preserve"

    def test_merge_force_overwrite(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\t5\n", encoding="utf-8")
        (d / "b_wordfreq.txt").write_text("颜色\t3\n", encoding="utf-8")
        out = d / "merged_wordfreq.txt"
        out.write_text("existing", encoding="utf-8")

        merge_wordfreq_files(str(d), output_path=str(out), force=True)
        content = out.read_text(encoding="utf-8")
        assert "品牌" in content
        assert "existing" not in content

    def test_merge_single_file_full_pipeline(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text(
            "品牌\t5\nhello\t100\n颜色\t1\n", encoding="utf-8")
        out = d / "merged_out.txt"

        merge_wordfreq_files(str(d), output_path=str(out), min_freq=2,
                             force=True)
        content = out.read_text(encoding="utf-8")
        # single file also goes through filter: non-Chinese + min_freq applied
        assert "品牌\t5" in content
        assert "hello" not in content
        assert "颜色" not in content

    def test_merge_no_files(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a.txt").write_text("品牌\t5\n", encoding="utf-8")
        assert merge_wordfreq_files(str(d)) == ""

    def test_merge_gbk_file_no_crash(self, tmp_path):
        # Non-UTF-8 (GBK) wordfreq input is detected and decoded, not mojibake.
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_bytes("品牌\t5\n颜色\t3\n".encode("gbk"))
        out = d / "merged_out.txt"

        result = merge_wordfreq_files(str(d), output_path=str(out),
                                      min_freq=1, force=True)
        assert result == str(out)
        assert out.exists()
        rows = dict(line.split("\t") for line in
                    out.read_text(encoding="utf-8").strip().split("\n"))
        assert rows == {"品牌": "5", "颜色": "3"}

    def test_merge_adds_missing_trailing_newline(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\t5", encoding="utf-8")
        (d / "b_wordfreq.txt").write_text("颜色\t3\n", encoding="utf-8")
        out = d / "merged_out.txt"
        merge_wordfreq_files(str(d), output_path=str(out), min_freq=1,
                             force=True)
        rows = dict(line.split("\t") for line in
                    out.read_text(encoding="utf-8").strip().split("\n"))
        assert rows == {"品牌": "5", "颜色": "3"}

    def test_merge_accepts_non_whitelisted_extension(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.tsv").write_text("品牌\t5\n", encoding="utf-8")
        out = d / "merged_out.tsv"
        merge_wordfreq_files(str(d), output_path=str(out), min_freq=1,
                             force=True)
        assert out.read_text(encoding="utf-8") == "品牌\t5\n"

    def test_merge_bom_input_stripped(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_bytes(
            b"\xef\xbb\xbf" + "北京\t3\n大学\t1\n".encode("utf-8"))
        out = d / "merged_out.txt"
        merge_wordfreq_files(str(d), output_path=str(out),
                             min_freq=1, force=True)
        data = out.read_bytes()
        assert not data.startswith(b"\xef\xbb\xbf")
        rows = [line.split("\t")
                for line in data.decode("utf-8").strip().split("\n")]
        assert {row[0]: int(row[1]) for row in rows} == {"北京": 3, "大学": 1}

    def test_merge_rejects_file_input(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        p = tmp_path / "a_wordfreq.txt"
        p.write_text("品牌\t5\n", encoding="utf-8")
        with pytest.raises(NotADirectoryError):
            merge_wordfreq_files(str(p))

    def test_merge_rerun_excludes_custom_output(self, tmp_path):
        from dict_seg.pipeline import merge_wordfreq_files

        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\t5\n颜色\t3\n",
                                          encoding="utf-8")
        out = d / "custom_wordfreq.txt"
        merge_wordfreq_files(str(d), output_path=str(out), min_freq=1,
                             force=True)
        merge_wordfreq_files(str(d), output_path=str(out), min_freq=1,
                             force=True)
        rows = dict(line.split("\t") for line in
                    out.read_text(encoding="utf-8").strip().split("\n"))
        assert rows == {"品牌": "5", "颜色": "3"}


class TestStripHtmlPosIntegration:
    def test_strip_html_pos(self, tmp_path):
        from dict_seg.pipeline import run_pipeline

        f = tmp_path / "corpus.html"
        f.write_text("<html><body><p>品牌品牌品牌品牌品牌</p><script>var x=1;</script></body></html>\n" * 5,
                     encoding="utf-8")
        out = run_pipeline(str(f), use_pos=True, strip_html=True, workers=1,
                           min_freq=1, force=True)
        content = open(out, encoding="utf-8").read()
        assert "品牌" in content
        assert "var" not in content
        assert "script" not in content


class TestSortByFreqFinal:
    def test_freq_descending(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("品牌\t3\n颜色\t10\n材质\t5\n", encoding="utf-8")
        _sort_by_freq_final(str(inp), str(out), use_pos=False,
                            mem_mb=64, workers=1)
        lines = out.read_text(encoding="utf-8").strip().split("\n")
        freqs = [int(l.split("\t")[1]) for l in lines]
        assert freqs == sorted(freqs, reverse=True)
        assert lines[0].startswith("颜色")

    def test_pos_format(self, tmp_path):
        inp = tmp_path / "input.txt"
        out = tmp_path / "output.txt"
        inp.write_text("品牌\tn\t5\n颜色\tn\t3\n", encoding="utf-8")
        _sort_by_freq_final(str(inp), str(out), use_pos=True,
                            mem_mb=64, workers=1)
        lines = out.read_text(encoding="utf-8").strip().split("\n")
        cols = lines[0].split("\t")
        assert len(cols) == 3

    def test_registers_running_sort(self, monkeypatch):
        import dict_seg.pipeline as pipeline

        class FakeProc:
            returncode = 0

            def communicate(self, timeout=None):
                assert fake in pipeline._running_sorts
                return (b"", b"")

        fake = FakeProc()
        monkeypatch.setattr(pipeline.subprocess, "Popen",
                            lambda *a, **k: fake)
        pipeline._running_sorts.clear()
        try:
            _sort_by_freq_final("in.txt", "out.txt", False, 64, 1)
        finally:
            pipeline._running_sorts.clear()

    def test_sort_failure_raises_runtime_error(self, monkeypatch):
        import dict_seg.pipeline as pipeline

        class FakeProc:
            returncode = 2

            def communicate(self, timeout=None):
                return (b"", b"sort: boom")

        monkeypatch.setattr(pipeline.subprocess, "Popen",
                            lambda *a, **k: FakeProc())
        pipeline._running_sorts.clear()
        try:
            with pytest.raises(RuntimeError, match="Sort failed"):
                _sort_by_freq_final("in.txt", "out.txt", False, 64, 1)
        finally:
            pipeline._running_sorts.clear()

    def test_final_sort_uses_tmp_dir(self, monkeypatch, tmp_path):
        import dict_seg.pipeline as pipeline

        captured = {}

        class FakeProc:
            returncode = 0

            def communicate(self, timeout=None):
                return (b"", b"")

        def fake_popen(*args, **kwargs):
            captured.update(kwargs)
            return FakeProc()

        monkeypatch.setattr(pipeline.subprocess, "Popen", fake_popen)
        pipeline._running_sorts.clear()
        try:
            _sort_by_freq_final("in.txt", "out.txt", False, 64, 1,
                                str(tmp_path))
        finally:
            pipeline._running_sorts.clear()
        assert captured["env"]["TMPDIR"] == str(tmp_path)


class TestSegmentWorker:
    def test_worker_reads_input_file(self, tmp_path):
        in_path = tmp_path / "in_000000.txt"
        out_path = tmp_path / "chunk_000000.txt"
        _write_batch_input(["品牌 颜色 材质\n", "品牌 颜色\n"], str(in_path))
        _segment_worker((str(in_path), str(out_path), False, False, False))
        assert out_path.exists()
        assert not in_path.exists()  # worker cleans up input
        content = out_path.read_text(encoding="utf-8")
        assert "品牌\t2" in content
        assert "颜色\t2" in content

    def test_worker_pre_seg_mode(self, tmp_path):
        in_path = tmp_path / "in_000001.txt"
        out_path = tmp_path / "chunk_000001.txt"
        _write_batch_input(["品牌\t颜色\n"], str(in_path))
        _segment_worker((str(in_path), str(out_path), False, False, True))
        content = out_path.read_text(encoding="utf-8")
        assert "品牌\t1" in content

    def test_write_batch_input_adds_newline(self, tmp_path):
        p = tmp_path / "batch.txt"
        _write_batch_input(["no_newline", "with\n"], str(p))
        assert p.read_text(encoding="utf-8") == "no_newline\nwith\n"


class TestIsSingleLineFileCap:
    def test_large_file_0_newlines_capped(self, monkeypatch):
        def fake_open(path, mode):
            return io.BytesIO(b"x" * (500 * 1024 * 1024))
        monkeypatch.setattr("builtins.open", fake_open)
        monkeypatch.setattr("os.path.getsize", lambda p: 800 * 1024 * 1024)
        assert _is_single_line_file("/fake/large.bin")

    def test_large_file_many_newlines_early(self, monkeypatch):
        data = (b"a" * 1000 + b"\n") * 100
        def fake_open(path, mode):
            return io.BytesIO(data)
        monkeypatch.setattr("builtins.open", fake_open)
        monkeypatch.setattr("os.path.getsize", lambda p: 800 * 1024 * 1024)
        assert not _is_single_line_file("/fake/large.bin")

    def test_long_avg_lines_detected(self, monkeypatch):
        data = b"a" * (700 * 1024) + b"\n" + b"b" * (700 * 1024) + b"\n"
        def fake_open(path, mode):
            return io.BytesIO(data)
        monkeypatch.setattr("builtins.open", fake_open)
        monkeypatch.setattr("os.path.getsize", lambda p: 800 * 1024 * 1024)
        assert _is_single_line_file("/fake/longlines.bin")


class TestReadChunksByLines:
    def test_normal_lines(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("a\nb\nc\nd\ne\nf\n", encoding="utf-8")
        chunks = list(_read_chunks_by_lines(str(f), n=3))
        assert len(chunks) == 2
        assert len(chunks[0]) == 3
        assert len(chunks[1]) == 3

    def test_long_line_split(self, tmp_path):
        f = tmp_path / "test.txt"
        big_line = "x" * 300_000 + "\n"
        f.write_text(big_line, encoding="utf-8")
        chunks = list(_read_chunks_by_lines(str(f), n=5000))
        assert len(chunks) == 1
        assert len(chunks[0]) == 2
        assert len(chunks[0][0]) <= 200_000

    def test_char_limit_triggers_yield(self, tmp_path):
        f = tmp_path / "test.txt"
        lines = [f"line{i:04d}\n" for i in range(5000)]
        f.write_text("".join(lines), encoding="utf-8")
        chunks = list(_read_chunks_by_lines(str(f), n=5000))
        assert len(chunks) >= 1


class TestSplitFileToDir:
    def test_split_normal_file(self, tmp_path):
        f = tmp_path / "big.txt"
        content = "hello world\n" * 100_000
        f.write_text(content, encoding="utf-8")
        out_dir = tmp_path / "split"
        out_dir.mkdir()
        paths = _split_file_to_dir(str(f), str(out_dir), approx_bytes=500_000)
        assert len(paths) >= 2
        total = sum(os.path.getsize(p) for p in paths)
        assert total > 0

    def test_split_encoding_handling(self, tmp_path):
        f = tmp_path / "big.txt"
        content = "你好世界\n" * 50_000
        f.write_text(content, encoding="utf-8")
        out_dir = tmp_path / "split"
        out_dir.mkdir()
        paths = _split_file_to_dir(str(f), str(out_dir), approx_bytes=500_000)
        assert len(paths) >= 1
        for p in paths:
            text = open(p, encoding="utf-8").read()
            assert "你好" in text


class TestCLI:
    def test_version(self):
        from dict_seg import __version__
        runner = CliRunner()
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    def test_merge_version(self):
        from dict_seg import __version__
        runner = CliRunner()
        result = runner.invoke(merge, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    def test_merge_cli_dir(self, tmp_path):
        d = tmp_path / "freqs"
        d.mkdir()
        (d / "a_wordfreq.txt").write_text("品牌\t5\n", encoding="utf-8")
        out = tmp_path / "merged_out.txt"
        runner = CliRunner()
        result = runner.invoke(merge, [
            str(d), "-o", str(out), "--min-freq", "1", "--force",
        ])
        assert result.exit_code == 0
        assert "品牌" in out.read_text(encoding="utf-8")

    def test_merge_cli_rejects_file_input(self, tmp_path):
        p = tmp_path / "a_wordfreq.txt"
        p.write_text("品牌\t5\n", encoding="utf-8")
        runner = CliRunner()
        result = runner.invoke(merge, [str(p)])
        assert result.exit_code == 2

    def test_cli_rejects_nonpositive_workers(self, tmp_path):
        p = tmp_path / "corpus.txt"
        p.write_text("测试\n", encoding="utf-8")
        runner = CliRunner()
        result = runner.invoke(main, [str(p), "--workers", "0"])
        assert result.exit_code == 2
        assert "--workers" in result.output

    def test_python_m_entry(self):
        import dict_seg
        result = subprocess.run(
            [sys.executable, "-m", "dict_seg", "--version"],
            capture_output=True, text=True, timeout=120,
        )
        assert result.returncode == 0
        assert dict_seg.__version__ in result.stdout

    def test_user_dict(self, tmp_path):
        corpus = tmp_path / "corpus.txt"
        corpus.write_text("自然语言处理很有趣\n" * 50, encoding="utf-8")
        user_dict = tmp_path / "user_dict.txt"
        user_dict.write_text("自然语言处理 100\n", encoding="utf-8")
        out = tmp_path / "out.txt"
        runner = CliRunner()
        result = runner.invoke(main, [
            str(corpus), "-o", str(out), "-w", "1", "--min-freq", "1",
            "--user-dict", str(user_dict), "--force",
        ])
        assert result.exit_code == 0
        content = out.read_text(encoding="utf-8")
        assert "自然语言处理" in content

    def test_user_dict_pos(self, tmp_path):
        corpus = tmp_path / "corpus.txt"
        corpus.write_text("自然语言处理很有趣\n" * 50, encoding="utf-8")
        user_dict = tmp_path / "user_dict.txt"
        user_dict.write_text("自然语言处理 100\n", encoding="utf-8")
        out = tmp_path / "out.txt"
        runner = CliRunner()
        result = runner.invoke(main, [
            str(corpus), "-o", str(out), "-w", "1", "--min-freq", "1",
            "--user-dict", str(user_dict), "--pos", "--force",
        ])
        assert result.exit_code == 0
        content = out.read_text(encoding="utf-8")
        assert "自然语言处理" in content
