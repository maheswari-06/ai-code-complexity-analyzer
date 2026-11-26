import { useRef } from 'react';

const MIN_VISIBLE_LINES = 16;

// A textarea styled like a code editor, with a line-number gutter that scrolls with it.
function CodeInput({ value, onChange, disabled }) {
  const gutterRef = useRef(null);
  const lineCount = Math.max(value.split('\n').length, MIN_VISIBLE_LINES);

  function syncScroll(event) {
    if (gutterRef.current) gutterRef.current.scrollTop = event.target.scrollTop;
  }

  return (
    <div className="field">
      <label htmlFor="source-code">Source code</label>
      <div className="editor">
        <div className="editor-gutter" ref={gutterRef} aria-hidden="true">
          {Array.from({ length: lineCount }, (_, i) => (
            <div key={i}>{i + 1}</div>
          ))}
        </div>
        <textarea
          id="source-code"
          className="editor-textarea"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onScroll={syncScroll}
          disabled={disabled}
          spellCheck={false}
          wrap="off"
          placeholder="Paste or type your source code here"
        />
      </div>
    </div>
  );
}

export default CodeInput;
