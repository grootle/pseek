import json
import re
from bisect import bisect_left, bisect_right
from pathlib import Path

import click
from lark import Lark, Transformer
from rapidfuzz import fuzz

from ..utils import compile_regex

WORD_PATTERN = re.compile(r'\w+', re.UNICODE)


class WordIndex:
    def __init__(self, text: str):
        words = tuple(WORD_PATTERN.finditer(text))

        self.starts = tuple(word.start() for word in words)
        self.ends = tuple(word.end() for word in words)

        self._ranges_cache = {}

    def span_to_word_range(
        self,
        term: 'TermNode',
        spans: tuple[tuple[int, int], ...]
    ) -> tuple[tuple[int, int], ...]:
        """
        Convert character spans to inclusive word-index ranges.

        Example:
            text = "hello123world"
            span = (5, 8)  # "123"
            result = (0, 0)
        """

        if term not in self._ranges_cache:
            ranges = []

            for span in spans:
                start, end = span
    
                # First word whose end is greater than span.start
                first = bisect_right(self.ends, start)
    
                # Last word whose start is less than span.end
                last = bisect_left(self.starts, end) - 1
    
                if first <= last:
                    ranges.append((first, last))
                    continue
    
                # The span contains no word character.
                # For example chars such as ! . , - >.
                # Treat it as a position between words.
                anchor = bisect_right(self.ends, start)
                ranges.append((anchor, anchor))

            self._ranges_cache[term] = tuple(ranges)

        return self._ranges_cache[term]


class EvalContext:
    def __init__(self, text: str | Path):
        self.text = text

        self._spans_cache: dict[
            TermNode,
            tuple[tuple[int, int], ...]
        ] = {}

        self._proximity_spans_cache = {}

        self._word_index: str | None = None
        self._word_text: WordIndex | None = None

    def spans_for(
        self,
        term: 'TermNode'
    ) -> tuple[tuple[int, int], ...]:
        if term not in self._spans_cache:
            self._spans_cache[term] = term.find_spans(self.text)

        return self._spans_cache[term]

    def word_index_for(self, text: str) -> WordIndex:
        if self._word_index is None or self._word_text != text:
            self._word_text = text
            self._word_index = WordIndex(text)

        return self._word_index

    def proximity_spans(
        self,
        node: 'ProximityNode',
    ) -> tuple[
        tuple[tuple[int, int], ...],
        tuple[tuple[int, int], ...],
    ]:
        """
        Time Complexity: O(L * R)

        - L: Number of matches on the left
        - R: Number of matches on the right
        """

        if node in self._proximity_spans_cache:
            return self._proximity_spans_cache[node]

        left_text = node.left.get_text(self.text)
        right_text = node.right.get_text(self.text)

        # Both operands must refer to the same text.
        if left_text != right_text:
            raise ValueError(
                'NEAR/BEFORE operands must use the same text representation.'
            )

        # Calculate spans only once and cache them.
        left_spans = self.spans_for(node.left)
        right_spans = self.spans_for(node.right)

        if not left_spans or not right_spans:
            result = ((), ())
            self._proximity_spans_cache[node] = result
            return result

        word_index = self.word_index_for(left_text)

        left_ranges = word_index.span_to_word_range(
            node.left,
            left_spans,
        )

        right_ranges = word_index.span_to_word_range(
            node.right,
            right_spans,
        )

        left_used = set()
        right_used = set()

        for i, (left_span, left_range) in enumerate(
            zip(left_spans, left_ranges)
        ):
            for j, (right_span, right_range) in enumerate(
                zip(right_spans, right_ranges)
            ):
                # BEFORE requires actual character ordering.
                if (
                    isinstance(node, BeforeNode)
                    and left_span[1] > right_span[0]
                ):
                    continue

                # Calculate distance between word ranges.
                a_start, a_end = left_range
                b_start, b_end = right_range

                if a_end < b_start:
                    distance = b_start - a_end
                elif b_end < a_start:
                    distance = a_start - b_end
                else:
                    distance = 0

                if distance < node.min_words:
                    continue

                if (
                    node.max_words is not None
                    and distance > node.max_words
                ):
                    continue

                # This pair satisfies the proximity condition.
                left_used.add(i)
                right_used.add(j)

        result = (
            tuple(left_spans[i] for i in sorted(left_used)),
            tuple(right_spans[j] for j in sorted(right_used)),
        )

        self._proximity_spans_cache[node] = result

        return result


