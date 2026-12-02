export default function AlertBanner({
  type = "info",
  title,
  message,
  action,
  onClose,
}) {
  if (!message && !title) return null;

  return (
    <div className={`alert alert-${type}`} role={type === "error" ? "alert" : "status"}>
      <div className="stack-sm" style={{ gap: 4, flex: 1 }}>
        {title && <strong>{title}</strong>}
        {message && <div>{message}</div>}
        {action && <div style={{ marginTop: 6 }}>{action}</div>}
      </div>
      {onClose && (
        <button
          type="button"
          className="alert-close"
          onClick={onClose}
          aria-label="Zamknij komunikat"
        >
          ×
        </button>
      )}
    </div>
  );
}
