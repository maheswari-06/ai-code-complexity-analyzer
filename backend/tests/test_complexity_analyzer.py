"""Unit tests for the rule-based analyzer (no network, no database)."""
import unittest

from services.complexity_analyzer import (COMPLEXITY_RANKING, Complexity, analyze_code,
                                          strip_comments_and_strings, get_profile, max_complexity)

# (name, language, source code, expected time, expected space)
CASES = [
    ("python single loop", "python", "def f(a):\n    s = 0\n    for x in a:\n        s += x\n    return s\n", "O(n)", "O(1)"),
    ("python nested loops", "python", "for i in range(n):\n    for j in range(n):\n        print(i, j)\n", "O(n²)", "O(1)"),
    ("python triple loops", "python", "for i in range(n):\n    for j in range(n):\n        for k in range(n):\n            x += 1\n", "O(n³)", "O(1)"),
    ("python halving loop", "python", "while n > 1:\n    n = n // 2\n", "O(log n)", "O(1)"),
    ("python constant loop", "python", "for i in range(10):\n    total += i\n", "O(1)", "O(1)"),
    ("python binary search", "python", "def bs(a, t):\n    lo, hi = 0, len(a) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if a[mid] == t:\n            return mid\n        elif a[mid] < t:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n", "O(log n)", "O(1)"),
    ("python fibonacci", "python", "def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n", "O(2^n)", "O(n)"),
    ("python memoized fibonacci", "python", "from functools import lru_cache\n@lru_cache(None)\ndef fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n", "O(n)", "O(n)"),
    ("python factorial", "python", "def fact(n):\n    if n <= 1:\n        return 1\n    return n * fact(n - 1)\n", "O(n)", "O(n)"),
    ("python recursive binary search", "python", "def bs(a, t, lo, hi):\n    if lo > hi:\n        return -1\n    mid = (lo + hi) // 2\n    if a[mid] == t:\n        return mid\n    if a[mid] < t:\n        return bs(a, t, mid + 1, hi)\n    return bs(a, t, lo, mid - 1)\n", "O(log n)", "O(log n)"),
    ("python comprehension pairs", "python", "pairs = [(a, b) for a in xs for b in xs]\n", "O(n²)", "O(n²)"),
    ("python loop only in comment/string", "python", "# for i in range(n): for j in range(n)\ntext = 'for while'\n", "O(1)", "O(1)"),
    ("python sort inside loop", "python", "for i in range(n):\n    s = sorted(a)\n", "O(n² log n)", "O(n)"),
    ("java nested loops", "java", "class A { void f(int n) { for (int i = 0; i < n; i++) { for (int j = 0; j < n; j++) { sum += i * j; } } } }", "O(n²)", "O(1)"),
    ("java loops without braces", "java", "for (int i = 0; i < n; i++)\n  for (int j = 0; j < n; j++)\n    sum += i * j;", "O(n²)", "O(1)"),
    ("java doubling loop", "java", "for (int i = 1; i < n; i *= 2) { count++; }", "O(log n)", "O(1)"),
    ("java do-while halving", "java", "do { n = n / 2; } while (n > 1);", "O(log n)", "O(1)"),
    ("java binary search", "java", "int bs(int[] a, int t) { int left = 0, right = a.length - 1; while (left <= right) { int mid = (left + right) / 2; if (a[mid] == t) return mid; else if (a[mid] < t) left = mid + 1; else right = mid - 1; } return -1; }", "O(log n)", "O(1)"),
    ("java fibonacci", "java", "static int fib(int n) { if (n <= 1) return n; return fib(n - 1) + fib(n - 2); }", "O(2^n)", "O(n)"),
    ("java merge sort", "java", "void mergeSort(int[] a, int l, int r) { if (l < r) { int mid = (l + r) / 2; mergeSort(a, l, mid); mergeSort(a, mid + 1, r); merge(a, l, mid, r); } }\nvoid merge(int[] a, int l, int m, int r) { int[] L = new int[m - l + 1]; for (int i = 0; i < L.length; i++) L[i] = a[l + i]; }", "O(n log n)", "O(n)"),
    ("java quick sort", "java", "void quickSort(int[] a, int low, int high) { if (low < high) { int pi = partition(a, low, high); quickSort(a, low, pi - 1); quickSort(a, pi + 1, high); } }\nint partition(int[] a, int low, int high) { for (int j = low; j < high; j++) { } return 0; }", "O(n log n)", "O(log n)"),
    ("cpp nested loops", "cpp", "int main() { for (int i = 0; i < n; i++) { for (int j = 0; j < n; j++) { cnt++; } } }", "O(n²)", "O(1)"),
    ("cpp sort", "cpp", "sort(v.begin(), v.end());", "O(n log n)", "O(n)"),
    ("cpp 2d vector", "cpp", "vector<vector<int>> dp(n, vector<int>(m)); for (int i = 0; i < n; i++) dp[i][0] = 1;", "O(n)", "O(n²)"),
    ("javascript nested loops", "javascript", "function f(arr) { for (let i = 0; i < arr.length; i++) { for (const x of arr) { console.log(x); } } }", "O(n²)", "O(1)"),
    ("javascript nested forEach", "javascript", "arr.forEach(a => { arr.forEach(b => { console.log(a, b); }); });", "O(n²)", "O(1)"),
    ("javascript arrow fibonacci", "javascript", "const fib = (n) => { if (n < 2) return n; return fib(n - 1) + fib(n - 2); };", "O(2^n)", "O(n)"),
    ("javascript constant work", "javascript", "const x = 1 + 2; console.log(x);", "O(1)", "O(1)"),
]


class ComplexityAnalyzerTests(unittest.TestCase):
    def test_expected_estimates(self):
        for name, language, code, expected_time, expected_space in CASES:
            with self.subTest(name):
                result = analyze_code(language, code)
                self.assertEqual(result.time.label(), expected_time)
                self.assertEqual(result.space.label(), expected_space)

    def test_ranking_order(self):
        keys = [c.sort_key for c in COMPLEXITY_RANKING]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(max_complexity(Complexity("poly", 2), Complexity("exp", 2)).label(), "O(2^n)")

    def test_comments_and_strings_are_blanked(self):
        cleaned = strip_comments_and_strings('x = "for (;;)" # while True\n', get_profile("python"))
        self.assertNotIn("for", cleaned)
        self.assertNotIn("while", cleaned)

    def test_confidence_is_never_claimed_as_proof(self):
        result = analyze_code("python", "for i in range(n):\n    pass\n")
        self.assertIn("not a mathematical proof", result.confidence_note)

    def test_unsupported_language(self):
        with self.assertRaises(ValueError):
            analyze_code("ruby", "puts 1")


if __name__ == "__main__":
    unittest.main()