class ExprNode:
    """Base class for expression tree nodes"""

    has_proximity = False

    def evaluate(self, text: str) -> bool:
        raise NotImplementedError

    def evaluate_with_context(self, context: EvalContext) -> bool:
        return self.evaluate(context.text)


class TermNode(ExprNode):
    """Node representing a single search term"""
    def __init__(
        self,
        term: str,
        regex: bool,
        whole_word: bool,
        case_sensitive: bool,
        fuzzy: bool,
        fuzzy_level: int | None,
        full_path: bool,
        whole_line: bool
    ):
        self.raw_term = term
        self.term_lower = term.lower()
        self.regex = regex
        self.whole_word = whole_word
        self.case_sensitive = case_sensitive
        self.fuzzy = fuzzy
        self.fuzzy_level = fuzzy_level
        self.full_path = full_path
        self.whole_line = whole_line

        if not fuzzy:
            flags = 0 if case_sensitive else re.IGNORECASE  # Adjust case sensitivity

            # Build the regex pattern
            if not regex:
                term = re.escape(term)  # Escape if not regex
                # Apply whole-word matching only if not using regex (or if desired behavior is defined)
                if whole_word and not whole_line:
                    term = r'\b' + term + r'\b'

            self.pattern = compile_regex(term, flags)  # Precompile the regex pattern for performance

    def get_text(self, text: str | Path) -> str:
        if isinstance(text, Path):
            return str(text) if self.full_path else text.name
        return text

    def evaluate(self, text: str | Path) -> bool:
        text = self.get_text(text)

        text_cmp = text if self.case_sensitive else text.lower()
        term = self.raw_term if self.case_sensitive else self.term_lower

        if not self.fuzzy:
            # Use substring search for more speed
            if not self.regex and not self.whole_word:
                if self.whole_line:
                    return term == text_cmp
                return term in text_cmp

            return bool(self.pattern.search(text)) \
                if not self.whole_line \
                else bool(self.pattern.fullmatch(text))

        if self.whole_line:
            score = fuzz.ratio(term, text_cmp)
            return score >= self.fuzzy_level

        if self.whole_word:
            return any(
                fuzz.ratio(
                    term,
                    match.group() if self.case_sensitive
                    else match.group().lower()
                ) >= self.fuzzy_level
                for match in WORD_PATTERN.finditer(text)
            )

        # Use the correct method depending on the len of str
        # to increase accuracy and avoid illogical matching.
        if len(text_cmp) > len(term):
            score = fuzz.partial_ratio(term, text_cmp)
        else:
            score = fuzz.ratio(term, text_cmp)

        return score >= self.fuzzy_level

    def get_binary_pattern(self):
        """
        Return a safe byte pattern for mmap pre-filtering

        The pre-filter must never produce false negatives.
        Only exact, case-sensitive literal searches are supported.
        It's only used as a fast pre-filter; the actual match is
        still performed on decoded text.
        """

        # Binary pattern is not supported for fuzzy matching.
        # Regex may behave differently in bytes.
        # Unicode case-insensitive matching can't safely
        # be reproduced with a bytes pattern.
        if (
            self.fuzzy
            or self.whole_word
            or not self.case_sensitive
            or self.regex
        ):
            return None

        return self.raw_term.encode('utf-8')

    def find_spans(
        self,
        text: str | Path
    ) -> tuple[tuple[int, int], ...]:
        """Return all matching spans relative to the effective text"""

        text = self.get_text(text)

        if self.fuzzy:
            # Whole-line fuzzy matching
            if self.whole_line:
                text_cmp = text if self.case_sensitive else text.lower()
                term = self.raw_term if self.case_sensitive else self.term_lower

                if fuzz.ratio(term, text_cmp) >= self.fuzzy_level:
                    return ((0, len(text)),)

                return ()

            # Whole-word fuzzy matching
            if self.whole_word:
                term = (
                    self.raw_term
                    if self.case_sensitive
                    else self.term_lower
                )

                return tuple(
                    match.span()
                    for match in WORD_PATTERN.finditer(text)
                    if fuzz.ratio(
                        term,
                        match.group() if self.case_sensitive
                        else match.group().lower()
                    ) >= self.fuzzy_level
                )

            # Partial fuzzy search has no reliable spans
            return ()

        if self.whole_line:
            match = self.pattern.fullmatch(text)
            return (
                (match.span(),)
                if match and match.start() != match.end()
                else ()
            )

        return tuple(
            match.span()
            for match in self.pattern.finditer(text)
        )


