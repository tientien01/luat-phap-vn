// Line icons (DESIGN.md): decoration only, the control around one has the name.
import type { ReactNode } from "react";

function Icon({ size = 22, width = 1.8, children }: { size?: number; width?: number; children: ReactNode }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={width}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="block flex-none"
    >
      {children}
    </svg>
  );
}

export const SidebarIcon = () => (
  <Icon>
    <path d="M5 4.5H19A1.5 1.5 0 0 1 20.5 6V18A1.5 1.5 0 0 1 19 19.5H5A1.5 1.5 0 0 1 3.5 18V6A1.5 1.5 0 0 1 5 4.5ZM9.5 4.5V19.5" />
  </Icon>
);
export const PlusIcon = () => (
  <Icon>
    <path d="M12 5V19M5 12H19" />
  </Icon>
);
export const HistoryIcon = () => (
  <Icon>
    <path d="M12 7.5V12L15 14M20.5 12A8.5 8.5 0 1 1 3.5 12A8.5 8.5 0 0 1 20.5 12Z" />
  </Icon>
);
export const PencilIcon = () => (
  <Icon size={16}>
    <path d="M4 20L5 15.5L16 4.5L19.5 8L8.5 19ZM13.5 7L17 10.5" />
  </Icon>
);
export const TrashIcon = () => (
  <Icon size={16}>
    <path d="M4.5 7H19.5M9.5 7V4.5H14.5V7M6.5 7L7.5 19.5H16.5L17.5 7M10.5 11V16M13.5 11V16" />
  </Icon>
);
export const ChevronIcon = ({ up }: { up: boolean }) => (
  <Icon size={18} width={2}>
    <path d={up ? "M7 14L12 9L17 14" : "M7 10L12 15L17 10"} />
  </Icon>
);
export const CheckIcon = () => (
  <Icon size={18} width={2}>
    <path d="M5 12.5L10 17.5L19 7.5" />
  </Icon>
);
export const DashIcon = () => (
  <Icon size={18} width={2}>
    <path d="M6 12H18" />
  </Icon>
);
export const ThumbIcon = ({ down = false, filled = false }: { down?: boolean; filled?: boolean }) => (
  <Icon size={20} width={1.7}>
    <path
      fill={filled ? "currentColor" : "none"}
      transform={down ? "rotate(180 12 12)" : undefined}
      d="M7 11V20H4V11ZM7 11L11 3.5C12.6 3.5 13.5 4.6 13.5 6V9H18.5C19.8 9 20.7 10.2 20.4 11.5L18.9 18C18.6 19.2 17.6 20 16.4 20H7"
    />
  </Icon>
);

/** The open law book (user decision 2026-12-25, logo D). */
export const Logo = ({ size = 32 }: { size?: number }) => (
  <svg aria-hidden="true" width={size} height={size} viewBox="0 0 64 64" className="block flex-none text-primary">
    <path
      fill="currentColor"
      d="M32 17C25 11.5 15 10.5 5 12.5V48C15 46 25 47.5 32 53C39 47.5 49 46 59 48V12.5C49 10.5 39 11.5 32 17Z"
    />
    <g fill="none" stroke="#fff" strokeLinecap="round" strokeLinejoin="round">
      <path strokeWidth="3" d="M32 18V52" />
      <path strokeWidth="3.4" d="M13 22.5C17 22.2 21 22.9 25 24.7M13 31.5C17 31.2 21 31.9 25 33.7M39 29L43.5 33.5L52 23.5" />
    </g>
  </svg>
);
