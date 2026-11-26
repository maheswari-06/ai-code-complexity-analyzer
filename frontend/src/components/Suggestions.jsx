// A titled bullet list. Used for both "Performance issues" and "Optimization suggestions".
function Suggestions({ title, items, emptyMessage }) {
  return (
    <section className="card">
      <h3>{title}</h3>
      {items && items.length > 0 ? (
        <ul className="bullet-list">
          {items.map((item, index) => (
            <li key={index}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="muted">{emptyMessage}</p>
      )}
    </section>
  );
}

export default Suggestions;