class NotNode(ExprNode):
    """Node representing logical NOT"""

    def __init__(self, child: ExprNode):
        self.child = child
        self.has_proximity = child.has_proximity

    def evaluate(self, text: str) -> bool:
        return not self.child.evaluate(text)

    def evaluate_with_context(self, context: EvalContext) -> bool:
        return not self.child.evaluate_with_context(context)


class AndNode(ExprNode):
    """Node representing logical AND"""

    def __init__(self, left: ExprNode, right: ExprNode):
        self.left = left
        self.right = right

        self.has_proximity = (
            left.has_proximity or right.has_proximity
        )

    def evaluate(self, text: str) -> bool:
        return self.left.evaluate(text) and self.right.evaluate(text)

    def evaluate_with_context(self, context: EvalContext) -> bool:
        return (
            self.left.evaluate_with_context(context)
            and self.right.evaluate_with_context(context)
        )


class OrNode(ExprNode):
    """Node representing logical OR"""

    def __init__(self, left: ExprNode, right: ExprNode):
        self.left = left
        self.right = right

        self.has_proximity = (
            left.has_proximity or right.has_proximity
        )

    def evaluate(self, text: str) -> bool:
        return self.left.evaluate(text) or self.right.evaluate(text)

    def evaluate_with_context(self, context: EvalContext) -> bool:
        return (
            self.left.evaluate_with_context(context)
            or self.right.evaluate_with_context(context)
        )


class ProximityNode(ExprNode):
    has_proximity = True

    def __init__(
        self,
        left: TermNode,
        right: TermNode,
        min_words: int,
        max_words: int | None,
    ):
        self.left = left
        self.right = right
        self.min_words = min_words
        self.max_words = max_words

    def evaluate(self, text: str | Path) -> bool:
        return self.evaluate_with_context(EvalContext(text))

    def evaluate_with_context(self, context: EvalContext) -> bool:
        """
        Time Complexity: Almost O(L log R)

        - L: Number of matches on the left
        - R: Number of matches on the right
        """

        left_text = self.left.get_text(context.text)
        right_text = self.right.get_text(context.text)

        # Both operands must refer to the same text.
        if left_text != right_text:
            raise ValueError(
                'NEAR/BEFORE operands must use the same text representation.'
            )

        # Calculate spans only once and cache them.
        left_spans = context.spans_for(self.left)
        right_spans = context.spans_for(self.right)

        if not left_spans or not right_spans:
            return False

        word_index = context.word_index_for(left_text)

        left_ranges = word_index.span_to_word_range(
            self.left,
            left_spans,
        )

        right_ranges = word_index.span_to_word_range(
            self.right,
            right_spans,
        )

        return self.check_distance(
            left_spans,
            right_spans,
            left_ranges,
            right_ranges,
        )

    def check_distance(
        self,
        left_spans,
        right_spans,
        left_ranges,
        right_ranges,
    ) -> bool:
        raise NotImplementedError


