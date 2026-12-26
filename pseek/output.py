import os
import sys
from datetime import datetime
from pathlib import Path

import click

from .sorting import sort_results


def merge_matches(matches: list[tuple[int, int]]):
    """Merge overlapping matches (for example, if one match was inside another match)"""

    # sort by start position
    matches.sort()

    merged = []
    for start, end in matches:
        if not merged or start > merged[-1][1]:  # No overlap
            merged.append((start, end))
        else:
            # Merge overlapping
            merged[-1] = (
                merged[-1][0],
                max(merged[-1][1], end)
            )

    return merged


def build_highlight(text, matches):
    """Build highlighted text"""
    parts = []
    last = 0

    for start, end in matches:
        parts.append(text[last:start])
        parts.append(click.style(text[start:end], fg='red', bold=True))
        last = end
    parts.append(text[last:])

    return ''.join(parts)


def convert_size(size_bytes: int) -> str:
    if size_bytes < 0:
        raise ValueError('Size cannot be negative')

    units = ('B', 'KiB', 'MiB', 'GiB', 'TiB',
             'PiB', 'EiB', 'ZiB', 'YiB')

    if size_bytes < 1024:
        return f'{size_bytes} B'

    i = min(
        # Implement log2 using the bit-length of the number.
        # 1024 has length of 11 bits. 1024**2 = 21 bits ...
        (size_bytes.bit_length() - 1) // 10,
        len(units) - 1
    )

    # 1 << (10 * i) == 1024**i (Left bit shift)
    # It shifts 1 to left by (10 * i) positions
    # and places the same number of 0s on right.
    # Each 0 means the number is multiplied by 2.
    size = size_bytes / (1 << (10 * i))

    # Avoid displaying 1024.00 KiB instead of 1.00 MiB.
    if i < len(units) - 1 and round(size, 2) >= 1024:
        i += 1
        size = size_bytes / (1 << (10 * i))

    return f'{size:.2f} {units[i]}'


def format_timestamp(timestamp_ns: int | None) -> str:
    if timestamp_ns is None:
        return '—'

    try:
        dt = datetime.fromtimestamp(
            timestamp_ns / 1_000_000_000
        )
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    except (OverflowError, OSError, ValueError):
        return '—'


def create_details(p, details_list: tuple, match_count: int | None = None) -> str:
    if not details_list:
        return ''

    details = {}

    for d in details_list:
        match d:
            case 'size':
                size = (
                    convert_size(p.size)
                    if p.is_file and p.size is not None
                    else '—'
                )
                details.update({'Size': size})
            case 'modified':
                details.update(
                    {'Modified': format_timestamp(p.modified)}
                )
            case 'accessed':
                details.update(
                    {'Accessed': format_timestamp(p.accessed)}
                )
            case 'depth':
                details.update(
                    {'Depth': '—' if p.depth is None else p.depth}
                )
            case 'matches':
                matches = (
                    match_count
                    if match_count is not None
                    else '—'
                )
                details.update({'Matches': matches})

    separator = click.style(' | ', fg='bright_black')
    if sys.stdout.isatty():
        output = (
            '    '
            + click.style('[', fg='bright_black')
            + separator.join(
                click.style(
                    f'{k}: {v}',
                    fg='cyan',
                    dim=True
                ) for k, v in details.items()
            )
            + click.style(']', fg='bright_black')
        )
    else:
        output = (
            '    ['
            + ';'.join(
                f'{k.lower()}={v}' for k, v in details.items()
            )
            + ']'
        )

    return output


def click_style(text: str, fg: str):
    # If stdout was in the terminal.
    if sys.stdout.isatty():
        return click.style(text, fg=fg)
    return text


def format_path(path: str | Path, is_dir: bool = False) -> str:
    path = os.fspath(path)

    if is_dir:
        return os.path.join(path, '')

    return path


