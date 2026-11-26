"""
services/complexity_analyzer.py - Layer 1: rule-based (heuristic) static analysis.

Responsibility
    Estimate time and space complexity of a code snippet WITHOUT executing it
    and WITHOUT any AI. The output is later handed to Gemini as context.

How it works (pipeline)
    1. strip_comments_and_strings : blank out comments/strings so keywords inside
       them are not mistaken for code (offsets are preserved).
    2. extract loops              : find for/while/do loops, callbacks (.forEach)
       and Python comprehensions, then arrange them in a nesting tree.
    3. classify each loop         : constant-bound (O(1)), halving/doubling
       (O(log n)), binary-search pattern (O(log n)), otherwise linear (O(n)).
    4. extract functions          : find self-calls -> recursion analysis.
    5. combine candidates         : nested loops multiply, the dominant (highest
       ranked) candidate becomes the estimate.
    6. space analysis             : recursion depth, allocations, growing
       collections.

Adding a language
    Create a LanguageProfile and register it in LANGUAGE_PROFILES. If the
    language uses braces or indentation for blocks, no other code changes.

LIMITATIONS (also shown to the user - technical honesty)
    * Heuristics on text, not a parser: no AST, no type information.
    * The input size is always assumed to be "n"; loops bounded by several
      different variables (n, m) are all treated as n.
    * Cost of library calls (other than a few known ones like sort) is unknown.
    * Recursion is classified by looking at call arguments (n-1, n/2, mid ...);
      unusual recursion can be misclassified.
    * Average/amortized behaviour (quick sort, hash maps) is not distinguished
      from worst case, except for the notes we add.
    * It cannot prove anything. Treat the result as an educated estimate.
"""
import math
import re
from dataclasses import dataclass, field

# =============================================================================
# 1. COMPLEXITY VALUE OBJECT + RANKING
# =============================================================================

_SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


@dataclass(frozen=True)
class Complexity:
    """
    A complexity class of the form  n^power * (log n)^log_power  (kind="poly"),
    base^n (kind="exp") or n! (kind="fact").

    Ranking (low -> high), used by `sort_key` / max():
        O(1) < O(log n) < O(n) < O(n log n) < O(n²) < O(n³) < O(2^n) < O(n!)
    """

    kind: str = "poly"
    power: int = 0  # poly: exponent of n | exp: the base
    log_power: int = 0

    @property
    def sort_key(self) -> tuple:
        order = {"poly": 0, "exp": 1, "fact": 2}
        return (order[self.kind], self.power, self.log_power)

    def __mul__(self, other: "Complexity") -> "Complexity":
        """Nested work multiplies: n * n = n², n * log n = n log n."""
        if self.kind == "poly" and other.kind == "poly":
            return Complexity("poly", self.power + other.power, self.log_power + other.log_power)
        return self if self.sort_key >= other.sort_key else other  # exp/fact dominate

    def label(self) -> str:
        if self.kind == "fact":
            return "O(n!)"
        if self.kind == "exp":
            return f"O({self.power}^n)"
        parts = []
        if self.power == 1:
            parts.append("n")
        elif self.power >= 2:
            parts.append("n" + str(self.power).translate(_SUPERSCRIPT))
        if self.log_power == 1:
            parts.append("log n")
        elif self.log_power >= 2:
            parts.append("log" + str(self.log_power).translate(_SUPERSCRIPT) + " n")
        return f"O({' '.join(parts)})" if parts else "O(1)"


def max_complexity(*items: Complexity) -> Complexity:
    return max(items, key=lambda c: c.sort_key)


O_1 = Complexity("poly", 0, 0)
O_LOG_N = Complexity("poly", 0, 1)
O_N = Complexity("poly", 1, 0)
O_N_LOG_N = Complexity("poly", 1, 1)
O_N2 = Complexity("poly", 2, 0)
O_N3 = Complexity("poly", 3, 0)
O_FACTORIAL = Complexity("fact")

# Canonical order, exposed for documentation / tests.
COMPLEXITY_RANKING = [O_1, O_LOG_N, O_N, O_N_LOG_N, O_N2, O_N3, Complexity("exp", 2), O_FACTORIAL]


# =============================================================================
# 2. LANGUAGE PROFILES (everything language-specific lives here)
# =============================================================================

def _rx(*patterns: str) -> tuple:
    return tuple(re.compile(p) for p in patterns)


@dataclass(frozen=True)
class LanguageProfile:
    name: str
    block_style: str  # "braces" or "indent"
    line_comment: str
    block_comment: tuple | None
    string_quotes: str
    triple_quotes: bool = False
    callback_loops: tuple = ()  # method names that iterate, e.g. forEach
    supports_arrow_functions: bool = False
    sort_patterns: tuple = ()
    growth_patterns: tuple = ()  # calls that grow a collection
    alloc_1d: tuple = ()  # allocations proportional to n
    alloc_2d: tuple = ()  # allocations proportional to n²
    linear_lookup_patterns: tuple = ()  # possibly O(n) operations
    string_concat_patterns: tuple = ()


_NOT_NUMBER = r"(?!\d+\s*[\]),])"  # size argument that is not a plain literal

