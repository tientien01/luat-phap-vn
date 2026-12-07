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
      className="sticky bottom-0 bg-white px-6 pt-4 pb-3"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <div className="mx-auto flex max-w-[720px] items-end gap-2 rounded-lg border border-input bg-white py-2 pr-2 pl-3.5 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-focus">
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
          className="max-h-40 flex-1 resize-none border-0 py-0.5 [field-sizing:content] focus:outline-none"
        />
        <button
          type="submit"
          aria-label={t.send}
          disabled={!q.trim()}
          className="ease size-9 rounded-md bg-primary text-lg text-white hover:bg-primary-hover disabled:opacity-50"
        >
          ↑
        </button>
      </div>
      <p className="mx-auto mt-1.5 max-w-[720px] text-center text-xs text-muted">{t.hint}</p>
    </form>
  );
}
