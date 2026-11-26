// role="status" lets screen readers announce the message when it appears.
function Loading({ message = 'Analyzing your code...' }) {
  return (
    <div className="loading" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

export default Loading;
