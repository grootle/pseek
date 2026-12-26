# Pseek

Fast and powerful command-line search tool for finding files, directories, and text content.

## Table of Contents

* [Features](#features)
* [Installation](#installation)
* [Basic Usage](#basic-usage)
* [Command Options Table](#command-options)
* [Standard Input](#standard-input-stdin)
* [Piped and Redirected Output](#piped-and-redirected-output)
* [Specifying the Root Directory](#specifying-the-root-directory)
* [Search Types](#search-types)
* [Query Modes](#query-modes)
* [Expression Queries](#expression-queries)
    * [Operators](#supported-operators)
    * [Prefixes](#expression-prefixes)
* [Automatic Filtering](#automatic-filtering)
* [Manual Filtering](#manual-filtering)
    * [Globs](#globs)
    * [Extension](#extension-filters)
    * [Path](#path-filters)
    * [Regex Path](#regex-path-filters)
    * [Size](#size-filtering)
    * [Depth](#depth)
* [Parallel Search](#parallel-search)
* [Archive Search](#archive-search)
* [Archive Filters](#archive-filters)
    * [Depth](#archive-depth)
    * [Extension](#extension-filters-1)
    * [Path](#path-filters-1)
    * [Size](#size-filter)
* [What's RAR Backend, and How to Configure It](#rar-backend)
* [Output Options](#output-options)
    * [Show Full Paths](#show-full-paths)
    * [Paths Only](#paths-only)
    * [Context](#context)
    * [Timeout](#timeout)
    * [Statistics](#statistics)
    * [Sorting Results](#sorting-results)
    * [Details](#details)
* [Requirements](#requirements)

## Features

* Search file names
* Search directory names
* Search file contents
* Boolean query expressions (`and`, `or`, `not`)
* Regular expressions
* Fuzzy matching
* Whole-word matching
* Case-sensitive search
* Search inside archive files
* Archive recursion depth control
* Extension filters
* Path filters
* Size filtering
* Depth filtering
* Automatic filtering (Supports git rules)
* Parallel search
* Highlight matches in output
* Cross-platform (Linux, macOS, Windows)

## Installation

### Install from PyPI (Recommended)

```bash
python -m pip install pseek
```

### Install from Source

```bash
git clone https://github.com/grootle/pseek.git

cd pseek
```

Installation via pip

```bash
python -m venv venv

# Activate the virtual environment, then install Pseek

python -m pip install .
```

Alternatively, if you use uv:

```bash
uv sync

uv run psk --help
```

## Basic Usage

```bash
psk <query> <path> [options]
```

Example:

```bash
psk error
```

If no search type is specified, Pseek searches:

- File names
- Directory names
- File contents

simultaneously.

To search for a query that starts with `-`, use `--` to mark the end of options:

```bash
psk -- --path  # The query is "--path"
```

Of course the search query is optional. When no query is provided, Pseek displays the files and directories and file contents within the selected scope.

All other filters still apply, including `--glob`, `--depth`, `--size`, ignore rules, and other filtering options.

This makes Pseek useful as a flexible alternative to `ls` or `cat`, allowing you to inspect a filtered view of a directory tree and file contents.

```bash
# List files and directories and file contents
psk

# List only Python files
psk --ext py

# List everything up to depth 2
psk --depth :2

# List everything except the build directory
psk --exclude build
```

## Command Options

| Option | Description |
| --- | --- |
| `--file` | Search only in file names |
| `--directory` | Search only in directory names |
| `--content` | Search within file contents |
| `--ext`, `--exclude-ext` | Filter by file extension (e.g., `txt`, `log`) |
| `--case-sensitive` | Make the search case-sensitive (except when `--expr` is enabled, in which case you can make it case sensitive by putting `c` before term: `c"foo"`) |
| `--regex` | Use regular expressions to search (except when `--expr` is enabled, in which case you can make it regex by putting `r` before term: `r"foo"`) |
| `--include`, `--exclude` | Limit search results to specific set of directories or files |
| `--re-include`, `--re-exclude` | Limit search results to specific directories or files with regex |
| `--word` | Match the whole word only (except when `--expr` is enabled, in which case you can make it match whole word by putting `w` before term: `w"foo"`) |
| `--expr` | Enable boolean query expressions. Example: `r"foo.*bar" and ("bar" or "baz") and not "qux"`. Prefixes: `r=regex`, `c=case-sensitive`, `w=whole-word`, `f=fuzzy` |
| `--context` | Show N context lines before and after matches, or use N:M to specify before:after |
| `--full-path` | By default, query is only matched against the filename or directory name (this applies only when searching for files or directories, not file contents). Using this flag, query is matched against the full path (and, if `--absolute-path` flag is enabled, against the absolute path) |
| `--line` | Match lines where the entire line participates in a match |
| `--depth` | Limit directory traversal to given depth range. By default, there is no limit on search depth |
| `--timeout` | Stop the search after the specified number of seconds |
| `--fuzzy` | Enable fuzzy search (Highlighting and counting matches are disabled in this mode if `--word` is not enabled to prevent the program from slowing down). except when `--expr` is enabled, in which case you can make it fuzzy by putting `f` before term: `f"foo"` |
| `--fuzzy-level` | Fuzzy matching threshold (0-99). Higher values require closer matches (default: `80`) |
| `--size` | Limit results based on the size of files |
| `--unrestricted` | Disable all automatic filters except the binary file filter for content search |
| `--no-ignore` | It disables all automatic filters related to git. This implies include `--no-git-ignore`, `--no-ignore-dot`, `--no-ignore-exclude`, `--no-ignore-global`, `--no-ignore-parent` |
| `--no-git-ignore` | Don't respect filter rules from `.gitignore` files |
| `--no-ignore-dot` | Don't respect filter rules from `.ignore` files |
| `--no-ignore-exclude` | Don't respect filter rules from files that are manually configured for the repository. For example, this includes git's `.git/info/exclude` |
| `--no-ignore-global` | Don't respect filter rules from ignore files that come from `global` sources such as git's `core.excludesFile` configuration option (which defaults to `$HOME/.config/git/ignore`) |
| `--no-ignore-parent` | When this flag is set, filter rules from ignore files found in parent directories are not respected. By default, Pseek will ascend the parent directories of the current working directory to look for any applicable ignore files that should be applied |
| `--no-require-git` | When this flag is given, source control ignore files such as .gitignore are respected even if no git repository is present. By default, Pseek will only respect filter rules from source control ignore files when Pseek detects that the search is executed inside a source control repository. For example, when a .git directory is observed |
| `--hidden` | Search hidden files and directories. By default, hidden files and directories are skipped. Note that if a hidden file or a directory is whitelisted in an ignore file, then it will be searched even if this flag isn't provided. Similarly if a hidden file or directory is given explicitly as path argument or include option |
| `--follow` | Follow symbolic links while traversing directories. This behavior is disabled by default. Symbolic link loops and broken links are automatically skipped. Symbolic links are given explicitly as path argument or include option then they will be searched even if this flag is disabled |
| `--glob` | Include or exclude files and directories for searching that match the given glob. This always overrides any other ignore logic. Multiple glob flags may be used. Globbing rules match .gitignore globs |
| `--archive` | Enable search within archive files (e.g. `zip`, `rar`, `7z`, `gz`, `bz2`, `xz`, `tar`, `tar.gz`, `tar.bz2`, `tar.xz`) |
| `--arc-depth` | Limit nested archive to given depth range. By default, there is no limit |
| `--arc-ext`, `--arc-exc-ext` | Filter by file extension inside archive files |
| `--arc-include`, `--arc-exclude` | Limit search results to specific set of directories or files inside archive files |
| `--arc-size` | Limit results based on the size of files in the archive |
| `--rar-backend` | Path to RAR backend tool (e.g. UnRAR.exe, ...) |
| `--absolute-path` | Display full path of files and directories |
| `--paths-only` | Only show matching file paths for content search |
| `--stats` | Show search statistics including result counts and search time |
| `--threads` | This flag sets the approximate number of threads to use. A value of 0 (which is the default) causes pseek to choose the thread count using heuristics |
| `--sort` | This option enables sorting of results in ascending order. The possible values for this option are: none, path, size, modified, depth, accessed, matches, natpath. Multiple values can be used simultaneously: --sort depth --sort modified. The results are sorted first by depth, and in the event that the depths are identical, then by modified. Use --sort-rev flag for descending order. For more details about this option and how different values function, see [sorting results section](#sorting-results) |
| `--sort-rev` | Sets the sort order for the `--sort` option to descending. This option is just a flag. You still need to use `--sort` to specify the sort type |
| `--details` | Show metadata next to result paths. If used without a value, all metadata fields are displayed. Available fields: size, modified, accessed, depth, matches. This option can be repeated to select multiple fields |

## Standard Input (stdin)

Pseek supports searching data piped from another command or redirected from a file through standard input (`stdin`).

When input is piped or redirected, Pseek automatically switches to stdin mode and searches only the incoming data instead of traversing files and directories.

### Usage

**Using a pipe:**

```bash
cat application.log | psk ERROR
```

**Using input redirection:**

```bash
psk ERROR < application.log
```

**Combining with other commands:**

```bash
some_command | psk --regex "error|warning"
```

**Using Boolean expressions:**

```bash
cat application.log | psk --expr '"error" and "timeout"'
```

### Supported Options

Options related to content searching and output formatting remain available, including:

- [Query Modes](#query-modes)
- [Expression Queries](#expression-queries)
- [Context](#context)
- [Statistics](#statistics)
- [Timeout](#timeout)

> **Note:** Stdin mode is intended for content searching. Options that require filesystem paths or file metadata cannot be used with piped or redirected input.

## Piped and Redirected Output

When Pseek's standard output (`stdout`) is redirected or piped to another command, it automatically switches to a simplified, plain-text output format designed for command-line pipelines.

Unlike terminal output, this mode does not display section headings, decorative separators, or ANSI colors.

### Result Formats

Pseek supports three types of search results:

**File matches**

Matching file paths are printed as-is:

```text
src/main.py
src/utils.py
```

**Directory matches**

Matching directory paths include a trailing path separator (`/` on Unix-like systems and `\` on Windows):

```text
src/search/
tests/integration/
```

**Content matches**

Content results follow the familiar `file_path:line_number:line_content` format:

```text
src/main.py:12:ERROR: Connection failed
src/utils.py:42:ERROR: Invalid expression
```

When context lines are displayed, matching lines use `:`, while surrounding context lines use `-`:

```text
src/main.py-11-Previous line
src/main.py:12:ERROR: Connection failed
src/main.py-13-Next line
```

Separate context groups are delimited by `---`, just as in terminal output.

### Using --paths-only

When `--paths-only` is enabled for content searches, matching paths are printed with a trailing colon (`:`):

```text
src/main.py:
logs/application.log:
```

This suffix distinguishes content matches from file-name matches, which are printed without it.

### Details

The `--details` option is also supported in piped and redirected output.

Metadata is appended to the end of each result line, separated from the main output by four spaces. Unlike terminal output, fields use `key=value` notation and semicolons (`;`) as separators instead of vertical bars (`|`). All fields remain enclosed in square brackets.

For example:

```text
src/main.py    [size=12 KiB;modified=2026-12-20;depth=2]
src/main.py:12:ERROR: Connection failed    [size=12 KiB;matches=3]
```

### Statistics

When `--stats` is enabled, statistics are appended at the end of the output, separated from the search results by a blank line.

### Examples

Pipe search results into another command:

```bash
psk --content ERROR ./logs | rg connection
```

Search file names and content, then sort the output:

```bash
psk ERROR ./project --file --content | sort
```

Include metadata and statistics:

```bash
pseek ERROR ./project --details size --details modified --stats | less
```

Redirect results to a file:

```bash
pseek ERROR ./project --details all > results.txt
```

## Specifying the Root Directory

To search a specific directory, path can be given as a second argument:

```bash
psk error /log
```

## Search Types

### Search File Names

```bash
psk config --file
```

### Search Directory Names

```bash
psk backup --directory
```

### Search File Contents

```bash
psk TODO --content
```

> **Note:** When searching through file contents, binary files are automatically ignored, and this behavior cannot be changed. If null bytes are present within the first 8 KiB of a file, it is identified as a binary file (The entire file is not examined, in order to increase speed).

### Search Everywhere

```bash
psk error
```

Equivalent to:

```bash
psk error --file --directory --content
```

## Query Modes

By default, the query is treated as plain text.

Example:

```bash
psk "hello world"
```

> **Note:** To use case-sensitive, whole-word matching, regular expression search, fuzzy search, and full path search when `--expr` is enabled, we can use [expression prefixes](#expression-prefixes).

### Case Sensitive Search

```bash
psk Hello --case-sensitive
```

Matches: `Hello`

Does not match: `hello`, `HELLO`

### Whole Word Search

```bash
psk cat --word
```

Matches: `cat`

Does not match: `cats`, `concatenate`

### Regular Expression Search

Enable regex mode:

```bash
psk "error\d+" --regex
```

Example matches: `error1`, `error25`, `error999`

> **Note:** Regex matching and whole word matching cannot be used at the same time, because we can use `\b` in regex to enable whole word matching: `psk "\berror\d+\b" --regex`

### Fuzzy Search

Fuzzy search allows approximate matching.

Example:

```bash
psk apple --fuzzy
```

Can match: `appl`, `appel`, `aple`

> **Note:** To improve performance, highlighting of matches is automatically disabled if the `--fuzzy` flag is enabled and the `--word` flag is disabled.

#### Fuzzy Similarity Threshold

```bash
psk apple --fuzzy --fuzzy-level 90
```

Range: `1-99`

Higher values require closer matches.

Examples:

| Level | Strictness  |
|-------|-------------|
| 60    | Loose       |
| 80    | Recommended |
| 95    | Very strict |

Default: `80`

### Full Path

By default, Pseek matches file and directory queries against the entry's name only. Use `--full-path` to match against its full path within the search scope instead. This option affects file and directory searches, not content searches.

For example, given the relative path `pseek/utils.py`, you can match part of the path rather than just the filename:

```bash
# Match against the full relative path
psk "seek/utils" --full-path
```

**Relative paths vs. absolute paths**

`--full-path` does not automatically include the absolute path. If the file's absolute path is:

```text
/home/python/cli/pseek/utils.py
```

a query such as `python/cli` will not match unless `--absolute-path` is also enabled:

```bash
psk "python/cli" --full-path --absolute-path
```

**Nested archives**

When searching nested archives, `--full-path` applies only to the path within the current archive level, not the entire nested archive chain.

For example:

```text
archive.zip::folder/arc.zip::fd/file.txt
```

With `--full-path`, you can match `fd/f` against the entry `fd/file.txt` inside the innermost archive. A query such as `zip::fd` does not match across archive boundaries. Without `--full-path`, matching is limited to the entry name, `file.txt`.

> **Note:** For ordinary queries without `--regex`, backslashes are treated literally, so Windows paths can be searched without additional escaping. When using `--expr`, quoted terms use JSON-style escaping; escape backslashes accordingly. For example, `"\\"` represents a single literal backslash, while `"\\n"` represents the literal sequence `\n`.

### Line

Match the entire line or selected path instead of matching a pattern anywhere within it.

```bash
# Match lines exactly equal to "TODO"
psk TODO --line

# Match only lines containing exactly "foo" or "bar"
psk 'foo|bar' --regex --line

# Match files whose names are exactly "cli.py"
psk "cli.py" --file --line
```

> **Note:** If both options are specified, `--line` takes precedence over `--word`. In this case, instead of checking individual word boundaries, the entire line or selected path is matched.

By default, Pseek matches a file's or directory's **name**. Use `--full-path` to match against its full path instead.

```bash
# Match files named "cli.py"
psk "cli.py" --file --line

# Match the full relative path "pseek/cli.py"
psk "pseek/cli.py" --file --full-path --line

# Match the full absolute path
psk "/home/python/cli/pseek/utils.py" \
    --file --full-path --absolute-path --line
```

> **Note:** Leading and trailing whitespace is significant. `--line` does not trim the target before matching. Use an appropriate regular expression, such as `\s*TODO\s*` with `--line`, if surrounding whitespace should be ignored.

## Expression Queries

Expression mode enables logical search expressions.

Enable:

```bash
psk '("error" or "warning") and not "debug"' --expr
```

> **Note:** When using `--expr`, queries are double-quoted and backslashes have special meaning. Ordinary queries use JSON-style escaping, so `\n` and `\t` represent newline and tab characters, respectively. Use `\\n` or `\\t` to search for those literal sequences. Regex queries (`r"..."`) preserve regex escapes, which are interpreted by the regex engine.

### Supported Operators

#### AND

```bash
psk '"foo" and "bar"' --expr
```

Both terms must match.

#### OR

```bash
psk '"foo" or "bar"' --expr
```

At least one term must match.

#### NOT

```bash
psk 'not "foo"' --expr
```

Exclude matches containing the term.

#### PARENTHESES

```bash
psk '("foo" or "bar") and not "baz"' --expr
```

Used for grouping expressions.

#### Proximity Operators: `NEAR` and `BEFORE`

`NEAR` and `BEFORE` allow you to find two search terms based on their distance and relative order within the same line.

Unlike `AND`, which only requires both terms to appear somewhere in the line, proximity operators let you control how close the terms must be.

**NEAR**

`NEAR` matches two terms regardless of their order, provided their distance falls within the specified range.

```bash
psk '"foo" near/3 "bar"' --expr
```

The terms must be exactly 3 words apart. Either term can appear first.

**BEFORE**

`BEFORE` requires the left-hand term to appear before the right-hand term.

```bash
psk '"foo" before/3 "bar"' --expr
```

The terms must appear in the specified order and be exactly 3 words apart.

Using `BEFORE` without a distance constraint is also supported:

```bash
psk '"foo" before "bar"' --expr
```

This matches whenever `foo` appears before `bar`, regardless of the distance between them.

**Distance Syntax**

Both operators support the following distance formats:

| Syntax | Meaning |
|---|---|
| `NEAR/3` | Exactly 3 words apart |
| `NEAR/3:` | At least 3 words apart |
| `NEAR/:3` | At most 3 words apart |
| `NEAR/2:5` | Between 2 and 5 words apart (inclusive) |
| `BEFORE/3` | Exactly 3 words apart, in order |
| `BEFORE/3:` | At least 3 words apart, in order |
| `BEFORE/:3` | At most 3 words apart, in order |
| `BEFORE/2:5` | Between 2 and 5 words apart, in order |
| `BEFORE` | In order, with no distance limit |

`NEAR` requires an explicit distance specification. `BEFORE` can be used with or without one.

**How Word Distance Is Calculated**

Distance is based on word positions, not character counts.

- Terms matching within the same word have a distance of `0`.
- Terms matching in adjacent words have a distance of `1`.
- One intervening word results in a distance of `2`.

For example:

```text
alpha beta
```

The distance between `alpha` and `beta` is `1`.

```text
alpha x beta
```

The distance between `alpha` and `beta` is `2`.

Partial matches are also supported. A term does not need to match an entire word to participate in a proximity match.

For example, in: `hello123world`

The terms `"123"` and `"world"` have a distance of `0`, because both occur within the same word.

**Combining with Other Operators**

`NEAR` and `BEFORE` can be combined with `AND`, `OR`, and `NOT`, as well as parentheses.

```bash
psk '"error" near/3 "timeout" and "connection"' --expr
```

```bash
psk '("failed" before/2 "authentication") or "access denied"' --expr
```

```bash
psk 'not "warning" near/5 "deprecated"' --expr
```

> **Note:** Fuzzy matching is supported only when combined with whole-word matching (`f` and `w` prefixes): `fw"conection" near/3 "timeout"`. Fuzzy substring matching and whole-line matching are not supported with `NEAR` and `BEFORE`. Each operand must be an individual search term rather than a compound logical expression.

### Expression Prefixes

Each term can have its own search mode.

> **Note:** For more detailed information about the modes, please refer to the [query modes](#query-modes) section.

#### Regex

Usage: `r"pattern"`

Example:

```bash
psk 'r"error\d+"' --expr
```

#### Case Sensitive

Usage: `c"text"`

Example:

```bash
psk 'c"Error"' --expr
```

#### Whole Word

Usage: `w"text"`

Example:

```bash
psk 'w"cat"' --expr
```

#### Fuzzy

Usage: `f"text"`

Example:

```bash
psk 'f"apple"' --expr
```

#### Full Path

Usage: `p"text"`

Example:

```bash
psk 'p"lib"' --expr
```

#### Line

Usage: `l"text"`

Example:

```bash
psk 'l"foo"' --expr
```

#### Combined Prefixes

Prefixes can be combined.

Examples:

```text
rc"text"
cw"text"
cf"text"
pc"text"
wcf"text"
```

Example:

```bash
psk 'rc"Error\d+"' --expr
```

Meaning:

- regex
- case-sensitive

simultaneously.

All modes are permitted, except for those where regex and word, or regex and fuzzy, are used simultaneously.

> **Note:** Whole word matching and regex matching cannot be used at the same time, because we can use `\b` in regex to enable whole word matching: `r"\btext\b"`

## Automatic Filtering

Pseek automatically filters files and directories during recursive searches using the same ignore-matching backend and ignore-rule semantics used by [ripgrep](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md#automatic-filtering).

By default, Pseek will ignore all of the following:

1. Files and directories that match glob patterns in these sources:
    * `.gitignore` globs. This includes .gitignore files in parent directories that are part of the same git repository. (Unless the `--no-require-git` flag is given)
    * `.git/info/exclude`
    * Git's global ignore file configured through `core.excludesFile`
    * `.ignore` globs, which take precedence over all gitignore globs when there's a conflict. This includes `.ignore` files in parent directories.
    * Ignore files from parent directories, when applicable (Unless the `--no-ignore-parent` flag is given)
2. Binary files for content search. (any file with a NUL byte to be binary)
3. Hidden files and directories. (A file or directory is considered hidden if its base name starts with a dot character `.`)
4. Symbolic links aren't followed

All of these things can be toggled using various flags:

1. You can disable all git-related filtering with the `--no-ignore` flag.
2. Hidden files and directories can be searched with the `--hidden` flag.
3. Symbolic links can be searched with the `--follow` flag.

For convenience, you can use the `--unrestricted` flag. This flag disables all the automatic filters mentioned above except the filter related to binary files for searching file contents.

The ignore rules are interpreted using the same matching and precedence semantics as ripgrep. When ignore files at different directory levels define conflicting rules, rules from a **deeper directory take precedence over rules inherited from its parent directories**.

Within the same directory level, ignore sources are applied with the following precedence, from highest to lowest:

```text
.ignore
.gitignore
.git/info/exclude
global Git excludes (core.excludesFile)
```

## Manual Filtering

### Globs

Filter files and directories using glob patterns. The `--glob` option can be specified multiple times to include or exclude paths from the search.

Pseek uses the same Git-style glob syntax and override precedence as [ripgrep](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md#manual-filtering-globs).

Use a glob without a leading `!` to include matching paths:

```bash
# Search only Python files
psk TODO --glob '*.py'

# Search Python and Rust files
psk TODO --glob '*.py' --glob '*.rs'
```

Use a leading `!` to exclude matching paths:

```bash
# Exclude Python files
psk TODO --glob '!*.py'

# Include Python files, but exclude test files
psk TODO --glob '*.py' --glob '!*.test.py'
```

> **Note:** The `!` prefix has the opposite meaning from its use in `.gitignore` files. With `--glob`, a pattern without `!` includes matching paths, while a pattern prefixed with `!` excludes them.

You can provide multiple `--glob` options. When multiple patterns match the same path, **the last matching pattern takes precedence**.

```bash
# Include Python files, exclude tests, then include a specific test file
psk TODO \
    --glob '*.py' \
    --glob '!*.test.py' \
    --glob important.test.py
```

Command-line glob patterns take precedence over Pseek's automatic ignore rules, such as supported `.gitignore`, `.ignore`, Git exclude, and global Git ignore rules.

For more details about the ignore rules applied automatically, see [Automatic Filtering](#automatic-filtering).

### Extension Filters

Include only specific extensions:

```bash
psk TODO --ext py --ext js
```

Exclude extensions:

```bash
psk TODO --exclude-ext exe --exclude-ext dll
```

### Path Filters

#### Include Paths

```bash
psk TODO \
    --include src \
    --include tests
```

Only search inside those paths.

> **Note:** Paths manually included by the user take precedence over other filters; this means that even if a path conflicts with rules related to [--glob](#globs), [--exclude](#exclude-paths), etc., it will still be included in the results.

#### Exclude Paths

```bash
psk TODO \
    --exclude build \
    --exclude .git
```

Skip those paths.

> **Note:** The include and exclude paths will be combined with path argument.

### Regex Path Filters

#### Include

```bash
psk TODO \
    --re-include src/.*
```

#### Exclude

```bash
psk TODO \
    --re-exclude "node_modules|dist"
```

### Size Filtering

| Syntax                    | Meaning                        |
| ------------------------- | ------------------------------ |
| `10m`                     | exactly `10 MiB`               |
| `:10m`                    | `10 MiB` or smaller            |
| `10m:`                    | `10 MiB` or larger             |
| `10m:20m`                 | between `10 MiB` and `20 MiB`  |

Both range boundaries are included.

Sizes can be specified using the following units:

| Suffix | Unit                 |
| ------ | -------------------- |
| `b`    | Bytes                |
| `k`    | KiB (`1024` bytes)   |
| `m`    | MiB (`1024^2` bytes) |
| `g`    | GiB (`1024^3` bytes) |
| `t`    | TiB (`1024^4` bytes) |

Unit suffixes are case-insensitive, so these are equivalent: `10m`, `10M`

The `--size` option can be used multiple times. Each size filter is treated as an alternative, meaning that a file only needs to match **one** of the specified ranges.

For example:

```bash
psk config \
    --size :1m \
    --size 10m:
```

Files between `1 MiB` and `10 MiB` will not match.

> **Note:** Directory sizes are not calculated recursively. When `--size` is used, directories are automatically excluded from the search results.

### Depth

Controls how deep the search goes inside directories.

A depth of `0` means that only base path's immediate contents are searched; subdirectories are not entered.

```text
project/                  <- base directory
├── file.txt              <- depth 0
├── folder1/              <- depth 0
│   ├── file.txt          <- depth 1
│   └── folder2/          <- depth 1
│       └── file.txt      <- depth 2
```

`--depth` can be specified multiple times to search non-contiguous depth ranges:

```bash
--depth 0              # Direct contents only
--depth 1              # One level inside
--depth 2:4            # Depths 2 through 4
--depth 2 --depth 5:7  # Depths 2 and 5 through 7
--depth :2             # Depths 0 through 2
--depth 3:             # Depth 3 and deeper
```

If `--depth` is not specified, the search has no depth limit.

## Parallel Search

Pseek can process multiple file paths concurrently to improve search performance, especially when searching large numbers of files.

Use `--threads` to control the maximum number of worker threads:

```bash
# Use the default number of worker threads
psk TODO

# Use 4 worker threads
psk TODO --threads 4

# Use a single worker thread
psk TODO --threads 1
```

If `--threads` is not specified, Pseek automatically selects the number of workers based on the available CPU count. Setting `--threads 1` disables parallel processing of candidate paths.

More threads do not always mean faster searches. Performance depends on factors such as file sizes, storage speed, and the type of search being performed. You can experiment with different values to find the best setting for your workload.

> **Note:** Parallel processing may change the order in which results are produced. Search filters and matching rules remain unchanged.

## Archive Search

Enable archive support:

```bash
psk TODO --archive
```

Supported formats: `zip`, `rar`, `7z`, `gz`, `bz2`, `xz`, `tar`, `tar.gz`, `tar.bz2`, `tar.xz`

> **Note:** [Automatic filters](#automatic-filtering) and [--glob](#globs) option don't work on archive files

### Nested Archives

Pseek supports nested archives for multi-file archive containers (zip, rar, 7z, tar and compressed tar formats). Nested archive traversal means Pseek can search inside an archive that itself contains other archives (for example `a.zip` containing `b.7z` containing `c.tar.gz`).

Example:

```text
backup.zip
 └── source.7z
      └── notes.txt
```

Pseek can search:

```text
backup.zip::source.7z::notes.txt
```

## Archive Filters

### Archive Depth

The concept of depth in archive is different from `--depth`. Depth in archive is calculated based on nested archives. Each archive that is inside another archive counts as one level of depth.

| Syntax | Meaning                                                  |
| ------ | -------------------------------------------------------- |
| `2`    | exactly `2nd` depth                                      |
| `:2`   | `2nd` depth or lower                                     |
| `2:`   | `2nd` depth or higher                                    |
| `2:4`  | between `2` and `4` (Both range boundaries are included) |

`--arc-depth` can be specified multiple times:

```bash
psk TODO --archive --arc-depth :2 --arc-depth 5:
```

Meaning `archive level 3` and `archive level 4` won't be searched.

> **Note:** `--arc-depth 0` means perform the search only within this current archive and don't enter nested archives.

### Extension Filters

```bash
psk TODO --archive --arc-ext py
```

Only search `.py` files inside archives.

```bash
psk TODO --archive --arc-exc-ext jpg
```

Exclude `.jpg` files inside archives.

### Path Filters

Include:

```bash
psk TODO --archive --arc-include src
```

Exclude:

```bash
psk TODO --archive --arc-exclude cache
```

### Size Filter

This works exactly like the [--size](#size-filtering) option.

```bash
psk TODO --archive --arc-size 10m:40m
```

> **Note:** Archive directory sizes are usually reported as zero by archive formats, so directory search is disabled if this filter is enabled to avoid incorrect results.

## RAR Backend

RAR archives require an external helper programs. To enable full support for RAR, either install one of the helper programs in your PATH or provide a backend configuration to Pseek.

Supported backends include:

- UnRAR
- 7-Zip
- BSDTar
- Unar

If one of these is installed and available in PATH, Pseek will detect it automatically when `--archive` is used and enable archive traversal for RAR files. If not detected, Pseek prints a warning and archive support for that format is disabled.

Use the `--rar-backend` option to persistently configure a backend and its path.

Examples:

- Linux: `psk unrar --rar-backend /usr/bin/unrar`
- Windows: `psk unrar --rar-backend "C:\Program Files\WinRAR\UnRAR.exe"`

Enter the file type in the query (e.g. `unrar`, `bsdtar`, `unar`, `7z`).

## Output Options

### Show Full Paths

```bash
psk TODO --absolute-path
```

### Paths Only

Only display matching file paths:

```bash
psk TODO --content --paths-only
```

Useful for very large result sets.

### Context

Show context lines around each match. The value is specified as `BEFORE:AFTER`:

```bash
--context 2       # 2 lines before and after
--context 2:0     # 2 lines before, none after
--context 0:2     # none before, 2 lines after
--context 2:5     # 2 lines before, 5 lines after
--context 2:      # 2 lines before, none after
--context :2      # none before, 2 lines after
--context 0       # matching lines only
```

Nearby matches whose context ranges overlap or directly touch are combined into a single group.

### Timeout

Stop the search automatically after a specified number of seconds.

Example:

```bash
psk TODO --timeout 0.5
```

If the search exceeds the limit, it will be terminated. Results found before the search is terminated are still displayed.

### Statistics

Display a summary of the search, including result counts, scanned paths, archive information, and search time.

```bash
psk config --archive --stats
```

Example output:

```text
Statistics
────────────────
Results
  Files matched: 12
  Directories matched: 3
  Files with matched content: 8
  Lines matched: 24
  Matches: 31

Search
  Files scanned: 1,248
  Archives scanned: 5
  Directories scanned: 96

Search time: 0.128s
```

#### Result Statistics

* **Files matched** — Number of files whose names matched the query.
* **Directories matched** — Number of directories whose names matched the query.
* **Files with matched content** — Number of files containing at least one content match.
* **Lines matched** — Number of lines containing one or more matches.
* **Matches** — Total number of matches found in the contents of the files.

#### Search Statistics

* **Files scanned** — Number of files examined during the search.
* **Archives scanned** — Number of archives processed, including nested archives found inside other archives.
* **Directories scanned** — Number of directories reached and examined during traversal.

When `--archive` is enabled, file and directory statistics can also include paths inside archives, not just physical paths on the filesystem.

`Directories scanned` can be `0` when the search path contains no subdirectories. The root search directory itself isn't counted as a scanned directory.

#### Search time

Time spent performing the search.

When `--timeout` is used, the statistics represent the work completed before the timeout.

### Sorting Results

The `--sort` option sorts search results in ascending order. It supports multiple values, allowing you to combine different sorting criteria.

Use the option multiple times to specify the desired order of criteria:

```bash
psk --sort depth --sort modified
```

Results are sorted by depth first. If two or more results have the same depth, their modification times are used as secondary criteria. The order in which criteria are specified determines their priority.

By default, sorting is disabled (`none`). Without explicit sorting, results are returned in their natural discovery order. Since search processing is parallel, this order is not guaranteed and may vary between runs (Unless you use `--threads 1`).

Use `--sort-rev` to reverse the sorting order (descending):

```bash
psk --sort size --sort modified --sort-rev
```

Missing values (`None`) are always placed at the end, regardless of the sorting direction.

Sorting does not disable parallel search. Results are collected first and sorted afterward. Sorting adds some processing overhead, generally proportional to **O(n log n)**, where `n` is the number of results.

#### Available Sorting Criteria

| Option | Description |
|---|---|
| `none` | Disables sorting. This is the default behavior. |
| `path` | Sorts by the full path using lexicographical ordering. Relative paths are used by default; absolute paths are used when `--absolute-path` is enabled. Numeric portions are treated as ordinary characters, so `file10.txt` comes before `file2.txt`. |
| `size` | Sorts files by their size in bytes. Directories are not sorted by size and retain their existing order unless another applicable sorting criterion is specified. |
| `modified` | Sorts by the last modification time. For directories, this refers to the directory itself, not its contents. Archive entries may have unavailable timestamps and are placed at the end. |
| `depth` | Sorts by path depth. Symbolic link targets have no depth value and are placed at the end. Archive depth follows archive nesting rather than filesystem directory depth. Nested archive levels are considered when sorting entries within archives. |
| `accessed` | Sorts by the last access time. Directory access time generally reflects when the directory's contents were last listed or read, not when one of its files was accessed. Some files and archive entries may not provide this information. |
| `matches` | Sorts content search results by the total number of matches. This criterion only affects content results, not file or directory results. When match positions are unavailable, results cannot be distinguished by this criterion and retain their existing relative order. |
| `natpath` | Sorts by the full path using natural ordering instead of lexicographical ordering. It recognizes integer sequences, so `file2.txt` comes before `file10.txt`. See the details below. |

#### Natural Path Sorting (`natpath`)

Unlike regular `path` sorting, `natpath` recognizes numbers within path components and compares them numerically rather than lexicographically.

For example:

```text
file1.txt
file2.txt
file3.txt
file10.txt
file20.txt
```

Natural path sorting also provides the following features:

- **Leading zeros:** Numerically equivalent values are grouped together, with shorter representations appearing first. For example: `file1`, `file01`, `file001`.
- **Case-insensitive:** Uppercase and lowercase letters are treated as equivalent during comparison.
- **Unicode normalization:** Canonically equivalent Unicode characters are normalized before comparison.
- **Unicode decimal digits:** Decimal digits from different writing systems are recognized and compared numerically. For example, the Persian digit `۵` is treated as the number `5`.

#### Examples

Sort by path, then by modification time:

```bash
psk --sort path --sort modified
```

Sort by size in descending order:

```bash
psk --sort size --sort-rev
```

Sort by depth, then by path, then by access time:

```bash
psk --sort depth --sort path --sort accessed
```

Use natural path sorting:

```bash
psk --sort natpath
```

Use natural path sorting followed by descending modification time:

```bash
psk --sort natpath --sort modified --sort-rev
```

> **Note:** Access times depend on filesystem and operating system behavior. Filesystems may restrict or skip access-time updates through options such as `relatime`, `noatime`, or `nodiratime`. Consequently, access-time sorting may not always reflect the exact time of the most recent access. This behavior is determined by the filesystem, not by `pseek`.

### Details

Display additional metadata next to result paths. This option accepts an optional field name and can be repeated to select multiple fields.

- **Without this option:** No additional metadata is displayed.
- **`--details` without a value:** Displays all available metadata fields.
- **`--details FIELD`:** Displays only the specified field.
- **Multiple values:** Repeat the option to display multiple selected fields.

Available fields:

| Field | Description |
|---|---|
| `size` | File size. Directory sizes are omitted because calculating their total size requires scanning their contents. Uses binary (IEC) units such as KiB, MiB, and GiB (1 KiB = 1,024 bytes). |
| `modified` | Last modification time of the file or directory itself, displayed in the system's local time zone. |
| `accessed` | Last recorded access time. For directories, this generally refers to when their contents were last listed or read. |
| `depth` | Path depth. For archive entries, displayed as `(archive_depth, entry_depth)`, representing the containing archive's filesystem depth and the entry's depth within the archive hierarchy, respectively. |
| `matches` | Number of recorded content matches. Only applicable to content search results. |

**Examples:**

Display all metadata fields:

```bash
psk query --details
```

Display only file sizes:

```bash
psk query --details size
```

Display file sizes and modification times:

```bash
psk query --details size --details modified
```

Display selected fields using explicit assignment:

```bash
psk --details=size --details=accessed query
```

The special value `all` can also be used explicitly:

```bash
psk query --details=all
```

**Additional notes:**

- Directories do not display a size because their total contents are not calculated.
- Modification and access times may be unavailable for some archive entries, depending on the archive format and the metadata stored in it.
- Access times may be inaccurate or outdated depending on filesystem settings, such as `relatime`, `noatime`, or `nodiratime`.
- Symbolic link targets do not have a filesystem traversal depth in the same way as their original paths, so their depth may be unavailable.
- Match counts may be `0` when match positions are not calculated, such as fuzzy search.
- Unavailable or inapplicable values are displayed as `—`.

## Requirements

* Python `3.10+`
* `unrar`, `bsdtar`, `unar` or `7zip` for the [rarfile](https://pypi.org/project/rarfile/) library to support searching inside `.rar` files (optional)
