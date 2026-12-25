import { useState } from "react";
import { t } from "../strings";

export function Composer({ onAsk }: { onAsk: (q: string) => void }) {
  const [q, setQ] = useState("");
  const submit = () => {
    if (!q.trim()) return;
    onAsk(q.trim());
    setQ("");
  };
  return (
    <form
      className="flex-none bg-white px-4 pt-3 pb-3 sm:px-6"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      {/* focus darkens this border instead of drawing the ring (DESIGN.md, Page 5) */}
      <div className="ease mx-auto flex max-w-[768px] items-end gap-2 rounded-[28px] border border-input bg-white py-1.5 pr-1.5 pl-5 focus-within:border-primary focus-within:shadow-[inset_0_0_0_1px_var(--color-primary)]">
        <textarea
          aria-label={t.questionLabel}
          placeholder={t.placeholder}
          value={q}
          maxLength={1000}
          rows={1}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault(); // Vietnamese IMEs compose with Enter: skip those
              submit();
            }
          }}
          className="max-h-40 min-w-0 flex-1 resize-none self-center border-0 bg-transparent py-1.5 [field-sizing:content] outline-none placeholder:text-muted"
        />
        <button
          type="submit"
          aria-label={t.send}
          disabled={!q.trim()}
          className="ease size-11 flex-none rounded-full bg-primary text-lg text-white hover:bg-primary-hover disabled:opacity-50"
        >
          ↑
        </button>
      </div>
      <p className="mx-auto mt-2 max-w-[768px] text-center text-[0.8125rem] text-muted">{t.disclaimer}</p>
    </form>
  );
}
