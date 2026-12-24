export function LoadingState({ label = "Chargement…" }: { label?: string }) {
  return (
    <div className="sc-loading" role="status">
      <span className="sr-only">{label}</span>
      <div aria-hidden="true">
        <b />
        {[80, 64, 72].map((w) => (
          <div key={w}>
            <i />
            <span style={{ width: w + "%" }} />
            <em />
          </div>
        ))}
      </div>
    </div>
  );
}
