// Values shared by several components.

export const LANGUAGES = [
  { value: 'java', label: 'Java' },
  { value: 'python', label: 'Python' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'cpp', label: 'C++' },
];

export const LANGUAGE_LABELS = Object.fromEntries(LANGUAGES.map((l) => [l.value, l.label]));

// Technical honesty: shown under every result and in the footer.
export const DISCLAIMER =
  'This tool provides heuristic-based complexity estimates and AI-assisted explanations. ' +
  'It does not guarantee mathematically exact complexity analysis for every possible program.';
