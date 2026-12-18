import click

from . import __version__
from .config import DEFAULT_MEM_MB, WORKERS, MIN_FREQ, WORKER_TIMEOUT_S
from .pipeline import run_pipeline, merge_wordfreq_files


@click.command(context_settings={"show_default": True})
@click.argument("input_path", type=click.Path(exists=True, readable=True))
@click.option("--output", "-o", default=None,
              help="Output file path (auto-generated if omitted).")
@click.option("--mem", "-m", default=DEFAULT_MEM_MB,
              type=click.IntRange(min=1),
              help="Memory budget in MB for external sort.")
@click.option("--workers", "-w", default=WORKERS,
              type=click.IntRange(min=1),
              help="Number of worker processes.")
@click.option("--min-freq", default=MIN_FREQ,
              type=click.IntRange(min=0),
              help="Minimum frequency threshold for output.")
@click.option("--pos", is_flag=True, default=False,
              help="Enable POS tagging (output word\\tpos\\tfreq).")
@click.option("--strip-html", is_flag=True, default=False,
              help="Strip HTML tags with BeautifulSoup before segmentation.")
@click.option("--user-dict", default=None,
              help="Path to custom jieba dictionary file.")
@click.option("--force", is_flag=True, default=False,
              help="Overwrite output file if it already exists.")
@click.option("--pre-seg", is_flag=True, default=False,
              help="Input is already pre-segmented (tab-separated tokens).")
@click.option("--temp-dir", default=None,
              help="Directory for temporary intermediate files "
                   "(default: system temp).")
@click.option("--worker-timeout", default=WORKER_TIMEOUT_S,
              type=click.IntRange(min=1),
              help="Per-batch worker timeout in seconds.")
@click.version_option(version=__version__, prog_name="dict-seg")
def main(
    input_path: str,
    output: str | None,
    mem: int,
    workers: int,
    min_freq: int,
    pos: bool,
    strip_html: bool,
    user_dict: str | None,
    pre_seg: bool,
    temp_dir: str | None,
    worker_timeout: int,
    force: bool,
) -> None:
    """Batch Chinese word segmentation with jieba and word frequency counting.

    INPUT_PATH can be a .txt file or a directory containing text files.

    Output format (tab-separated, sorted by frequency descending):

    \b
    Default: word    freq
    --pos:    word    pos    freq
    """
    run_pipeline(
        input_path=input_path,
        output_path=output,
        mem_mb=mem,
        workers=workers,
        min_freq=min_freq,
        use_pos=pos,
        strip_html=strip_html,
        user_dict=user_dict,
        pre_seg=pre_seg,
        force=force,
        temp_dir=temp_dir,
        worker_timeout=worker_timeout,
    )


@click.command(context_settings={"show_default": True})
@click.argument("input_path",
                type=click.Path(exists=True, file_okay=False, readable=True))
@click.option("--output", "-o", default=None,
              help="Output file path (auto-generated if omitted).")
@click.option("--mem", "-m", default=DEFAULT_MEM_MB,
              type=click.IntRange(min=1),
              help="Memory budget in MB for external sort.")
@click.option("--workers", "-w", default=WORKERS,
              type=click.IntRange(min=1),
              help="Number of worker processes.")
@click.option("--min-freq", default=MIN_FREQ,
              type=click.IntRange(min=0),
              help="Minimum frequency threshold for output.")
@click.option("--pos", is_flag=True, default=False,
              help="Input files have POS column (word\\tpos\\tfreq).")
@click.option("--force", is_flag=True, default=False,
              help="Overwrite output file if it already exists.")
@click.option("--temp-dir", default=None,
              help="Directory for temporary intermediate files "
                   "(default: system temp).")
@click.version_option(version=__version__, prog_name="dict-seg-merge")
def merge(
    input_path: str,
    output: str | None,
    mem: int,
    workers: int,
    min_freq: int,
    pos: bool,
    force: bool,
    temp_dir: str | None,
) -> None:
    """Merge multiple _wordfreq.txt files from a directory into one.

    Collects all files containing 'wordfreq' in the name from INPUT_PATH,
    concatenates, sorts, merges same-word counts, filters, and outputs
    a single combined frequency file.
    """
    merge_wordfreq_files(
        input_path=input_path,
        output_path=output,
        mem_mb=mem,
        workers=workers,
        min_freq=min_freq,
        use_pos=pos,
        force=force,
        temp_dir=temp_dir,
    )


if __name__ == "__main__":
    main()