class NearNode(ProximityNode):
    def check_distance(
        self,
        left_spans,
        right_spans,
        left_ranges,
        right_ranges,
    ) -> bool:
        if not left_ranges or not right_ranges:
            return False

        right_starts = [start for start, _ in right_ranges]
        right_ends = [end for _, end in right_ranges]

        for left_start, left_end in left_ranges:
            # 1. Overlapping word ranges -> distance 0
            if self.min_words == 0:
                index = bisect_left(right_ends, left_start)

                if (
                    index < len(right_ranges)
                    and right_starts[index] <= left_end
                ):
                    return True

            # 2. Right match is after left match
            lower = left_end + self.min_words
            index = bisect_left(right_starts, lower)

            if index < len(right_ranges) and (
                self.max_words is None
                or right_starts[index] <= left_end + self.max_words
            ):
                return True

            # 3. Right match is before left match
            upper = left_start - self.min_words

            if self.max_words is None:
                index = bisect_right(right_ends, upper) - 1

                if index >= 0:
                    return True
            else:
                lower = left_start - self.max_words
                index = bisect_left(right_ends, lower)

                if (
                    index < len(right_ranges)
                    and right_ends[index] <= upper
                ):
                    return True

        return False


class BeforeNode(ProximityNode):
    def check_distance(
        self,
        left_spans,
        right_spans,
        left_ranges,
        right_ranges,
    ) -> bool:
        if not left_spans or not right_spans:
            return False

        right_char_starts = [start for start, _ in right_spans]
        right_word_starts = [start for start, _ in right_ranges]

        for (_, left_end), (_, left_last_word) in zip(
            left_spans, left_ranges
        ):
            # Only consider right matches that start after
            # the left match has finished.
            after_index = bisect_left(
                right_char_starts,
                left_end
            )

            if after_index == len(right_spans):
                continue

            # Minimum allowed word position
            lower = left_last_word + self.min_words

            index = bisect_left(
                right_word_starts,
                lower,
                lo=after_index
            )

            if index >= len(right_spans):
                continue

            # Check maximum allowed distance
            if (
                self.max_words is None
                or right_word_starts[index]
                <= left_last_word + self.max_words
            ):
                return True

        return False


# Lark grammar for parsing logical expressions
query_grammar = r"""
?start: expr

?expr: or_expr

?or_expr: and_expr
        | or_expr OR and_expr -> or_expr

?and_expr: not_expr
         | and_expr AND not_expr -> and_expr

?not_expr: NOT not_expr -> not_expr
         | proximity_expr

?proximity_expr: term NEAR_OP term   -> near_expr
               | term BEFORE_OP term -> before_expr
               | term

?term: PREFIXED_STRING -> prefixed_string
     | ESCAPED_STRING  -> string
     | "(" expr ")"

AND.3: /(?i:and)(?![A-Za-z0-9_])/
OR.3: /(?i:or)(?![A-Za-z0-9_])/
NOT.3: /(?i:not)(?![A-Za-z0-9_])/

NEAR_OP.3: /(?i:near)\/(?:\d+:\d*|:\d+|\d+)(?![A-Za-z0-9_])/

BEFORE_OP.3: /(?i:before)(?:\/(?:\d+:\d*|:\d+|\d+))?(?![A-Za-z0-9_\/])/

PREFIXED_STRING: /[rcwfpl]+"([^"\\]|\\.)*"/

%import common.ESCAPED_STRING
%import common.WS
%ignore WS
"""

QUERY_PARSER = Lark(query_grammar, parser='lalr')


def decode_expr_string(token: str, regex: bool = False) -> str:
    """
    Decode a quoted expression string.

    Normal strings use JSON-style escaping.
    """
    if not regex:
        return json.loads(token)

    # Keep regex escapes such as \b, \d, and \w intact
    return token[1:-1]


def parse_proximity_operator(
    operator: str,
) -> tuple[str, int, int | None]:
    name, separator, spec = operator.partition('/')
    kind = name.lower()

    if not separator:
        if kind == 'before':
            return kind, 0, None

        raise ValueError(
            'NEAR requires an explicit distance, e.g. NEAR/3.'
        )

    if ':' not in spec:
        # Exact distance: BEFORE/3
        distance = int(spec)
        return kind, distance, distance

    lower, upper = spec.split(':', 1)

    # BEFORE/:3 -> min=0, max=3
    min_words = int(lower) if lower else 0

    # BEFORE/3: -> min=3, max=None
    max_words = int(upper) if upper else None

    if max_words is not None and max_words < min_words:
        raise ValueError(
            f'Invalid proximity range: {operator}. '
            'Maximum distance cannot be smaller than minimum distance.'
        )

    return kind, min_words, max_words


