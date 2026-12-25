import os
import sys
from collections import defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from itertools import islice
from threading import RLock

from ...utils import add_metric
from ..archive import ARCHIVE_EXTS
from ..parser import TermNode, parse_query_expression
from ..walk import walk
from .search import (
    search_archive_content,
    search_content,
    search_file_and_dir,
    search_paths_inside_archive,
    search_stdin,
)


def should_skip(config, is_dir: bool, file_ext: str, p_size: int | None) -> bool:
    """
    Check whether the file/directory should be skipped based on various filters.
    Returns True if the path should be skipped.
    """
    return (
        (config.ext and file_ext not in config.ext)
        or (config.exclude_ext and file_ext in config.exclude_ext)
        or (config.size and (is_dir or not any(  # .stat().st_size doesn't give actual size of dir.
                                                 # To measure the actual size,
                                                 # total size of all files inside it must be calculated,
                                                 # which is time-consuming
            minimum <= p_size <= maximum
            for minimum, maximum in config.size
        )))
    )


def process_candidate(item, config, pattern, binary_pattern,
                      matches, metrics, result_queue, result_lock):
    p, metric_only = item

    # Dir metrics must be added before should_skip,
    # as it can influence these metrics
    if config.stats and p.is_dir:
        add_metric(
            metrics,
            result_queue,
            'directories_scanned',
            p.string,
            result_lock
        )

    if metric_only:
        return

    p_size = None

    needs_size = (
        p.is_file and (
            config.size
            or (config.content and not p.is_symlink)
            or 'size' in config.sortby
            or 'size' in config.details
        )
    )

    try:
        p_ext = p.suffix
        if needs_size:
            p_size = p.size
    except OSError:
        return

    if should_skip(config, p.is_dir, p_ext, p_size):
        return

    if config.stats:
        if (config.file or config.content) and p.is_file:
            add_metric(
                metrics,
                result_queue,
                'files_scanned',
                p.string,
                result_lock
            )

        if config.archive and p_ext in ARCHIVE_EXTS:
            add_metric(
                metrics,
                result_queue,
                'archives_scanned',
                (p.string,),
                result_lock
            )

    # Search for files and directories.
    if config.file or config.directory:
        search_file_and_dir(
            config,
            matches,
            pattern,
            p,
            result_queue,
            result_lock
        )

        # Search for files and directories name inside archive files.
        if config.archive and p.suffix in ARCHIVE_EXTS[:-3]:
            if 'accessed' in config.sortby or 'accessed' in config.details:
                try:
                    # Just to save accessed time before reading file.
                    # Depending on file system settings,
                    # reading a file may change st_atime_ns.
                    p.accessed  # noqa: B018
                except OSError:
                    return

            search_paths_inside_archive(
                p,
                config,
                pattern,
                metrics,
                result_queue,
                result_lock,
                matches
            )

    # Search for content inside files.
    # Avoid empty files.
    if config.content and not p.is_symlink \
        and p.is_file and p_size != 0:

        if 'accessed' in config.sortby or 'accessed' in config.details:
            try:
                # Just to save accessed time before reading file.
                # Depending on file system settings,
                # reading a file may change st_atime_ns.
                p.accessed
            except OSError:
                return

        # Search files content inside archives.
        if config.archive and p.suffix in ARCHIVE_EXTS:
            search_archive_content(
                p,
                config,
                pattern,
                binary_pattern,
                metrics,
                result_queue,
                result_lock,
                matches
            )

            # Skip next function to avoid
            # searching the contents of archive files.
            return

        search_content(
            config,
            matches,
            pattern,
            binary_pattern,
            p,
            result_queue,
            result_lock
        )


def batched(iterable, size):
    # Convert iterable to iterator to prevent
    # islice from creating identical batches.
    # Example of using iterable:
    # items = [1, 2, 3, 4, 5, 6]
    # list(islice(items, 3)) -> [1, 2, 3]
    # list(islice(items, 3)) -> Again [1, 2, 3]!
    iterator = iter(iterable)

    # If no elements remain, the batch becomes [],
    # which causes while loop to terminate
    while batch := list(islice(iterator, size)):
        yield batch


def process_batch(items, *args):
    for item in items:
        process_candidate(item, *args)


def seek(config, result_queue=None, sys_stdin=None) -> tuple[dict]:
    """Main search function"""
    pattern = parse_query_expression(config)
    # If expression is simple and is a single TermNode, we can use binary pattern
    binary_pattern = None
    if config.content and isinstance(pattern, TermNode):
        binary_pattern = pattern.get_binary_pattern()

    matches = {
        'file': [],
        'directory': [],
        'content': []
    }
    metrics = defaultdict(set)
    result_lock = RLock()

    if (
        (sys_stdin is not None and not sys_stdin.isatty())
        or not sys.stdin.isatty()
    ):
        search_stdin(
            config,
            pattern,
            matches,
            binary_pattern,
            result_queue,
            result_lock,
            sys_stdin or sys.stdin,
        )
        return matches, metrics

    workers = config.threads or (os.cpu_count() or 1)

    with ThreadPoolExecutor(
        max_workers=workers,
        thread_name_prefix='pseek'
    ) as executor:
        pending = set()

        for batch in batched(walk(config), 16):
            pending.add(
                executor.submit(
                    process_batch,
                    batch,
                    config,
                    pattern,
                    binary_pattern,
                    matches,
                    metrics,
                    result_queue,
                    result_lock
                )
            )

            # Limit queued work to avoid excessive memory usage
            # Using workers as max number of pending items
            if len(pending) >= workers:
                done, pending = wait(
                    pending,
                    return_when=FIRST_COMPLETED
                )

                # Don't ignore exceptions. If an exception occurs, re-raise it in main thread
                for future in done:
                    future.result()

        # Wait for workers that haven't finished their work yet
        for future in pending:
            future.result()

    return matches, metrics
