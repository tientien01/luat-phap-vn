import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { sendFeedback } from "../lib/api";
import { t } from "../strings";
import { ThumbIcon } from "./icons";

/** "Hữu ích" is sent at once; "Chưa hữu ích" opens an optional comment (SPEC §10). */
export function Feedback({ traceId }: { traceId: string }) {
  const [rating, setRating] = useState<1 | -1 | null>(null);
  const [comment, setComment] = useState("");
  const send = useMutation({
    mutationFn: (r: 1 | -1) => sendFeedback(traceId, r, r === -1 ? comment.trim() || undefined : undefined),
  });
  const locked = send.isPending || send.isSuccess;
  const thumb = (v: 1 | -1, label: string) => (
    <button
      type="button"
      aria-label={label}
      aria-pressed={rating === v}
      disabled={locked}
      onClick={() => {
        setRating(v);
        if (v === 1) send.mutate(1);
        else send.reset();
      }}
      className={`ease flex size-9 items-center justify-center rounded-lg ${
        rating === v ? "bg-chip text-primary" : "text-muted enabled:hover:bg-surface enabled:hover:text-primary"
      }`}
    >
      <ThumbIcon down={v === -1} filled={rating === v} />
    </button>
  );
  return (
    <div className="mt-3">
      <div className="-ml-2 flex items-center gap-0.5">
        {thumb(1, t.helpful)}
        {thumb(-1, t.notHelpful)}
        <span role="status" className="ml-2 text-table text-muted">
          {send.isSuccess && t.thanks}
        </span>
        {send.isError && <span className="text-table text-danger">{t.error}</span>}
      </div>
      {rating === -1 && !send.isSuccess && (
        <form
          className="mt-2 flex flex-col items-start gap-2.5"
          onSubmit={(e) => {
            e.preventDefault();
            send.mutate(-1);
          }}
        >
          <label className="w-full text-table text-muted">
            {t.commentLabel}
            <textarea
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              maxLength={2000}
              rows={2}
              className="mt-1.5 block w-full rounded-xl border border-input px-3.5 py-2.5 text-ink"
            />
          </label>
          <button
            type="submit"
            disabled={send.isPending}
            className="ease h-10 rounded-full bg-primary px-5 text-table font-medium text-white hover:bg-primary-hover"
          >
            {t.sendFeedback}
          </button>
        </form>
      )}
    </div>
  );
}