class TreeToExpr(Transformer):
    """Transform parsed tree into expression tree (ExprNode subclasses)"""

    def __init__(self, fuzzy_level):
        super().__init__()
        self.fuzzy_level = fuzzy_level

    def string(self, s):
        """ Match normal quoted string: "foo" """
        term = decode_expr_string(str(s[0]))
        return TermNode(
            term,
            False,
            False,
            False,
            False,
            None,
            False,
            False
        )

    def prefixed_string(self, s):
        """Transform a prefixed search term"""
        text = str(s[0])  # e.g., 'rc"pattern"'

        quote_index = text.index('"')
        prefix = text[:quote_index]

        if len(prefix) != len(set(prefix)):
            raise ValueError(f'Duplicate prefix flag: {prefix}')
        if 'r' in prefix and 'f' in prefix:
            raise ValueError('Regex and fuzzy prefixes cannot be combined.')
        if 'r' in prefix and 'w' in prefix:
            raise ValueError(
                'Regex and whole-word prefixes cannot be combined. '
                'To use whole-word matching in regex, use \\b: r"\\btext\\b"'
            )

        quoted = text[quote_index:]

        is_regex = 'r' in prefix
        content = decode_expr_string(quoted, is_regex)

        return TermNode(
            content,
            regex=is_regex,
            whole_word='w' in prefix,
            case_sensitive='c' in prefix,
            fuzzy='f' in prefix,
            fuzzy_level=self.fuzzy_level,
            full_path='p' in prefix,
            whole_line='l' in prefix
        )

    def _make_proximity(self, args, expected_kind: str):
        left = args[0]
        operator = str(args[1])
        right = args[-1]

        # TODO: Support logical expressions such as: ("foo" and "bar") before "baz".
        # Proximity operands must be simple terms.
        if not isinstance(left, TermNode) or not isinstance(right, TermNode):
            raise ValueError(  # noqa: TRY004
                'NEAR and BEFORE operands must be individual search terms. '
                'Logical expressions cannot be used as proximity operands.'
            )

        kind, min_words, max_words = parse_proximity_operator(operator)

        if kind != expected_kind:
            raise ValueError(f'Invalid operator: {operator}')

        for term in (left, right):
            if term.fuzzy and not term.whole_word:
                raise ValueError(
                    'Fuzzy terms used with NEAR or BEFORE '
                    "must use the whole-word prefix 'w'."
                )

            # A whole-line match does not have a useful local position
            # for proximity calculations.
            if term.whole_line:
                raise ValueError(
                    'Whole-line terms cannot be used with NEAR or BEFORE.'
                )

        node_class = NearNode if kind == 'near' else BeforeNode

        return node_class(
            left,
            right,
            min_words,
            max_words,
        )

    def near_expr(self, args):
        return self._make_proximity(args, 'near')

    def before_expr(self, args):
        return self._make_proximity(args, 'before')

    def and_expr(self, args):
        return AndNode(args[0], args[-1])

    def or_expr(self, args):
        return OrNode(args[0], args[-1])

    def not_expr(self, args):
        return NotNode(args[-1])


def parse_query_expression(config) -> ExprNode | None:
    """
    Function to parse the query and return expression tree.
    If expr is False, treat the whole query as a single term.
    """

    if config.query is None:
        return None

    if not config.expr:
        return TermNode(
            config.query,
            config.regex,
            config.word,
            config.case_sensitive,
            config.fuzzy,
            config.fuzzy_level,
            config.full_path,
            config.line
        )

    # Otherwise, parse using Lark
    try:
        tree = QUERY_PARSER.parse(config.query)
        return TreeToExpr(config.fuzzy_level).transform(tree)
    except Exception as e:  # noqa: BLE001
        click.echo(click.style('Query parser error:\n\n', fg='red') + str(e))
        raise click.exceptions.Exit(1)


