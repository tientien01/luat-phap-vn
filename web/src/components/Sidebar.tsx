import { t } from "../strings";

export function Sidebar({
  recent,
  onNew,
  onAsk,
}: {
  recent: string[];
  onNew: () => void;
  onAsk: (q: string) => void;
}) {
  return (
    <div className="flex h-full flex-col gap-5 border-r border-line bg-surface px-4 py-5">
      <div className="px-2 text-xl font-semibold text-primary">{t.brand}</div>
      <button
        type="button"
        onClick={onNew}
        className="ease rounded-md bg-primary px-3 py-2 text-left font-medium text-white hover:bg-primary-hover"
      >
        {t.newChat}
      </button>
      {recent.length > 0 && (
        <nav aria-label={t.nav}>
          <h2 className="mx-2 mb-1.5 text-xs font-medium tracking-wider text-muted uppercase">{t.recent}</h2>
          <ul>
            {recent.map((q) => (
              <li key={q}>
                <button
                  type="button"
                  onClick={() => onAsk(q)}
                  className="ease block w-full truncate rounded-md px-2 py-1.5 text-left text-sm hover:bg-chip"
                >
                  {q}
                </button>
              </li>
            ))}
          </ul>
        </nav>
      )}
    </div>
  );
}
