import { LANGUAGES } from '../constants';

// Controlled <select>: the parent owns the value, this component only reports changes.
function LanguageSelector({ value, onChange, disabled }) {
  return (
    <div className="field">
      <label htmlFor="language">Programming language</label>
      <select id="language" value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled}>
        <option value="" disabled>Select a language</option>
        {LANGUAGES.map((lang) => (
          <option key={lang.value} value={lang.value}>{lang.label}</option>
        ))}
      </select>
    </div>
  );
}

export default LanguageSelector;