def find_term_matches(
    node: TermNode,
    text: str | Path,
    offset: int,
    context: EvalContext | None = None,
    spans_override: tuple[tuple[int, int], ...] | None = None,
) -> list[tuple[int, int]]:
    """Find matching spans for a single term"""

    if isinstance(text, Path):
        text = node.get_text(text)
        # Calculate number of chars that come before name of file or dir
        offset -= len(text)

    if spans_override is not None:
        spans = spans_override
    elif context is not None:
        spans = context.spans_for(node)
    else:
        spans = node.find_spans(text)

    return [
        (start + offset, end + offset)
        for start, end in spans
    ]


def evaluate_with_matches(
    node: ExprNode,
    text: str | Path,
    offset: int,
    context: EvalContext | None = None,
    positive: bool = True,
) -> tuple[bool, list[tuple[int, int]]]:
    """
    Evaluate an expression and collect spans from successful positive branches

    Args:
        node: Expression tree node
        text: Text to search
        offset: Offset added to returned match positions,
            because when name is combined with parent path,
            matches values change
        positive: Whether the current expression is evaluated
            in a positive or negated context

    Returns:
        A tuple of (matched, matching_spans).
    """

    if isinstance(node, TermNode):
        matched = node.evaluate(text)

        # A negated term can make an expression true by its
        # absence, but it does not provide a span to highlight
        if not positive:
            return not matched, []

        if not matched:
            return False, []

        return True, find_term_matches(
            node,
            text,
            offset,
            context,
        )

    if isinstance(node, ProximityNode):
        if context is None:
            raise RuntimeError(
                'Proximity evaluation requires an EvalContext.'
            )

        left_spans, right_spans = context.proximity_spans(node)

        matched = bool(left_spans and right_spans)

        if not positive:
            return not matched, []

        if not matched:
            return False, []

        left_matches = find_term_matches(
            node.left,
            text,
            offset,
            context,
            spans_override=left_spans,
        )

        right_matches = find_term_matches(
            node.right,
            text,
            offset,
            context,
            spans_override=right_spans,
        )

        return True, left_matches + right_matches

    if isinstance(node, NotNode):
        # NOT reverses the polarity of its child
        return evaluate_with_matches(
            node.child,
            text,
            offset,
            context,
            not positive,
        )

    if isinstance(node, (AndNode, OrNode)):
        is_and = isinstance(node, AndNode)

        # Negation reverses the operator.
        # AND becomes OR, and OR becomes AND (De Morgan's law):
        # NOT (A AND B) = NOT A OR NOT B
        # NOT (A OR B)  = NOT A AND NOT B
        # The equality checks whether the original and effective operators match.
        effective_and = is_and == positive

        left_matched, left_matches = evaluate_with_matches(
            node.left,
            text,
            offset,
            context,
            positive,
        )

        if effective_and:
            # Both operands must match
            if not left_matched:
                return False, []

            right_matched, right_matches = evaluate_with_matches(
                node.right,
                text,
                offset,
                context,
                positive,
            )

            if not right_matched:
                return False, []

            return True, left_matches + right_matches

        # OR: evaluate both branches to collect all
        # successful matches.
        right_matched, right_matches = evaluate_with_matches(
            node.right,
            text,
            offset,
            context,
            positive,
        )

        matched = left_matched or right_matched

        if not matched:
            return False, []

        matches = []

        if left_matched:
            matches.extend(left_matches)

        if right_matched:
            matches.extend(right_matches)

        return True, matches

    raise TypeError(f'Unsupported expression node: {type(node).__name__}')


def find_matches(
    expr: ExprNode,
    text: str | Path,
    context: EvalContext | None = None,
    offset: int = 0,
) -> list[tuple[int, int]]:
    """Find spans that contribute to a successful expression"""

    if expr is None:
        return []

    matched, matches = evaluate_with_matches(
        expr,
        text,
        offset,
        context,
    )

    # Remove duplicate ranges
    return list(dict.fromkeys(matches)) if matched else []