def echo(results: dict, config):
    """Display results with a specific format and color scheme"""

    stdout_mode = sys.stdout.isatty()

    if not sys.stdin.isatty() and results['content']:
        counter = 0

        for group in results['content'][0].groups:
            if any(config.context):
                if counter != 0:
                    print('---')
                else:
                    counter = 1

            for line in group.lines:
                if stdout_mode:
                    if line.number in group.matching_lines:
                        matches = merge_matches(line.matches)

                    output_line = (
                        build_highlight(line.text, matches)
                        if line.number in group.matching_lines
                        else line.text
                    )
                else:
                    output_line = line.text

                print(output_line)

        return

    for match_type, datas in results.items():
        if datas:
            sort_results(config.sortby, config.sort_rev, datas, match_type)

            if stdout_mode:
                RESULT_TITLES = {
                    "file": "Files",
                    "directory": "Directories",
                    "content": "Contents"
                }
                click.secho(f'\n{RESULT_TITLES[match_type]}\n────────────────', fg='yellow')

            printed = results['file'] or results['directory']
            for data in datas:
                if match_type == 'content':  # Print a content-search result and its matching lines
                    if printed:
                        if data.groups:
                            if stdout_mode:
                                # Print a blank line to separate results.
                                print()
                            elif any(config.context):
                                print('---')
                    else:
                        printed = True

                    # Print file path
                    if data.virtual_path:
                        separator = click_style("::", fg="yellow")
                        file_name = separator.join(
                            [
                                click_style(data.path, fg="cyan"),
                                *(
                                    click_style(path, fg="cyan")
                                    for path in data.virtual_path[:-1]
                                ),
                                click_style(data.virtual_path[-1].string, fg="cyan")
                            ]
                        )
                        file_details = create_details(
                            data.virtual_path[-1],
                            config.details,
                            sum(
                                len(line.matches)
                                for group in data.groups
                                for line in group.lines
                            )
                        )
                    else:
                        file_name = click_style(data.path.string, fg="cyan")
                        file_details = create_details(
                            data.path,
                            config.details,
                            sum(
                                len(line.matches)
                                for group in data.groups
                                for line in group.lines
                            ),
                        )

                    if stdout_mode:
                        print(file_name + file_details)

                    if config.paths_only:
                        if not stdout_mode:
                            click.echo(file_name + ':' + file_details)
                        continue

                    counter = 0
                    for group in data.groups:
                        if any(config.context):
                            if counter != 0:
                                print('---')
                            else:
                                counter = 1

                        for line in group.lines:
                            is_match = line.number in group.matching_lines
                            line_separator = ':' if is_match else '-'

                            if stdout_mode:
                                prefix = click.style(
                                    f'{line.number}{line_separator}',
                                    fg='magenta'
                                )

                                output_text = (
                                    build_highlight(line.text, merge_matches(line.matches))
                                    if is_match
                                    else line.text
                                )

                                output_line = prefix + output_text
                            else:
                                output_line = (
                                    f'{file_name}{line_separator}'
                                    f'{line.number}{line_separator}'
                                    f'{line.text}'
                                    f'{file_details}'
                                )

                            print(output_line)
                else:  # Print a file or directory match, including archive paths
                    is_dir = match_type == 'directory'

                    if stdout_mode:
                        matches = merge_matches(data.matches)

                    if data.virtual_path:  # Render archive results
                        separator = click_style("::", fg="yellow")

                        if stdout_mode:
                            virtual_file_name = build_highlight(
                                format_path(
                                    data.virtual_path[-1].path,
                                    is_dir,
                                ),
                                matches
                            )

                            output_path = separator.join(
                                [
                                    data.path,
                                    *data.virtual_path[0:-1],
                                    virtual_file_name,
                                ]
                            )
                        else:
                            output_path = separator.join(
                                [
                                    data.path,
                                    *data.virtual_path[0:-1],
                                    format_path(
                                        data.virtual_path[-1].path,
                                        is_dir,
                                    ),
                                ]
                            )

                        print(
                            output_path
                            + create_details(
                                data.virtual_path[-1],
                                config.details,
                            )
                        )
                    else:
                        if stdout_mode:
                            output_path = build_highlight(
                                format_path(data.path.path, is_dir),
                                matches,
                            )
                        else:
                            output_path = format_path(data.path.path, is_dir)

                        print(
                            output_path
                            + create_details(
                                data.path,
                                config.details,
                            )
                        )


def echo_stats(config, results, metrics, elapsed_time=None):
    """Render stats in a specific format and color scheme for display in the terminal"""

    stdout_mode = sys.stdout.isatty()

    INDENT = '  ' if stdout_mode else ''
    if stdout_mode:
        click.secho('\nStatistics\n────────────────', fg='yellow')
        click.secho('Results', fg="cyan")
    else:
        # Just to print a blank line for separation.
        print()

    if config.file:
        click.echo(INDENT + f'Files matched: {len(results["file"]):,}')

    if config.directory:
        click.echo(INDENT + f'Directories matched: {len(results["directory"]):,}')

    if config.content:
        content_count = len(results["content"]) if sys.stdin.isatty() else 0
        click.echo(INDENT + f'Files with matched content: {content_count:,}')

        lines_matched = sum(len(group.matching_lines) for file in results["content"] for group in file.groups)
        matches = sum(
            len(line.matches)
            for file in results["content"]
            for group in file.groups for line in group.lines
        )

        if lines_matched:
            click.echo(INDENT + f"Lines matched: {lines_matched:,}")
        if matches:
            click.echo(INDENT + f"Matches: {matches:,}")

    if stdout_mode:
        click.secho('\nSearch', fg="cyan")

    if config.file or config.content:
        click.echo(INDENT + f"Files scanned: {len(metrics['files_scanned']):,}")
    if config.archive:
        click.echo(INDENT + f"Archives scanned: {len(metrics['archives_scanned']):,}")
    click.echo(INDENT + f"Directories scanned: {len(metrics['directories_scanned']):,}")

    search_time = (
        click.style("\nSearch time: ", fg='magenta')
        if stdout_mode
        else 'Search time: '
    )
    click.echo(search_time + f'{elapsed_time:.6f}s')