JAVA_PROFILE = LanguageProfile(
    name="java", block_style="braces", line_comment="//", block_comment=("/*", "*/"),
    string_quotes="\"'", callback_loops=("forEach",),
    sort_patterns=_rx(r"\bArrays\s*\.\s*sort\s*\(", r"\bCollections\s*\.\s*sort\s*\(", r"\.\s*sort\s*\("),
    growth_patterns=_rx(r"\.\s*(?:add|put|offer|push|append|addLast|addFirst)\s*\("),
    alloc_1d=_rx(r"\bnew\s+\w+(?:<[^>]*>)?\s*\[\s*(?!\d+\s*\])[^\]]+\]", r"\.toCharArray\s*\(", r"\.split\s*\(",
                 r"\bArrays\s*\.\s*copyOf(?:Range)?\s*\(", r"\.clone\s*\("),
    alloc_2d=_rx(r"\bnew\s+\w+(?:<[^>]*>)?\s*\[\s*(?!\d+\s*\])[^\]]+\]\s*\[\s*(?!\d+\s*\])[^\]]*\]"),
    linear_lookup_patterns=_rx(r"\.\s*(?:contains|indexOf|remove)\s*\("),
    string_concat_patterns=_rx(r"\+=\s*[\"']", r"=\s*\w+\s*\+\s*[\"']"),
)

CPP_PROFILE = LanguageProfile(
    name="cpp", block_style="braces", line_comment="//", block_comment=("/*", "*/"),
    string_quotes="\"'",
    sort_patterns=_rx(r"\b(?:std\s*::\s*)?(?:stable_)?sort\s*\("),
    growth_patterns=_rx(r"\.\s*(?:push_back|emplace_back|insert|push|emplace)\s*\(", r"\+=\s*[\"']"),
    alloc_1d=_rx(r"\bnew\s+\w+(?:<[^>]*>)?\s*\[\s*(?!\d+\s*\])[^\]]+\]",
                 r"\bvector\s*<[^;()<]*?>\s*\w+\s*\(\s*(?!\d+\s*[),])[A-Za-z_(]"),
    alloc_2d=_rx(r"\bvector\s*<\s*vector\s*<[^;()]*?>\s*>\s*\w+\s*\(\s*(?!\d+\s*[),])",
                 r"\bnew\s+\w+\s*\[\s*(?!\d+\s*\])[^\]]+\]\s*\[\s*(?!\d+\s*\])[^\]]*\]"),
    linear_lookup_patterns=_rx(r"\b(?:std\s*::\s*)?find\s*\(", r"\.\s*erase\s*\("),
    string_concat_patterns=_rx(r"\+=\s*[\"']"),
)

JAVASCRIPT_PROFILE = LanguageProfile(
    name="javascript", block_style="braces", line_comment="//", block_comment=("/*", "*/"),
    string_quotes="\"'`",
    callback_loops=("forEach", "map", "filter", "reduce", "some", "every", "flatMap", "find"),
    supports_arrow_functions=True,
    sort_patterns=_rx(r"\.\s*sort\s*\("),
    growth_patterns=_rx(r"\.\s*(?:push|unshift)\s*\("),
    alloc_1d=_rx(r"\bnew\s+Array\s*\(\s*(?!\d+\s*\))[^)]+\)", r"\bArray\s*\.\s*from\s*\(\s*\{\s*length",
                 r"\.\s*slice\s*\(", r"\.\s*concat\s*\(", r"\[\s*\.\.\.", r"\.\s*split\s*\("),
    alloc_2d=_rx(r"\.\s*fill\s*\(\s*(?:new\s+)?Array\b", r"\bArray\s*\.\s*from\s*\([^;]*?=>\s*(?:new\s+)?Array\b"),
    linear_lookup_patterns=_rx(r"\.\s*(?:includes|indexOf|shift|splice)\s*\("),
    string_concat_patterns=_rx(r"\+=\s*[\"'`]", r"=\s*\w+\s*\+\s*[\"'`]"),
)

PYTHON_PROFILE = LanguageProfile(
    name="python", block_style="indent", line_comment="#", block_comment=None,
    string_quotes="\"'", triple_quotes=True,
    sort_patterns=_rx(r"\bsorted\s*\(", r"\.\s*sort\s*\("),
    growth_patterns=_rx(r"\.\s*(?:append|add|extend|insert|appendleft)\s*\("),
    alloc_1d=_rx(r"\[[^\[\]]*\]\s*\*\s*[A-Za-z_(]", r"\bsorted\s*\(", r"\blist\s*\(", r"\.\s*copy\s*\(",
                 r"\w\[[^\[\]\n]*:[^\[\]\n]*\]"),
    alloc_2d=_rx(r"\[\s*\[[^\[\]]*\]\s*\*\s*[A-Za-z_(][^\]]*\bfor\b"),
    linear_lookup_patterns=_rx(r"\.\s*(?:index|count|remove)\s*\(", r"\.\s*pop\s*\(\s*0\s*\)", r"\.\s*insert\s*\(\s*0\s*,"),
    string_concat_patterns=_rx(r"\+=\s*[\"']", r"=\s*\w+\s*\+\s*[\"']"),
)

LANGUAGE_PROFILES = {p.name: p for p in (JAVA_PROFILE, CPP_PROFILE, JAVASCRIPT_PROFILE, PYTHON_PROFILE)}


def get_profile(language: str) -> LanguageProfile:
    try:
        return LANGUAGE_PROFILES[language.lower()]
    except KeyError:
        raise ValueError(f"Unsupported language: {language}") from None


# =============================================================================
# 3. TEXT PREPARATION
# =============================================================================

def _blank(text: str) -> str:
    """Replace every character except newlines with a space (keeps offsets/lines)."""
    return re.sub(r"[^\n]", " ", text)


