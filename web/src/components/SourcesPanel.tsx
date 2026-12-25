import { useEffect, useRef } from "react";
import type { Citation } from "../lib/citations";
import { formatDate } from "../lib/format";
import { t } from "../strings";

export function SourcesPanel({
  citations,
  others,
  n,
  onSelect,
  onClose,
}: {
  citations: Citation[];
  others: string[]; // other sanctions for the same violation, verbatim
  n: number;
  onSelect: (n: number) => void;
  onClose: () => void;
}) {
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", esc);
    return () => document.removeEventListener("keydown", esc);
  }, [onClose]);
  // keyboard users land in the panel (WCAG 2.4.3); Escape returns to the chip
  useEffect(() => panel.current?.focus(), [n]);
  const c = citations[n - 1];
  if (!c) return null;
  return (
    <aside
      ref={panel}
      tabIndex={-1}
      aria-label={t.sources}
      className="fixed inset-x-0 bottom-0 z-20 max-h-[70vh] overflow-auto rounded-t-xl border-t border-line bg-white px-6 py-5 shadow-[0_-4px_16px_rgb(0_0_0/0.08)] lg:static lg:max-h-none lg:w-[400px] lg:flex-none lg:rounded-none lg:border-t-0 lg:border-l lg:shadow-none"
    >
      <header className="mb-4 flex items-center justify-between">
        <h2 className="text-base font-semibold">{t.sources}</h2>
        <button type="button" aria-label={t.close} onClick={onClose} className="text-xl leading-none text-muted">
          ×
        </button>
      </header>
      <p className="text-[0.8125rem] text-muted">
        {t.citation(n)} · {c.document_title}
      </p>
      <h3 className="mt-0.5 mb-1 font-semibold text-primary">{c.path}</h3>
      {c.valid_from && (
        <span
          className={`mb-3 inline-block rounded px-1.5 text-xs ${c.valid_to ? "bg-surface text-muted" : "bg-ok-bg text-ok"}`}
        >
          {c.valid_to
            ? t.validUntil(formatDate(c.valid_from), formatDate(c.valid_to))
            : t.validNow(formatDate(c.valid_from))}
        </span>
      )}
      <blockquote className="font-serif text-[0.9375rem] leading-[1.75] whitespace-pre-wrap">{c.content}</blockquote>
      {others.length > 0 && (
        <section className="mt-5">
          <h4 className="mb-1 text-[0.8125rem] font-semibold">{t.otherPenaltiesHeading}</h4>
          {others.map((text) => (
            <blockquote key={text} className="mb-3 font-serif text-[0.9375rem] leading-[1.75]">{text}</blockquote>
          ))}
        </section>
      )}
      {citations.length > 1 && (
        <div className="mt-6 border-t border-line pt-3">
          {citations.map(
            (o, i) =>
              i + 1 !== n && (
                <button
                  key={i}
                  type="button"
                  onClick={() => onSelect(i + 1)}
                  className="block w-full py-2 text-left text-sm"
                >
                  <span className="mr-1.5 font-medium text-primary">{i + 1}</span>
                  {o.path}
                </button>
              ),
          )}
        </div>
      )}
    </aside>
  );
}
