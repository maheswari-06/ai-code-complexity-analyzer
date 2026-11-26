// Sample programs for the "Try an example" buttons. The first line of each is what the analyzer sees.
// Expected estimates (from the rule-based analyzer) are listed in the comments for demos.
export const EXAMPLES = [
  // O(n²) time, O(1) space
  {
    id: 'nested-loops',
    label: 'Nested loops',
    language: 'java',
    code: `public class PairSum {
    // Counts pairs whose sum equals target
    static int countPairs(int[] nums, int target) {
        int count = 0;
        for (int i = 0; i < nums.length; i++) {
            for (int j = i + 1; j < nums.length; j++) {
                if (nums[i] + nums[j] == target) {
                    count++;
                }
            }
        }
        return count;
    }
}
`,
  },
  // O(log n) time, O(1) space
  {
    id: 'binary-search',
    label: 'Binary search',
    language: 'python',
    code: `def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        elif items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
`,
  },
  // O(2^n) time, O(n) space
  {
    id: 'fibonacci',
    label: 'Recursive Fibonacci',
    language: 'javascript',
    code: `function fibonacci(n) {
  if (n <= 1) return n;
  return fibonacci(n - 1) + fibonacci(n - 2);
}
`,
  },
  // O(n log n) time, O(n) space
  {
    id: 'merge-sort',
    label: 'Merge sort',
    language: 'java',
    code: `public class MergeSort {
    static void mergeSort(int[] a, int left, int right) {
        if (left >= right) return;
        int mid = (left + right) / 2;
        mergeSort(a, left, mid);
        mergeSort(a, mid + 1, right);
        merge(a, left, mid, right);
    }

    static void merge(int[] a, int left, int mid, int right) {
        int[] temp = new int[right - left + 1];
        int i = left, j = mid + 1, k = 0;
        while (i <= mid && j <= right) {
            temp[k++] = (a[i] <= a[j]) ? a[i++] : a[j++];
        }
        while (i <= mid) temp[k++] = a[i++];
        while (j <= right) temp[k++] = a[j++];
        for (int p = 0; p < temp.length; p++) a[left + p] = temp[p];
    }
}
`,
  },
  // O(log n) time, O(1) space
  {
    id: 'doubling-loop',
    label: 'Doubling loop',
    language: 'cpp',
    code: `#include <iostream>

int countSteps(int n) {
    int steps = 0;
    for (int i = 1; i < n; i *= 2) {
        steps++;
    }
    return steps;
}
`,
  },
  // O(n³) time, O(n²) space
  {
    id: 'matrix',
    label: 'Triple nested loops',
    language: 'python',
    code: `def multiply(a, b, n):
    result = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            for k in range(n):
                result[i][j] += a[i][k] * b[k][j]
    return result
`,
  },
];