def strip_comments_and_strings(code: str, profile: LanguageProfile) -> str:
    """
    Return `code` with comments and string contents replaced by spaces.
    Same length and same line breaks as the input, so offsets stay valid.
    """
    out, i, n = [], 0, len(code)
    lc, bc = profile.line_comment, profile.block_comment
    while i < n:
        ch = code[i]
        if lc and code.startswith(lc, i):
            j = code.find("\n", i)
            j = n if j == -1 else j
            out.append(" " * (j - i))
            i = j
        elif bc and code.startswith(bc[0], i):
            j = code.find(bc[1], i + len(bc[0]))
            j = n if j == -1 else j + len(bc[1])
            out.append(_blank(code[i:j]))
            i = j
        elif profile.triple_quotes and code.startswith(('"""', "'''"), i):
            quote = code[i:i + 3]
            j = code.find(quote, i + 3)
            j = n if j == -1 else j + 3
            out.append(_blank(code[i:j]))
            i = j
        elif ch in profile.string_quotes:
            j = i + 1
            while j < n:
                c = code[j]
                if c == "\\":
                    j += 2
                    continue
                if c == ch or (c == "\n" and ch != "`"):
                    break
                j += 1
            j = min(j, n)
            closed = j < n and code[j] == ch
            out.append(ch + _blank(code[i + 1:j]) + (ch if closed else ""))
            i = j + 1 if closed else j
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def find_matching(text: str, open_idx: int) -> int:
    """Index of the bracket that closes the one at `open_idx` (or -1)."""
    open_ch = text[open_idx]
    close_ch = {"(": ")", "{": "}", "[": "]"}[open_ch]
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == open_ch:
            depth += 1
        elif text[i] == close_ch:
            depth -= 1
            if depth == 0:
                return i
    return -1


def _skip_ws(text: str, pos: int) -> int:
    while pos < len(text) and text[pos].isspace():
        pos += 1
    return pos


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _split_lines(text: str) -> tuple[list[str], list[int]]:
    lines = text.split("\n")
    offsets, pos = [], 0
    for line in lines:
        offsets.append(pos)
        pos += len(line) + 1
    return lines, offsets


# =============================================================================
# 4. LOOPS
# =============================================================================

@dataclass
class LoopNode:
    kind: str  # for | while | do | callback | comprehension
    start: int
    end: int
    line: int
    header: str
    builds_collection: bool = False  # python [x for ...] creates a list
    parent: "LoopNode | None" = field(default=None, repr=False)
    children: list = field(default_factory=list, repr=False)
    own_text: str = ""  # loop text minus nested loops
    factor: Complexity = O_N
    reason: str = "iterates over the input"


def _body_end(text: str, pos: int) -> int:
    """End offset of a loop body that starts at `pos` ({ block or one statement)."""
    if pos >= len(text):
        return -1
    if text[pos] == "{":
        close = find_matching(text, pos)
        return close + 1 if close != -1 else -1
    paren = brace = 0
    for i in range(pos, len(text)):
        c = text[i]
        if c in "([":
            paren += 1
        elif c in ")]":
            paren -= 1
        elif c == "{":
            brace += 1
        elif c == "}":
            brace -= 1
            if brace <= 0 and paren <= 0:
                return i + 1
        elif c == ";" and paren <= 0 and brace <= 0:
            return i + 1
    return len(text)


def _extract_brace_loops(text: str, profile: LanguageProfile) -> list[LoopNode]:
    loops = []
    for m in re.finditer(r"\b(for|while)\s*\(", text):
        open_idx = m.end() - 1
        close_idx = find_matching(text, open_idx)
        if close_idx == -1:
            continue
        pos = _skip_ws(text, close_idx + 1)
        if m.group(1) == "while" and pos < len(text) and text[pos] == ";":
            continue  # tail of a do-while (handled below) or an empty loop
        end = _body_end(text, pos)
        if end == -1:
            continue
        loops.append(LoopNode(m.group(1), m.start(), end, _line_of(text, m.start()),
                              text[m.start():close_idx + 1]))
    for m in re.finditer(r"\bdo\b\s*(?=\{)", text):  # do { ... } while (cond);
        brace = m.end()
        close = find_matching(text, brace)
        if close == -1:
            continue
        after = _skip_ws(text, close + 1)
        header, end = "", close + 1
        if text.startswith("while", after):
            w_open = text.find("(", after)
            w_close = find_matching(text, w_open) if w_open != -1 else -1
            if w_close != -1:
                header, end = text[after:w_close + 1], w_close + 1
        loops.append(LoopNode("do", m.start(), end, _line_of(text, m.start()), header))
    for name in profile.callback_loops:  # arr.forEach(...), arr.map(...)
        for m in re.finditer(r"\.\s*" + name + r"\s*\(", text):
            close = find_matching(text, m.end() - 1)
            if close != -1:
                loops.append(LoopNode("callback", m.start(), close + 1, _line_of(text, m.start()), ""))
    return loops


_PY_LOOP_RE = re.compile(r"^[ \t]*(?:async[ \t]+)?(for|while)\b[^\n]*:")


def _enclosing_bracket(line: str, pos: int) -> str:
    depth = {")": 0, "]": 0, "}": 0}
    pairs = {"(": ")", "[": "]", "{": "}"}
    for k in range(pos - 1, -1, -1):
        c = line[k]
        if c in depth:
            depth[c] += 1
        elif c in pairs:
            if depth[pairs[c]] == 0:
                return c
            depth[pairs[c]] -= 1
    return ""


