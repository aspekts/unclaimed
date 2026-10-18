import { useId, type CSSProperties, type ReactNode } from "react";

// 24-unit outline icons, 2px stroke, round caps (DESIGN.md). Always decorative.
const PATHS: Record<string, ReactNode> = {
  arrowRight: <path d="M5 12h14M13 6l6 6-6 6" />,
  arrowLeft: <path d="M19 12H5M11 6l-6 6 6 6" />,
  arrowDown: <path d="M12 5v14M6 13l6 6 6-6" />,
  clock: (
    <>
      <circle cx="12" cy="12" r="10" />
      <path d="M12 6v6l4 2" />
    </>
  ),
  hourglass: (
    <path d="M5 22h14M5 2h14M17 22v-4.17a2 2 0 0 0-.59-1.42L12 12l-4.41 4.41A2 2 0 0 0 7 17.83V22M7 2v4.17a2 2 0 0 0 .59 1.42L12 12l4.41-4.41A2 2 0 0 0 17 6.17V2" />
  ),
  chevronDown: <path d="m6 9 6 6 6-6" />,
  external: <path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />,
  download: <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3" />,
  pencil: <path d="M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z" />,
  pulse: <path d="M22 12h-4l-3 9L9 3l-3 9H2" />,
  lock: (
    <>
      <rect x="3" y="11" width="18" height="11" rx="2" />
      <path d="M7 11V7a5 5 0 0 1 10 0v4" />
    </>
  ),
  info: (
    <>
      <circle cx="12" cy="12" r="10" />
      <path d="M12 16v-4M12 8h.01" />
    </>
  ),
  warning: <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3ZM12 9v4M12 17h.01" />,
  alert: (
    <>
      <circle cx="12" cy="12" r="10" />
      <path d="M12 8v4M12 16h.01" />
    </>
  ),
  check: <path d="M20 6 9 17l-5-5" />,
  // Filled, not stroked: a capybara's front paw print (four toes) for done stepper steps.
  paw: (
    <g fill="currentColor" stroke="none">
      <path d="M12 11.5c-3 0-5.5 3.2-5.5 5.6 0 1.7 1.3 2.6 2.9 2.6 1 0 1.6-.5 2.6-.5s1.6.5 2.6.5c1.6 0 2.9-.9 2.9-2.6 0-2.4-2.5-5.6-5.5-5.6Z" />
      <ellipse cx="5.4" cy="10.4" rx="1.9" ry="2.3" transform="rotate(-25 5.4 10.4)" />
      <ellipse cx="9.3" cy="6.6" rx="2" ry="2.5" transform="rotate(-8 9.3 6.6)" />
      <ellipse cx="14.7" cy="6.6" rx="2" ry="2.5" transform="rotate(8 14.7 6.6)" />
      <ellipse cx="18.6" cy="10.4" rx="1.9" ry="2.3" transform="rotate(25 18.6 10.4)" />
    </g>
  ),
  shield: <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10zM9 12l2 2 4-4" />,
  refresh: <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8M3 3v5h5" />,
  close: <path d="M18 6 6 18M6 6l12 12" />,
  plus: <path d="M12 5v14M5 12h14" />,
  minusCircle: (
    <>
      <circle cx="12" cy="12" r="10" />
      <path d="M8 12h8" />
    </>
  ),
  pin: (
    <>
      <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z" />
      <circle cx="12" cy="10" r="3" />
    </>
  ),
  advice: (
    <>
      <circle cx="12" cy="12" r="10" />
      <circle cx="12" cy="12" r="4" />
      <path d="m4.93 4.93 4.24 4.24M14.83 9.17l4.24-4.24M14.83 14.83l4.24 4.24M9.17 14.83l-4.24 4.24" />
    </>
  ),
  swap: <path d="M8 3 4 7l4 4M4 7h16M16 21l4-4-4-4M20 17H4" />,
  person: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21a8 8 0 0 1 16 0" />
    </>
  ),
  list: <path d="M3 12h18M3 6h18M3 18h12" />,
  // Six-group vocabulary
  wallet: (
    <>
      <path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1" />
      <path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4" />
    </>
  ),
  heart: (
    <path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z" />
  ),
  receipt: (
    <>
      <path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z" />
      <path d="M8 8h8M8 12h8M8 16h5" />
    </>
  ),
  house: <path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />,
  wifi: <path d="M12 20h.01M2 8.82a15 15 0 0 1 20 0M5 12.86a10 10 0 0 1 14 0M8.5 16.43a5 5 0 0 1 7 0" />,
  bus: (
    <>
      <path d="M8 6v6M15 6v6M2 12h19.6M18 18h3s.5-1.7.8-2.8c.1-.4.2-.8.2-1.2 0-.4-.1-.8-.2-1.2l-1.4-5C20.1 6.8 19.1 6 18 6H4a2 2 0 0 0-2 2v10h3" />
      <circle cx="7" cy="18" r="2" />
      <path d="M9 18h5" />
      <circle cx="16" cy="18" r="2" />
    </>
  ),
};

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 20, stroke = 2, style, className }: { name: IconName; size?: number; stroke?: number; style?: CSSProperties; className?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={stroke}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      style={{ flex: "none", ...style }}
      className={className}
    >
      {PATHS[name]}
    </svg>
  );
}

/** "Conditional" mark: half-filled circle. */
export function HalfCircle({ size = 14 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" style={{ flex: "none" }}>
      <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeWidth="2.4" />
      <path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" />
    </svg>
  );
}

export function Logo() {
  const clip = useId(); // unique per copy: the plan PDF repeats the logo beside the (hidden) header's
  return (
    <svg width="34" height="34" viewBox="0 0 64 64" aria-hidden="true" style={{ flex: "none" }}>
      <defs>
        <clipPath id={clip}>
          <rect width="64" height="64" rx="17" />
        </clipPath>
      </defs>
      <rect width="64" height="64" rx="17" fill="var(--blue)" />
      <g clipPath={`url(#${clip})`}>
        <circle cx="21.5" cy="20" r="5.5" fill="var(--surface)" />
        <path d="M3 64C3 46 8 32 13.5 25.5 16.5 21.5 20.5 19 27 18.6L43 18C50 18 54 22 54 28V36C54 41.5 50 44.5 44.5 44.5H42.5C40 44.5 38.8 46.5 39.2 49.5 39.8 55 43.5 60 49.5 64Z" fill="var(--surface)" />
        <circle cx="21.5" cy="20.5" r="2" fill="var(--blue-soft)" />
        <circle cx="37" cy="26.5" r="2.6" fill="var(--blue-deep)" />
        <ellipse cx="50.4" cy="27.5" rx="1.4" ry="2" fill="var(--blue-deep)" />
        <path d="M47.6 38.9Q49.6 39.9 51.6 38.9" fill="none" stroke="var(--blue-deep)" strokeWidth="1.5" strokeLinecap="round" />
        <path d="M30.8 46.5H36.8L35.2 49.9 37.4 58.5 33.8 61.5 30.2 58.5 32.4 49.9Z" fill="var(--blue-deep)" />
      </g>
    </svg>
  );
}
