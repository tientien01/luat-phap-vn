import { type ReactNode, useRef, useState } from "react";
import type { Conversation } from "../lib/history";
import { MAX_NAME } from "../lib/history";
import { t } from "../strings";
import { HistoryIcon, Logo, PencilIcon, PlusIcon, SidebarIcon, TrashIcon } from "./icons";

const iconButton =
  "ease flex size-11 flex-none items-center justify-center rounded-lg text-primary hover:bg-chip";

type Props = {
  rail: boolean;
  history: Conversation[];
  currentId: string;
  onRail: (rail: boolean) => void;
  onNew: () => void;
  onOpen: (c: Conversation) => void;
  onRename: (id: string, name: string) => void;
  onDelete: (id: string) => void;
};

function Item({ c, current, onOpen, onRename, onDelete }: { c: Conversation; current: boolean } & Pick<
  Props,
  "onOpen" | "onRename" | "onDelete"
>) {
  const [mode, setMode] = useState<"view" | "rename" | "delete">("view");
  const [name, setName] = useState(c.name);
  const open = useRef<HTMLButtonElement>(null);
  const back = () => {
    setMode("view");
    requestAnimationFrame(() => open.current?.focus());
  };
  if (mode === "rename") {
    return (
      <li>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (name.trim()) onRename(c.id, name.trim());
            back();
          }}
        >
          <input
            autoFocus
            aria-label={t.renameLabel}
            value={name}
            maxLength={MAX_NAME}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key !== "Escape") return;
              e.stopPropagation();
              back();
            }}
            onBlur={() => setMode("view")}
            className="w-full rounded-lg border border-input bg-white px-2.5 py-2 text-table"
          />
        </form>
      </li>
    );
  }
  if (mode === "delete") {
    const act = "ease min-h-8 rounded-md px-3 text-table font-medium";
    return (
      <li className="rounded-lg bg-white px-3 py-2 text-table">
        <p className="mb-1.5">{t.removeAsk}</p>
        <button
          type="button"
          autoFocus
          onClick={() => {
            onDelete(c.id);
            document.getElementById("new-chat")?.focus(); // this button is gone
          }}
          className={`${act} bg-danger text-white`}>
          {t.removeYes}
        </button>{" "}
        <button type="button" onClick={back} className={`${act} hover:bg-chip`}>
          {t.cancel}
        </button>
      </li>
    );
  }
  const small =
    "ease flex size-8 flex-none items-center justify-center rounded-md text-muted hover:bg-white hover:text-primary";
  return (
    <li className={`group ease flex items-center rounded-lg pr-1 ${current ? "bg-selected" : "hover:bg-chip"}`}>
      <button
        ref={open}
        type="button"
        title={c.name}
        aria-current={current || undefined}
        onClick={() => onOpen(c)}
        className={`min-w-0 flex-1 truncate rounded-lg px-3 py-2 text-left text-table ${current ? "font-medium" : ""}`}
      >
        {c.name}
      </button>
      {/* shown on hover or focus with a mouse, always on a touch screen */}
      <span className="flex w-0 overflow-hidden group-focus-within:w-auto group-focus-within:overflow-visible group-hover:w-auto [@media(hover:none)]:w-auto">
        <button
          type="button"
          aria-label={t.rename(c.name)}
          onClick={() => {
            setName(c.name);
            setMode("rename");
          }}
          className={small}
        >
          <PencilIcon />
        </button>
        <button type="button" aria-label={t.remove(c.name)} onClick={() => setMode("delete")} className={small}>
          <TrashIcon />
        </button>
      </span>
    </li>
  );
}

export function Sidebar({ rail, history, currentId, onRail, onNew, onOpen, onRename, onDelete }: Props) {
  const button = (label: string, icon: ReactNode, onClick: () => void) => (
    <button type="button" aria-label={label} title={label} onClick={onClick} className={iconButton}>
      {icon}
    </button>
  );
  if (rail) {
    return (
      <div className="flex h-full w-16 flex-col items-center gap-2 bg-surface px-2.5 py-3">
        <div className="flex h-11 items-center">
          <Logo />
        </div>
        {button(t.expand, <SidebarIcon />, () => onRail(false))}
        {button(t.newChat, <PlusIcon />, onNew)}
        {button(t.recent, <HistoryIcon />, () => onRail(false))}
      </div>
    );
  }
  return (
    <div className="flex h-full w-[260px] flex-col gap-4 bg-surface px-3.5 pt-3 pb-4">
      <div className="flex items-center gap-2.5 pl-1.5">
        <Logo />
        <span className="flex-1 text-xl font-semibold text-primary">{t.brand}</span>
        <span className="hidden lg:block">{button(t.collapse, <SidebarIcon />, () => onRail(true))}</span>
      </div>
      <button
        id="new-chat"
        type="button"
        onClick={onNew}
        className="ease h-11 flex-none rounded-lg bg-primary text-table font-medium text-white hover:bg-primary-hover"
      >
        {t.newChat}
      </button>
      {history.length > 0 && (
        <nav aria-labelledby="recent" className="-mx-1 min-h-0 flex-1 overflow-y-auto px-1">
          <h2 id="recent" className="px-3 pb-1.5 text-sm text-muted">{t.recent}</h2>
          <ul className="space-y-0.5">
            {history.map((c) => (
              <Item
                key={c.id}
                c={c}
                current={c.id === currentId}
                onOpen={onOpen}
                onRename={onRename}
                onDelete={onDelete}
              />
            ))}
          </ul>
        </nav>
      )}
      <p className="mt-auto px-3 text-[0.8125rem] leading-snug text-muted">{t.about}</p>
    </div>
  );
}