def _extract_indent_loops(text: str) -> list[LoopNode]:
    lines, offsets = _split_lines(text)
    indents = [len(l) - len(l.lstrip(" \t")) for l in lines]
    loops = []
    for idx, line in enumerate(lines):
        m = _PY_LOOP_RE.match(line)
        if not m:
            continue
        last = idx
        if not line[line.rfind(":") + 1:].strip():  # body on following lines
            for j in range(idx + 1, len(lines)):
                if not lines[j].strip():
                    continue
                if indents[j] <= indents[idx]:
                    break
                last = j
        loops.append(LoopNode(m.group(1), offsets[idx] + indents[idx], offsets[last] + len(lines[last]),
                              idx + 1, line.strip()))
    for idx, line in enumerate(lines):  # comprehensions: [f(x) for x in xs for y in ys]
        for m in re.finditer(r"\bfor\b", line):
            if line[:m.start()].strip() in ("", "async"):
                continue  # this is a loop statement, handled above
            bracket = _enclosing_bracket(line, m.start())
            loops.append(LoopNode("comprehension", offsets[idx] + m.start(), offsets[idx] + len(line),
                                  idx + 1, line[m.start():], builds_collection=bracket in ("[", "{")))
    return loops


def _build_loop_tree(loops: list[LoopNode], text: str) -> None:
    """Fill parent/children using offset containment, then compute own_text."""
    loops.sort(key=lambda l: (l.start, -l.end))
    stack: list[LoopNode] = []
    for loop in loops:
        while stack and not (stack[-1].start <= loop.start and loop.end <= stack[-1].end):
            stack.pop()
        if stack:
            loop.parent = stack[-1]
            stack[-1].children.append(loop)
        stack.append(loop)
    for loop in loops:
        chars = list(text[loop.start:loop.end])
        for child in loop.children:
            for k in range(child.start - loop.start, child.end - loop.start):
                if chars[k] != "\n":
                    chars[k] = " "
        loop.own_text = "".join(chars)


# ---- loop classification ----------------------------------------------------

_CONST_RANGE_RE = re.compile(r"range\(\s*\d+\s*(?:,\s*\d+\s*){0,2}\)")
_CONST_FOR_RE = re.compile(
    r"for\s*\(\s*(?:[A-Za-z_][\w:<>]*\s+)*(\w+)\s*=\s*-?\d+\s*;\s*\1\s*(?:<=|>=|<|>|!=)\s*-?\d+\s*;")
_HALVING_RES = (
    re.compile(r"\b(\w+)\s*(?:/|//|>>>|>>)=\s*\d+"),                 # n /= 2, n >>= 1
    re.compile(r"\b(\w+)\s*=\s*\1\s*(?:/|//|>>>|>>)\s*\d+"),         # n = n / 2
)
_DOUBLING_RES = (
    re.compile(r"\b(\w+)\s*(?:\*|<<)=\s*\d+"),                       # i *= 2
    re.compile(r"\b(\w+)\s*=\s*\1\s*(?:\*|<<)\s*\d+"),               # i = i * 2
    re.compile(r"\b(\w+)\s*=\s*\d+\s*\*\s*\1\b"),                    # i = 2 * i
)
_MID_CALC_RE = re.compile(r"\b(?:mid|middle|m)\b\s*=[^=\n][^\n;]*?(?:/\s*2|//\s*2|>>>?\s*1)")
_BOUND_UPDATE_RE = re.compile(
    r"\b(?:left|lo|low|l|start|right|hi|high|r|end)\b\s*=\s*(?:mid|middle|m)\b")


def _is_constant_bound(header: str) -> bool:
    return bool(_CONST_RANGE_RE.search(header) or _CONST_FOR_RE.search(header))


def _classify_loop(loop: LoopNode, profile: LanguageProfile) -> None:
    own, header = loop.own_text, loop.header
    if _is_constant_bound(header):
        loop.factor, loop.reason = O_1, "has constant bounds"
        return
    # Halving/doubling only changes the iteration count for while/do and C-style for(;;).
    can_be_log = loop.kind in ("while", "do") or (loop.kind == "for" and ";" in header)
    if not can_be_log:
        return
    if _MID_CALC_RE.search(own) and _BOUND_UPDATE_RE.search(own):
        loop.factor, loop.reason = O_LOG_N, "matches a binary-search pattern (mid computed, bounds moved to mid)"
        return
    for pattern, verb in [(p, "halved") for p in _HALVING_RES] + [(p, "multiplied") for p in _DOUBLING_RES]:
        for m in pattern.finditer(own):
            if re.search(r"\b" + re.escape(m.group(1)) + r"\b", header):  # variable controls the loop
                loop.factor = O_LOG_N
                loop.reason = f"loop variable '{m.group(1)}' is repeatedly {verb}"
                return


def _deepest_loop_at(loops: list[LoopNode], offset: int) -> LoopNode | None:
    containing = [l for l in loops if l.start <= offset < l.end]
    return min(containing, key=lambda l: l.end - l.start) if containing else None


def _chain_complexity(node: LoopNode | None, lo: int = 0, hi: int = 10 ** 12) -> Complexity:
    """Product of the factors of `node` and all enclosing loops (inside [lo, hi])."""
    result = O_1
    while node is not None and node.start >= lo and node.end <= hi:
        result = result * node.factor
        node = node.parent
    return result


def _nesting_depth(node: LoopNode | None) -> int:
    depth = 0
    while node is not None:
        if node.factor != O_1:
            depth += 1
        node = node.parent
    return depth


# =============================================================================
# 5. FUNCTIONS + RECURSION
# =============================================================================

@dataclass
class FunctionInfo:
    name: str
    name_offset: int
    body_start: int
    end: int
    line: int


@dataclass
class CallSite:
    offset: int
    line: int
    args: str
    is_return: bool


_NON_FUNCTION_WORDS = {"if", "for", "while", "switch", "catch", "return", "else", "do", "try",
                       "synchronized", "sizeof", "function", "using", "typeof", "new"}
