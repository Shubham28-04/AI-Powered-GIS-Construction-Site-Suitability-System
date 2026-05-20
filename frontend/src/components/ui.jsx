export function PageShell({ eyebrow, title, description, actions, children }) {
  return (
    <section className="page-shell">
      <header className="page-shell__header">
        <div>
          <p className="eyebrow">{eyebrow}</p>
          <h1 className="page-shell__title">{title}</h1>
          {description ? <p className="page-shell__description">{description}</p> : null}
        </div>
        {actions ? <div className="page-shell__actions">{actions}</div> : null}
      </header>
      {children}
    </section>
  );
}

export function Panel({ title, description, actions, children }) {
  return (
    <section className="panel">
      <div className="panel__header">
        <div>
          <h2 className="panel__title">{title}</h2>
          {description ? <p className="panel__description">{description}</p> : null}
        </div>
        {actions}
      </div>
      {children}
    </section>
  );
}

export function MetricCard({ label, value, note, tone = "default" }) {
  return (
    <div className={`metric-card metric-card--${tone}`}>
      <p className="metric-card__label">{label}</p>
      <p className="metric-card__value">{value}</p>
      <p className="metric-card__note">{note}</p>
    </div>
  );
}

export function Button({ children, variant = "primary", className = "", ...props }) {
  return (
    <button {...props} className={`button button--${variant} ${className}`.trim()}>
      {children}
    </button>
  );
}

export function Input({ label, hint, ...props }) {
  return (
    <label className="field">
      <span className="field__label">{label}</span>
      <input {...props} className="field__input" />
      {hint ? <span className="field__hint">{hint}</span> : null}
    </label>
  );
}

export function Textarea({ label, hint, ...props }) {
  return (
    <label className="field">
      <span className="field__label">{label}</span>
      <textarea {...props} className="field__input field__input--textarea" />
      {hint ? <span className="field__hint">{hint}</span> : null}
    </label>
  );
}

export function Select({ label, children, ...props }) {
  return (
    <label className="field">
      <span className="field__label">{label}</span>
      <select {...props} className="field__input">
        {children}
      </select>
    </label>
  );
}

export function Tag({ children, tone = "default" }) {
  return <span className={`tag tag--${tone}`}>{children}</span>;
}

export function EmptyState({ title, description }) {
  return (
    <div className="empty-state">
      <p className="empty-state__title">{title}</p>
      <p className="empty-state__description">{description}</p>
    </div>
  );
}
