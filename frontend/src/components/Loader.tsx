export function Loader({ text = "Загрузка..." }: { text?: string }) {
  return (
    <div className="loader" role="status">
      <span className="loader-spinner" aria-hidden="true" />
      <span>{text}</span>
    </div>
  );
}