_BRACE_FUNC_RE = re.compile(
    r"\b([A-Za-z_]\w*)\s*\([^()]*\)\s*(?:const\b\s*)?(?:noexcept\b\s*)?(?:override\b\s*)?"
    r"(?:final\b\s*)?(?:throws\s+[\w.,\s]+?)?\s*\{")
_ARROW_RE = re.compile(r"\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^()]*\)|\w+)\s*=>\s*")
_FUNC_EXPR_RE = re.compile(r"\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?function\b[^(]*\([^()]*\)\s*\{")
_PY_DEF_RE = re.compile(r"^([ \t]*)(?:async[ \t]+)?def[ \t]+(\w+)\s*\(")


def _extract_functions(text: str, profile: LanguageProfile) -> list[FunctionInfo]:
    funcs: list[FunctionInfo] = []
    if profile.block_style == "indent":
        lines, offsets = _split_lines(text)
        indents = [len(l) - len(l.lstrip(" \t")) for l in lines]
        for idx, line in enumerate(lines):
            m = _PY_DEF_RE.match(line)
            if not m:
                continue
            last = idx
            for j in range(idx + 1, len(lines)):
                if not lines[j].strip():
                    continue
                if indents[j] <= indents[idx]:
                    break
                last = j
            funcs.append(FunctionInfo(m.group(2), offsets[idx] + m.start(2),
                                      offsets[idx] + len(line), offsets[last] + len(lines[last]), idx + 1))
        return funcs

    for m in _BRACE_FUNC_RE.finditer(text):
        if m.group(1) in _NON_FUNCTION_WORDS:
            continue
        brace = m.end() - 1
        close = find_matching(text, brace)
        if close != -1:
            funcs.append(FunctionInfo(m.group(1), m.start(1), brace, close, _line_of(text, m.start())))
    if profile.supports_arrow_functions:
        for m in _FUNC_EXPR_RE.finditer(text):
            brace = m.end() - 1
            close = find_matching(text, brace)
            if close != -1:
                funcs.append(FunctionInfo(m.group(1), m.start(1), brace, close, _line_of(text, m.start())))
        for m in _ARROW_RE.finditer(text):
            pos = m.end()
            if pos < len(text) and text[pos] == "{":
                end = find_matching(text, pos)
            else:  # expression body: until ';' or end of line
                end = min([i for i in (text.find(";", pos), text.find("\n", pos)) if i != -1] or [len(text)])
            if end != -1:
                funcs.append(FunctionInfo(m.group(1), m.start(1), pos, end, _line_of(text, m.start())))
    return funcs


def _find_self_calls(text: str, func: FunctionInfo) -> list[CallSite]:
    body = text[func.body_start:func.end]
    pattern = re.compile(r"(?<![\w$])" + re.escape(func.name) + r"\s*\(")
    sites = []
    for m in pattern.finditer(body):
        offset = func.body_start + m.start()
        if re.search(r"(?:def|function)\s+$", text[max(0, offset - 12):offset]):
            continue  # a nested definition, not a call
        open_idx = func.body_start + m.end() - 1
        close_idx = find_matching(text, open_idx)
        args = text[open_idx + 1:close_idx] if close_idx != -1 else ""
        line_start = text.rfind("\n", 0, offset) + 1
        is_return = bool(re.match(r"\s*(?:else\s*:?\s*)?return\b", text[line_start:offset]))
        sites.append(CallSite(offset, _line_of(text, offset), args, is_return))
    return sites


_TREE_ARG_RE = re.compile(r"(?:\.|->)\s*(?:left|right|next|children|child|parent)\b")
_HALVING_ARG_RE = re.compile(r"/\s*\d|//\s*\d|>>>?\s*\d|\b(?:mid|middle|half)\b")
_PARTITION_ARG_RE = re.compile(r"\b(?:pivot|pi|pivotIndex|partition|part|p)\b\s*[-+]\s*1|\bpivot\w*|\bpartition\w*")
_DECREMENT_ARG_RE = re.compile(r"-\s*\d+|--|\+\s*\d+|\+\+")
_MEMO_RE = re.compile(r"lru_cache|@cache\b|\bmemo\w*|\bcache\w*|\bdp\b", re.IGNORECASE)
_VISITED_RE = re.compile(r"\b(?:visited|seen)\b", re.IGNORECASE)
_TRAVERSAL_LOOP_RE = re.compile(r"children|child|neighbo[u]?rs|\badj\w*|graph|edges|\.next|\.left|\.right")


def _classify_reduction(args: str) -> str:
    if _TREE_ARG_RE.search(args):
        return "tree"
    if _HALVING_ARG_RE.search(args):
        return "halving"
    if _PARTITION_ARG_RE.search(args):
        return "partition"
    if _DECREMENT_ARG_RE.search(args):
        return "decrement"
    return "unknown"


@dataclass
class RecursionResult:
    function: str
    time: Complexity
    space: Complexity
    description: str
    notes: list = field(default_factory=list)
    confidence: str = "medium"  # "medium" or "low"
    calls: int = 1


def _local_work(func: FunctionInfo, loops: list[LoopNode], sort_sites: list[int],
                helper_costs: dict | None = None, text: str = "") -> Complexity:
    """
    Cost of the function's own (non-recursive) work: its loops, its sort calls and
    calls to other user-defined helpers (using `helper_costs`, name -> Complexity).
    """
    best = O_1
    for loop in loops:
        if func.body_start <= loop.start and loop.end <= func.end:
            best = max_complexity(best, _chain_complexity(loop, func.body_start, func.end))
    for off in sort_sites:
        if func.body_start <= off < func.end:
            chain = _chain_complexity(_deepest_loop_at(loops, off), func.body_start, func.end)
            best = max_complexity(best, chain * O_N_LOG_N)
    for name, cost in (helper_costs or {}).items():
        if name == func.name or cost == O_1:
            continue
        for m in re.finditer(r"(?<![\w$])" + re.escape(name) + r"\s*\(", text[func.body_start:func.end]):
            offset = func.body_start + m.start()
            chain = _chain_complexity(_deepest_loop_at(loops, offset), func.body_start, func.end)
            best = max_complexity(best, chain * cost)
    return best


def _analyze_recursion(func: FunctionInfo, sites: list[CallSite], text: str, loops: list[LoopNode],
                       sort_sites: list[int], helper_costs: dict) -> RecursionResult:
    """Classify one recursive function. See module docstring for limitations."""
    local = _local_work(func, loops, sort_sites, helper_costs, text)
    body = text[func.body_start:func.end]
    context = text[max(0, func.name_offset - 120):func.name_offset] + body  # includes decorators
    has_memo = bool(_MEMO_RE.search(context))
    has_visited = bool(_VISITED_RE.search(body))

    # Several `return f(...)` on different lines are alternative branches: only one runs per call.
    mutually_exclusive = all(s.is_return for s in sites) and len({s.line for s in sites}) == len(sites)
    calls = 1 if mutually_exclusive else len(sites)

    kinds = {_classify_reduction(s.args) for s in sites}
    kind_order = ["tree", "halving", "partition", "decrement", "unknown"]
    kind = next(k for k in kind_order if k in kinds)
    mixed = len(kinds) > 1
    name = func.name
    notes: list[str] = []
    confidence = "medium"

    # --- recursive call inside a loop: traversal or backtracking -----------------
    call_loops = [_deepest_loop_at(loops, s.offset) for s in sites]
    call_loops = [l for l in call_loops if l is not None and func.body_start <= l.start]
    if call_loops:
        loop_headers = " ".join(l.header for l in call_loops)
        if has_visited or has_memo or _TRAVERSAL_LOOP_RE.search(loop_headers) or kind == "tree":
            return RecursionResult(name, O_N, O_N,
                                   f"'{name}' recurses inside a loop over children/neighbours (traversal): each node is visited about once",
                                   ["n = number of nodes (+ edges for graphs)."], "medium", calls)
        return RecursionResult(name, O_FACTORIAL, O_N,
                               f"'{name}' calls itself inside a loop without memoization or a visited set (backtracking pattern)",
                               ["Backtracking such as permutations is ~O(n!); subset generation is ~O(2^n). "
                                "Treat this as a rough upper-bound estimate."], "low", calls)

    if kind == "tree":
        time = O_N * local
        space = O_N
        desc = f"'{name}' recurses on child/next nodes (tree or list traversal): about one visit per node"
        notes.append("n = number of nodes. Stack depth is the tree height (O(n) worst case, O(log n) if balanced).")
    elif kind == "halving":
        if calls == 1:
            time = local if local.power >= 1 else O_LOG_N * local
            desc = f"'{name}' makes {'a single recursive call' if len(sites) == 1 else 'one of several alternative recursive calls'} on half of the input"
        elif calls == 2:
            if local.power == 0:
                time = O_N
            elif local.power == 1:
                time = Complexity("poly", 1, local.log_power + 1)
            else:
                time = local
            desc = f"'{name}' makes two recursive calls on halves of the input (divide and conquer, T(n)=2T(n/2)+f(n))"
        else:
            exponent = math.ceil(math.log2(calls))
            time = Complexity("poly", max(exponent, local.power), 0)
            desc = f"'{name}' makes {calls} recursive calls on halves of the input"
            notes.append("With 3+ sub-problems the Master Theorem is needed; this is a rough upper-bound estimate.")
            confidence = "low"
        space = O_LOG_N
    elif kind == "partition":
        time = O_N if calls == 1 else (O_N_LOG_N if local.sort_key <= O_N.sort_key else local * O_LOG_N)
        space = O_LOG_N
        desc = f"'{name}' recurses on the two sides of a partition/pivot (quick-sort / quick-select style)"
        notes.append("This is the AVERAGE case. If the pivot is always the smallest/largest element, quick sort degrades to O(n²) time and O(n) stack.")
    else:  # decrement or unknown: input shrinks by a constant step (or we cannot tell)
        space = O_N
        if calls == 1:
            time = O_N * local
            desc = f"'{name}' calls itself once per step, shrinking the input by a constant ({'unclear step' if kind == 'unknown' else 'n-1 style'})"
        elif has_memo:
            time = O_N * local
            desc = f"'{name}' has {calls} recursive calls per step but memoization/caching was detected"
            notes.append("Memoization turns exponential recursion into roughly one computation per distinct input.")
        else:
            time = Complexity("exp", calls)
            desc = f"'{name}' makes {calls} recursive calls per step on slightly smaller inputs (overlapping sub-problems)"
            notes.append("Classic example: fibonacci(n-1) + fibonacci(n-2) is ~O(2^n) without memoization.")
        if kind == "unknown":
            confidence = "low"
            notes.append("Could not tell how the argument shrinks, so this classification may be wrong.")
    if has_memo and kind != "tree":
        space = max_complexity(space, O_N)  # the cache itself
    if mixed:
        confidence = "low"
        notes.append("Recursive calls shrink their arguments in different ways; the classification may be inaccurate.")
    return RecursionResult(name, time, space, desc, notes, confidence, calls)


# =============================================================================
# 6. RESULT + MAIN ENTRY POINT
# =============================================================================

@dataclass
class AnalysisOutput:
    language: str
    time: Complexity
    space: Complexity
    confidence_level: str
    confidence_note: str
    detected_patterns: list
    performance_issues: list
    optimization_suggestions: list
    explanation: str

    def to_dict(self) -> dict:
        return {
            "language": self.language,
            "time_complexity": self.time.label(),
            "space_complexity": self.space.label(),
            "confidence_level": self.confidence_level,
            "confidence_note": self.confidence_note,
            "detected_patterns": self.detected_patterns,
            "performance_issues": self.performance_issues,
            "optimization_suggestions": self.optimization_suggestions,
            "explanation": self.explanation,
        }


_UNBOUNDED_LOOP_RE = re.compile(r"while\s*\(\s*(?:true|1)\s*\)|while\s+True\b|for\s*\(\s*;\s*;\s*\)")


def analyze_code(language: str, source_code: str) -> AnalysisOutput:
    """Run the full rule-based pipeline and return the estimate."""
    profile = get_profile(language)
    text = strip_comments_and_strings(source_code, profile)

    # ---- loops ---------------------------------------------------------------
    loops = _extract_indent_loops(text) if profile.block_style == "indent" else _extract_brace_loops(text, profile)
    _build_loop_tree(loops, text)
    for loop in loops:
        _classify_loop(loop, profile)

    def chain_at(offset: int) -> Complexity:
        return _chain_complexity(_deepest_loop_at(loops, offset))

    def loop_depth_at(offset: int) -> int:
        return _nesting_depth(_deepest_loop_at(loops, offset))

    patterns: list[str] = []
    issues: list[str] = []
    suggestions: list[str] = []
    low_reasons: list[str] = []
    medium_reasons: list[str] = []
    time_candidates: list[Complexity] = [O_1]
    space_candidates: list[Complexity] = [O_1]

    for loop in loops:
        if loop.kind == "comprehension" and not loop.parent:
            reason_prefix = "Comprehension"
        else:
            reason_prefix = "Loop"
        chain = _chain_complexity(loop)
        time_candidates.append(chain)
        depth = _nesting_depth(loop)
        if loop.kind == "callback":
            medium_reasons.append("callback-style iteration (.forEach/.map ...) is assumed to run once per element")
        patterns.append(f"Line {loop.line}: {reason_prefix.lower()} ({loop.kind}) {loop.reason}; nesting depth {depth} -> {chain.label()}")

    # Unbounded loops
    if _UNBOUNDED_LOOP_RE.search(text):
        low_reasons.append("an unbounded loop (while true / for(;;)) was found; its iteration count depends on break conditions")
        patterns.append("Unbounded loop detected; iteration count depends on a break condition")

    # ---- sort calls ------------------------------------------------------------
    sort_sites = [m.start() for p in profile.sort_patterns for m in p.finditer(text)]
    for off in sort_sites:
        cost = chain_at(off) * O_N_LOG_N
        time_candidates.append(cost)
        patterns.append(f"Line {_line_of(text, off)}: sorting call (assumed O(n log n)) at loop depth {loop_depth_at(off)} -> {cost.label()}")
        medium_reasons.append("built-in sorting is assumed to cost O(n log n)")
        if loop_depth_at(off) >= 1:
            issues.append(f"Sorting inside a loop (line {_line_of(text, off)}) repeats an O(n log n) operation many times.")
            suggestions.append("Sort once before the loop if the data does not change between iterations.")
        space_candidates.append(O_N)  # sorting typically needs O(n) (copy or merge buffer)

    # ---- functions / recursion -------------------------------------------------
    functions = _extract_functions(text, profile)
    recursion_results: list[RecursionResult] = []
    func_cost: dict[str, Complexity] = {}
    # Pass 1: cost of each function's own loops/sorts, so helpers called from other
    # functions (e.g. merge() called by mergeSort()) are accounted for in pass 2.
    base_costs = {f.name: _local_work(f, loops, sort_sites) for f in functions}
    for func in functions:
        sites = _find_self_calls(text, func)
        if sites:
            result = _analyze_recursion(func, sites, text, loops, sort_sites, base_costs)
            recursion_results.append(result)
            func_cost[func.name] = result.time
            time_candidates.append(result.time)
            space_candidates.append(result.space)
            patterns.append(f"Line {func.line}: recursion - {result.description} -> {result.time.label()}")
            patterns.extend("   note: " + n for n in result.notes)
            medium_reasons.append("recursion is classified heuristically from call arguments")
            if result.confidence == "low":
                low_reasons.append(f"the recursion in '{func.name}' is ambiguous")
            if result.time.kind == "exp":
                issues.append(f"'{func.name}' is exponential: it recomputes the same sub-problems many times.")
                suggestions.append(f"Add memoization (dictionary / @lru_cache) or use bottom-up dynamic programming in '{func.name}'.")
            elif result.time.kind == "fact":
                issues.append(f"'{func.name}' explores a factorial/exponential search space (backtracking).")
                suggestions.append("Prune branches early (stop when a partial solution cannot succeed) or use dynamic programming if sub-problems repeat.")
        else:
            func_cost[func.name] = _local_work(func, loops, sort_sites, base_costs, text)

    # Recursion depth risk
    for r in recursion_results:
        if r.space == O_N and r.time.kind == "poly" and r.time.power <= 2 and "tree" not in r.description:
            suggestions.append(f"'{r.function}' uses O(n) stack space; for large inputs consider an iterative version to avoid stack overflow.")
            break

    # ---- calls to user functions made inside loops (simple inter-procedural step) -----
    for func in functions:
        cost = func_cost.get(func.name, O_1)
        if cost == O_1:
            continue
        for m in re.finditer(r"(?<![\w$])" + re.escape(func.name) + r"\s*\(", text):
            if m.start() == func.name_offset or func.body_start <= m.start() < func.end:
                continue  # the definition itself, or a recursive call (already analysed)
            chain = chain_at(m.start())
            if chain != O_1:
                combined = chain * cost
                time_candidates.append(combined)
                patterns.append(f"Line {_line_of(text, m.start())}: call to '{func.name}' ({cost.label()}) inside a loop -> {combined.label()}")
                if combined.sort_key >= O_N2.sort_key:
                    issues.append(f"'{func.name}' ({cost.label()}) is called inside a loop (line {_line_of(text, m.start())}), multiplying the cost.")
                break

    # ---- nested-loop issues -------------------------------------------------------
    max_depth = max((_nesting_depth(l) for l in loops), default=0)
    if max_depth >= 2:
        issues.append(f"Nested loops with depth {max_depth} make the runtime grow roughly as O(n^{max_depth}).")
        suggestions.append("Check whether a hash map/set, sorting + two pointers, or prefix sums can replace the inner loop.")
    if max_depth >= 3:
        issues.append("Triple (or deeper) nested loops become very slow for inputs larger than a few hundred elements.")

    # ---- other performance issues (only meaningful inside loops) --------------------
    for p in profile.linear_lookup_patterns:
        for m in p.finditer(text):
            if loop_depth_at(m.start()) >= 1:
                issues.append(f"Line {_line_of(text, m.start())}: a possibly linear-time operation (list/array search or removal) inside a loop can hide an extra O(n) factor.")
                suggestions.append("If this is a list/array lookup, replace it with a set or dictionary (hash-based) for O(1) average lookups.")
                medium_reasons.append("cost of library calls such as search/remove depends on the data structure used")
                break
    for p in profile.string_concat_patterns:
        for m in p.finditer(text):
            if loop_depth_at(m.start()) >= 1:
                issues.append(f"Line {_line_of(text, m.start())}: building a string with + / += inside a loop can copy the string every iteration.")
                suggestions.append("Collect the pieces in a list/StringBuilder and join them once after the loop.")
                break

    # ---- space analysis --------------------------------------------------------------
    for p in profile.alloc_2d:
        for m in p.finditer(text):
            space_candidates.append(O_N2)
            patterns.append(f"Line {_line_of(text, m.start())}: 2-D structure sized by the input -> O(n²) space")
            break
    for p in profile.alloc_1d:
        for m in p.finditer(text):
            space_candidates.append(O_N)
            patterns.append(f"Line {_line_of(text, m.start())}: array/list sized by the input or copied -> O(n) space")
            break
    seen_growth = False
    for p in profile.growth_patterns:
        for m in p.finditer(text):
            chain = chain_at(m.start())
            if chain != O_1:
                space_candidates.append(chain)
                if not seen_growth:
                    patterns.append(f"Line {_line_of(text, m.start())}: collection grows inside a loop -> {chain.label()} space")
                    seen_growth = True
    for loop in loops:
        if loop.kind == "comprehension" and loop.builds_collection and loop.factor != O_1:
            space_candidates.append(_chain_complexity(loop))

    # ---- final answer ------------------------------------------------------------------
    time = max_complexity(*time_candidates)
    space = max_complexity(*space_candidates)

    if not loops and not recursion_results and not sort_sites:
        medium_reasons.append("no loops or recursion were found, so the code was assumed to run in constant time; calls to other functions or libraries are not analysed")
        patterns.append("No loops, recursion or known expensive calls detected -> O(1)")
    if not any(f for f in recursion_results) and not issues and not suggestions:
        suggestions.append("No obvious bottleneck found by the static rules. Measure with real inputs before optimising.")

    level = "low" if low_reasons else ("medium" if medium_reasons else "high")
    note_parts = ["Heuristic estimate based on text patterns (loops, recursion, known library calls); it is not a mathematical proof."]
    reasons = low_reasons or sorted(set(medium_reasons))
    if reasons:
        note_parts.append("Caveats: " + "; ".join(reasons) + ".")
    elif level == "high":
        note_parts.append("Only plain loop nesting was involved, which this analyzer handles best.")
    confidence_note = " ".join(note_parts)

    explanation = _build_basic_explanation(time, space, loops, recursion_results, max_depth)
    return AnalysisOutput(language.lower(), time, space, level, confidence_note, patterns,
                          list(dict.fromkeys(issues)), list(dict.fromkeys(suggestions)), explanation)


def _build_basic_explanation(time: Complexity, space: Complexity, loops: list[LoopNode],
                             recursion: list[RecursionResult], max_depth: int) -> str:
    """Plain-English fallback used when Gemini is unavailable."""
    parts = [f"The rule-based analyzer estimates the time complexity as {time.label()} and the space complexity as {space.label()}."]
    if loops:
        parts.append(f"It found {len(loops)} loop(s) with a maximum nesting depth of {max_depth}. "
                     "Each level of nesting multiplies the amount of work, so deeper nesting grows much faster as the input size n increases.")
    if recursion:
        parts.append(" ".join(r.description + "." for r in recursion))
    if not loops and not recursion:
        parts.append("No loops or recursion were detected, so the code appears to do a fixed amount of work.")
    parts.append("Space complexity counts the extra memory used (new collections, recursion stack) on top of the input itself.")
    return "\n\n".join(parts)
