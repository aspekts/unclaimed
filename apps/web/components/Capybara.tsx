"use client";

import { isValidElement, useEffect, useId, useRef, useState, type CSSProperties, type ReactNode } from "react";
import type { Question } from "@/lib/types";
import s from "./Capybara.module.css";

// The mascot from docs/capybara_v2.svg, redrawn with free arms so each pose can move.
// Rest poses are plain SVG attributes, so the art renders anywhere. The reaction is CSS
// layered on top (Capybara.module.css), switched on by the `play` class: while the mouse is
// over it, and, with `autoplay`, once on arrival and every few seconds after. Always decorative.

export type Pose =
  | "wave"
  | "pin"
  | "household"
  | "money"
  | "support"
  | "ponder"
  | "count"
  | "clock"
  | "calendar"
  | "oops"
  | "review"
  | "reading"
  | "cheer"
  | "proud"
  | "sorry"
  | "search"
  | "hush";

type Face = "neutral" | "happy" | "joy" | "curious" | "focus" | "concerned" | "surprised" | "wink";

// Mascot-only colours and the cool-ramp UI tokens, all defined in app/globals.css.
const FUR = "var(--mascot-fur)";
const LINE = "var(--mascot-line)";
const DARK = "var(--mascot-dark)";
const SHADE = "var(--mascot-shade)";
const EAR = "var(--mascot-ear)";
const TONGUE = "var(--mascot-tongue)";
const BLUE = "var(--blue)";
const BLUE_DEEP = "var(--blue-deep)";
const PAPER = "var(--surface)";
const RULE = "var(--border-mid)";
const BOARD = "var(--divider)";
const CONTROL = "var(--border-control)";

const VIEW = { x: -80, y: 350, w: 870, h: 1000 };
const NEAR = "175 965"; // viewer-left shoulder
const FAR = "548 962"; // viewer-right shoulder

/** Pose for a dynamic intake question, keyed on its type (ids change with the rule pack). */
export function poseFor(q: Pick<Question, "answer_type" | "unit">): Pose {
  if (q.unit === "pence") return "money";
  if (q.unit === "hours") return "clock";
  if (q.answer_type === "date") return "calendar";
  if (q.unit === "count" || q.answer_type === "number" || q.answer_type === "integer") return "count";
  return "ponder";
}

// ---- Faces -------------------------------------------------------------------------------

const eye = (cx: number, cy: number, rx = 14, ry = 19) => (
  <g key={cx}>
    <ellipse cx={cx} cy={cy} rx={rx} ry={ry} fill={DARK} />
    <circle cx={cx + 4} cy={cy - ry * 0.4} r={3.6} fill={PAPER} />
  </g>
);
const arcEye = (cx: number, cy: number) => <path key={cx} d={`M${cx - 18} ${cy + 6} Q${cx} ${cy - 18} ${cx + 18} ${cy + 6}`} />;
const OMEGA = "M208 700 C220 716 242 718 255 700 C268 718 290 716 304 698";

function FaceArt({ face, scan }: { face: Face; scan?: boolean }) {
  const roundEyes =
    face === "neutral" || face === "concerned"
      ? [eye(208, 546, 14, face === "concerned" ? 17 : 19), eye(352, 545, 14, face === "concerned" ? 17 : 19)]
      : face === "curious"
        ? [eye(212, 538), eye(356, 537)]
        : face === "focus"
          ? [eye(205, 555, 13, 17), eye(349, 554, 13, 17)]
          : face === "surprised"
            ? [eye(208, 543, 16, 22), eye(352, 542, 16, 22)]
            : face === "wink"
              ? [eye(208, 546)]
              : [];
  const arcs = face === "happy" || face === "joy" ? [arcEye(208, 546), arcEye(352, 545)] : face === "wink" ? [arcEye(352, 545)] : [];
  return (
    <g>
      {roundEyes.length > 0 && <g className={`${s.eyes} ${scan ? s.scan : ""}`}>{roundEyes}</g>}
      <g fill="none" stroke={DARK} strokeWidth={9} strokeLinecap="round" strokeLinejoin="round">
        {arcs}
        {face === "curious" && <path d="M334 499 Q355 484 377 497" strokeWidth={8} />}
        {face === "concerned" && <path d="M186 513 Q206 503 228 497 M332 496 Q354 502 374 512" strokeWidth={8} />}
        {face === "surprised" && <path d="M188 505 Q208 494 228 502 M332 501 Q352 492 372 502" strokeWidth={8} />}
        <path d="M252 604 C254 632 255 662 255 698" />
        {face === "concerned" ? (
          <path d="M222 713 C238 703 272 703 288 713" />
        ) : face === "surprised" ? null : (
          <path d={OMEGA} />
        )}
      </g>
      {face === "joy" && (
        <g>
          <path d="M211 703 C222 714 242 716 255 703 C268 716 290 714 301 701 C298 738 276 756 255 756 C236 756 214 740 211 703 Z" fill={DARK} />
          <ellipse cx={256} cy={740} rx={19} ry={9} fill={TONGUE} />
        </g>
      )}
      {face === "surprised" && <ellipse cx={255} cy={719} rx={12} ry={14} fill={DARK} />}
      <circle cx={241} cy={582} r={5.5} fill={DARK} />
      <circle cx={265} cy={582} r={5.5} fill={DARK} />
    </g>
  );
}

// ---- Arms --------------------------------------------------------------------------------

type Arm = {
  /** Rest angle in degrees; 0 hangs straight down, positive swings toward viewer-left. */
  a: number;
  /** Extra rotation on hover. */
  d?: number;
  len?: number;
  /** Open paw (toe lines) for waving and cheering. */
  open?: boolean;
  /** Held prop, drawn upright with its origin at the paw centre. */
  hold?: ReactNode;
  motion?: string;
  /** Shoulder override, "x y". */
  at?: string;
  /** Grow out of the torso: the arm's outline is hidden inside it, so there is no seam across the chest. */
  merge?: boolean;
};

function ArmArt({ at, arm, shade, part }: { at: string; arm: Arm; shade: string; part?: "fill" | "line" }) {
  const L = arm.len ?? 200;
  const side = `C-64 ${L * 0.55} -60 ${L * 0.8} -58 ${L - 58} C-58 ${L + 19} 58 ${L + 19} 58 ${L - 58} C60 ${L * 0.8} 64 ${L * 0.55} 64 20`;
  return (
    <g transform={`translate(${arm.at ?? at}) rotate(${arm.a})`}>
      <g className={`${s.arm} ${arm.motion ?? ""}`} style={{ "--d": `${arm.d ?? 0}deg` } as CSSProperties}>
        {part !== "line" && (
          <>
            {arm.hold && <g transform={`translate(0 ${L - 54}) rotate(${-arm.a})`}>{arm.hold}</g>}
            <path d={`M64 20 L64 0 A64 64 0 0 0 -64 0 L-64 20 ${side} Z`} fill={FUR} />
            <ellipse cx={0} cy={L - 42} rx={50} ry={40} fill={`url(#${shade})`} />
          </>
        )}
        {part !== "fill" && (
          <>
            <path d={`M-64 6 L-64 20 ${side} L64 6`} fill="none" stroke={LINE} strokeWidth={11} strokeLinecap="round" strokeLinejoin="round" />
            {arm.open && (
              <path d={`M-17 ${L - 3} L-17 ${L - 21} M17 ${L - 3} L17 ${L - 21}`} stroke={LINE} strokeWidth={7} strokeLinecap="round" />
            )}
          </>
        )}
      </g>
    </g>
  );
}

// ---- Props -------------------------------------------------------------------------------

const ink = { stroke: LINE, strokeWidth: 9, strokeLinecap: "round", strokeLinejoin: "round" } as const;

/** A tick that draws itself in on hover. */
const DrawTick = ({ d }: { d: string }) => (
  <path className={s.draw} d={d} pathLength={1} strokeDasharray="1" strokeDashoffset="1" fill="none" stroke={BLUE} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" />
);
const tick = (x: number, y: number) => `M${x - 8} ${y} l6 7 l12 -14`;

/** Clipboard, origin at the bottom centre. */
function Clipboard({ w, h, rows, tickRows = 0, drawRow }: { w: number; h: number; rows: number; tickRows?: number; drawRow?: number }) {
  const top = -h;
  const gap = (h - 70) / rows;
  return (
    <g>
      <rect x={-w / 2} y={top} width={w} height={h} rx={14} fill={BOARD} {...ink} strokeWidth={8} />
      <rect x={-w / 2 + 14} y={top + 26} width={w - 28} height={h - 40} rx={4} fill={PAPER} />
      <rect x={-30} y={top - 12} width={60} height={30} rx={8} fill="var(--text-subtle)" {...ink} strokeWidth={7} />
      {Array.from({ length: rows }, (_, i) => {
        const y = top + 62 + i * gap;
        return (
          <g key={i}>
            <path d={`M${-w / 2 + 30} ${y} L${w / 2 - 50} ${y}`} stroke={RULE} strokeWidth={7} strokeLinecap="round" />
            <rect x={w / 2 - 42} y={y - 11} width={22} height={22} rx={4} fill={PAPER} stroke={CONTROL} strokeWidth={3.5} />
            {i < tickRows && <path d={tick(w / 2 - 31, y)} fill="none" stroke={BLUE} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" />}
            {i === drawRow && <DrawTick d={tick(w / 2 - 31, y)} />}
          </g>
        );
      })}
    </g>
  );
}

/** A four-point glint that twinkles in when the pose plays. */
const Sparkle = ({ x, y, r, late }: { x: number; y: number; r: number; late?: boolean }) => (
  <g transform={`translate(${x} ${y}) scale(${r})`}>
    <path
      className={`${s.sparkle} ${late ? s.late : ""}`}
      d="M0 -1 C0.1 -0.1 0.1 -0.1 1 0 C0.1 0.1 0.1 0.1 0 1 C-0.1 0.1 -0.1 0.1 -1 0 C-0.1 -0.1 -0.1 -0.1 0 -1 Z"
      fill={BLUE}
      opacity={0}
    />
  </g>
);

const PIN = (
  <g className={s.bounce}>
    <path d="M0 -36 C-18 -70 -52 -98 -52 -140 A52 52 0 0 1 52 -140 C52 -98 18 -70 0 -36 Z" fill={BLUE} {...ink} />
    <circle cx={0} cy={-142} r={18} fill={PAPER} stroke={LINE} strokeWidth={7} />
    <Sparkle x={54} y={-198} r={38} />
    <Sparkle x={-74} y={-176} r={22} late />
  </g>
);

const COIN = (
  <g className={s.flip}>
    <circle cx={348} cy={1092} r={60} fill={PAPER} {...ink} />
    <circle cx={348} cy={1092} r={45} fill="none" stroke={RULE} strokeWidth={4} />
    <path d="M368 1066 C360 1056 340 1057 336 1072 C333 1083 338 1096 337 1110 C336 1116 331 1120 325 1121 L372 1121 M323 1093 L356 1093" fill="none" {...ink} strokeWidth={8} />
  </g>
);

const CHECKLIST = (
  <g>
    <rect x={395} y={975} width={150} height={175} rx={14} fill={PAPER} {...ink} strokeWidth={8} />
    {[1018, 1062, 1106].map((y, i) => (
      <g key={y}>
        <rect x={412} y={y - 12} width={24} height={24} rx={5} fill={PAPER} stroke={CONTROL} strokeWidth={3.5} />
        <path d={`M450 ${y} L520 ${y}`} stroke={RULE} strokeWidth={7} strokeLinecap="round" />
        {i < 2 ? (
          <path d={tick(424, y)} fill="none" stroke={BLUE} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" />
        ) : (
          <DrawTick d={tick(424, y)} />
        )}
      </g>
    ))}
  </g>
);

const TALLY = (
  <g>
    <rect x={-56} y={-190} width={112} height={150} rx={12} fill={PAPER} {...ink} strokeWidth={8} />
    <path d="M-30 -160 L-30 -72 M-10 -160 L-10 -72 M10 -160 L10 -72" {...ink} strokeWidth={8} />
    <path className={s.appear} opacity={0} d="M30 -160 L30 -72" {...ink} strokeWidth={8} stroke={BLUE} />
    <Sparkle x={66} y={-200} r={38} late />
    <Sparkle x={-74} y={-150} r={22} />
  </g>
);

const CLOCK = (
  <g transform="translate(-64 -78)">
    <circle r={56} fill={PAPER} {...ink} />
    <path d="M0 -38 L0 -30 M38 0 L30 0 M0 38 L0 30 M-38 0 L-30 0" stroke={RULE} strokeWidth={5} strokeLinecap="round" />
    <path d="M0 0 L16 10" {...ink} strokeWidth={7} />
    <g className={s.sweep}>
      <path d="M0 0 L0 -32" stroke={BLUE} strokeWidth={6} strokeLinecap="round" />
    </g>
    <circle r={6} fill={LINE} />
    <Sparkle x={54} y={-56} r={36} />
    <Sparkle x={-40} y={-76} r={21} late />
  </g>
);

const CALENDAR = (
  <g>
    <rect x={318} y={895} width={140} height={136} rx={12} fill={PAPER} {...ink} strokeWidth={8} />
    <path d="M322 933 L454 933 L454 907 C454 900 449 895 442 895 L334 895 C327 895 322 900 322 907 Z" fill={BLUE} />
    <rect x={318} y={895} width={140} height={136} rx={12} fill="none" {...ink} strokeWidth={8} />
    <path d="M352 882 L352 906 M424 882 L424 906" {...ink} strokeWidth={9} />
    {[958, 984, 1008].flatMap((y) => [342, 372, 402, 432].map((x) => <circle key={`${x}-${y}`} cx={x} cy={y} r={5} fill={CONTROL} />))}
    <circle className={s.hop} cx={372} cy={984} r={15} fill="none" stroke={BLUE} strokeWidth={5} />
  </g>
);

const PENCIL = (
  <g>
    <g transform="rotate(200)">
      <rect x={-6} y={-10} width={96} height={20} rx={4} fill={BLUE} stroke={LINE} strokeWidth={6} strokeLinejoin="round" />
      <path d="M90 -10 L118 0 L90 10 Z" fill={PAPER} stroke={LINE} strokeWidth={6} strokeLinejoin="round" />
      <path d="M110 -3 L118 0 L110 3 Z" fill={LINE} />
    </g>
  </g>
);

const MAGNIFIER = (
  <g>
    <path d="M0 -20 L-26 -88" {...ink} strokeWidth={18} />
    <circle cx={-46} cy={-142} r={58} fill="var(--blue-tint)" fillOpacity={0.8} {...ink} strokeWidth={11} />
    <path d="M-80 -152 A36 36 0 0 1 -52 -176" fill="none" stroke={PAPER} strokeWidth={8} strokeLinecap="round" />
    <Sparkle x={10} y={-200} r={38} late />
    <Sparkle x={-110} y={-96} r={22} />
  </g>
);

/** Easter egg: the onsen capybara's yuzu, balanced on his head. Its colours are the egg's alone. */
const YUZU = (
  <g>
    <ellipse cx={350} cy={346} rx={56} ry={47} fill="#F4C542" {...ink} />
    <path d="M314 336 A34 28 0 0 1 336 312" fill="none" stroke={PAPER} strokeWidth={8} strokeLinecap="round" opacity={0.75} />
    {[[372, 352], [388, 334], [360, 372]].map(([cx, cy]) => (
      <circle key={cx} cx={cx} cy={cy} r={3.5} fill="#C9971C" />
    ))}
    <path d="M352 300 L350 308" {...ink} strokeWidth={7} />
    <path d="M354 300 C370 276 402 272 418 282 C404 302 378 310 354 300 Z" fill="#5E8C3A" {...ink} strokeWidth={7} />
  </g>
);

// ---- Poses -------------------------------------------------------------------------------

type Spec = {
  face: Face;
  hoverFace?: Face;
  /** Viewer-left arm. Left out, it stays hidden behind the body as in the original drawing. */
  near?: Arm;
  far: Arm;
  /** Drawn on the body, under both arms (screen coordinates). */
  prop?: ReactNode;
  /** Lean on hover, degrees. */
  tilt?: number;
  /** Whole-body motion on hover. */
  motion?: "nod";
  /** How long one autoplay holds the pose, ms. Defaults to PLAY_MS. */
  play?: number;
  /** Tie over the arms, where a shoulder would otherwise cut across it. */
  tieFront?: boolean;
};

const REST: Arm = { a: -24, len: 205 };

const POSES: Record<Pose, Spec> = {
  wave: { face: "happy", play: 1100, far: { a: -142, len: 190, open: true, motion: s.wave } },
  pin: { face: "happy", far: { a: -155, len: 190, hold: PIN } },
  household: { face: "happy", tieFront: true, near: { a: 52, d: 18, open: true, merge: true }, far: { a: -52, d: -18, open: true, merge: true } },
  money: { face: "happy", prop: <g transform="translate(360 958) scale(1.3) translate(-348 -1092)">{COIN}</g>, near: { a: -57, len: 210 }, far: { a: 57, len: 212 } },
  support: { face: "happy", prop: <g transform="translate(-34 0)">{CHECKLIST}</g>, near: { a: -69, len: 200, open: true }, far: { a: -4, len: 222 } },
  ponder: { face: "curious", near: { a: -167, len: 232 }, far: REST, tilt: 5 },
  count: { face: "happy", far: { a: -140, hold: TALLY }, motion: "nod" },
  clock: { face: "focus", hoverFace: "happy", far: { a: 55, hold: CLOCK } },
  calendar: { face: "happy", prop: <g transform="translate(388 918) scale(1.3) translate(-388 -963)">{CALENDAR}</g>, near: { a: -66, len: 217 }, far: { a: 55, len: 173 } },
  oops: { face: "surprised", tieFront: true, near: { a: 158, len: 190, open: true }, far: REST, motion: "nod" },
  review: {
    face: "focus",
    hoverFace: "happy",
    prop: (
      <g transform="translate(318 1172)">
        <Clipboard w={156} h={212} rows={3} tickRows={2} drawRow={2} />
      </g>
    ),
    near: { a: -27, len: 217 },
    far: { a: 44, len: 235, hold: PENCIL, motion: s.scribble },
  },
  reading: {
    face: "focus",
    hoverFace: "happy",
    prop: (
      <g transform="translate(332 1102)">
        <Clipboard w={168} h={214} rows={3} />
      </g>
    ),
    near: { a: -35, len: 206 },
    far: { a: 48, len: 246 },
  },
  cheer: { face: "happy", hoverFace: "joy", tieFront: true, near: { a: 135, d: 27, open: true }, far: { a: -135, d: -27, open: true } },
  proud: { face: "happy", hoverFace: "joy", tieFront: true, near: { a: 110, d: 52, open: true, merge: true }, far: { a: -110, d: -52, open: true, merge: true } },
  sorry: { face: "concerned", near: { a: -57, len: 250 }, far: { a: 54, len: 244 }, tilt: -5 },
  search: { face: "concerned", far: { a: -112, hold: MAGNIFIER, motion: s.sweepArm } },
  hush: { face: "wink", near: { a: -166, len: 244, at: "200 920" }, far: REST, motion: "nod" },
};

export const POSE_NAMES = Object.keys(POSES) as Pose[];

// ---- Body --------------------------------------------------------------------------------

const SIL =
  "M150 468 C108 518 57 590 55 680 C55 762 98 815 168 842 C125 885 82 965 80 1060 C80 1150 132 1215 160 1260 C180 1285 196 1312 206 1332 L520 1332 C528 1292 548 1258 574 1226 C612 1178 632 1112 630 1046 C628 970 604 892 560 842 C625 800 668 730 666 640 C662 568 614 505 565 458 C510 410 430 388 350 388 C270 388 200 418 150 468 Z";

/**
 * The capybara standing behind the top-right edge of a screen's main card (the only child).
 * The room above the card is his headroom: the card hides his feet, and he never sits on text or controls.
 */
export function Peek({
  pose,
  autoplay,
  say,
  children,
}: {
  pose: Pose;
  autoplay?: boolean | number;
  /**
   * A short clarification in a speech bubble to his left. Pass it (even empty) on screens that speak:
   * the room is then sized for a message, so one appearing never moves the card. Give it a `key` to pop
   * it again when the message changes.
   */
  say?: ReactNode;
  children: ReactNode;
}) {
  const speaks = say !== undefined;
  return (
    <div className={s.peekHost}>
      <div className={`${s.room} ${speaks ? s.speaks : ""}`} role={speaks ? "status" : undefined}>
        {say && (
          <p key={isValidElement(say) ? say.key : undefined} className={s.bubble}>
            {say}
            <svg className={s.tail} viewBox="0 0 18 22" width={18} height={22} aria-hidden="true" focusable="false">
              <path d="M0 2 C7 4 13 9 17 15 C11 14 5 15 0 19 Z" fill={PAPER} />
              <path d="M0 2 C7 4 13 9 17 15 C11 14 5 15 0 19" fill="none" stroke={LINE} strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </p>
        )}
        <Capybara pose={pose} autoplay={autoplay} className={s.peek} pettable />
      </div>
      {children}
    </div>
  );
}

const PLAY_MS = 1800;
const EVERY_MS = 4000;

// Three quick clicks (or taps) on a pettable capybara drop the yuzu. Once found it stays on him
// for the rest of the visit; a reload starts fresh, since nothing is stored.
const PET_MS = 700;
let yuzuFound = false;

/** A pose change fades the old face, arms and props out over this long before the new ones fade in. */
const SWAP_MS = 120;

/** The body below the neck, where merged arms lose their outline. */
const TORSO =
  "M168 842 C125 885 82 965 80 1060 C80 1150 132 1215 160 1260 C180 1285 196 1312 206 1332 L520 1332 C528 1292 548 1258 574 1226 C612 1178 632 1112 630 1046 C628 970 604 892 560 842 Z";

export function Capybara({
  pose,
  size = 160,
  idle,
  autoplay,
  pettable,
  className,
}: {
  pose: Pose;
  size?: number;
  idle?: boolean;
  /** Can find the yuzu easter egg. Only peeking placements are, never a status screen. */
  pettable?: boolean;
  /** Play the reaction on arrival and again every 4s (or every given ms) while the screen stays up. */
  autoplay?: boolean | number;
  className?: string;
}) {
  const id = useId().replace(/[^\w-]/g, "");
  // The pose being drawn lags the one asked for: while they differ, the pose-specific parts are faded
  // out, so a change never shows two sets of limbs. The body, ears and tie stay put throughout.
  const [shown, setShown] = useState(pose);
  const swapping = pose !== shown;
  const p = POSES[shown];
  const [hover, setHover] = useState(false);
  const [auto, setAuto] = useState(false);
  const [yuzu, setYuzu] = useState<"none" | "drop" | "rest">(() => (pettable && yuzuFound ? "rest" : "none"));
  const pets = useRef({ n: 0, at: 0 });

  const pet = () => {
    const now = performance.now();
    const p = pets.current;
    p.n = now - p.at < PET_MS ? p.n + 1 : 1;
    p.at = now;
    if (p.n < 3 || yuzu !== "none") return;
    yuzuFound = true;
    setYuzu("drop");
    setAuto(true);
    window.setTimeout(() => setAuto(false), PLAY_MS);
  };

  useEffect(() => {
    if (!swapping) return;
    const t = window.setTimeout(() => setShown(pose), matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : SWAP_MS);
    return () => clearTimeout(t);
  }, [pose, swapping]);

  useEffect(() => {
    if (!autoplay || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let stop = 0;
    const play = () => {
      setAuto(true);
      stop = window.setTimeout(() => setAuto(false), p.play ?? PLAY_MS);
    };
    const first = window.setTimeout(play, 400);
    const every = window.setInterval(play, autoplay === true ? EVERY_MS : autoplay);
    return () => {
      clearTimeout(first);
      clearInterval(every);
      clearTimeout(stop);
    };
  }, [autoplay, shown, p.play]);

  const armAt = (at: string, arm: Arm) =>
    arm.merge ? (
      <>
        <ArmArt at={at} arm={arm} shade={shade} part="fill" />
        <g mask={`url(#${id}m)`}>
          <ArmArt at={at} arm={arm} shade={shade} part="line" />
        </g>
      </>
    ) : (
      <ArmArt at={at} arm={arm} shade={shade} />
    );

  const tie = (
    <g stroke={LINE} strokeWidth={11} strokeLinejoin="round" strokeLinecap="round">
      <path d="M238 902 C220 930 204 960 206 990 C210 1020 232 1048 252 1062 C270 1040 296 1010 300 980 C304 950 290 920 282 902 Z" fill={BLUE} />
      <path d="M214 852 L310 852 C300 872 286 892 262 908 C240 892 224 872 214 852 Z" fill={BLUE} />
      <path d="M216 978 C240 962 270 944 296 934" fill="none" stroke={BLUE_DEEP} strokeWidth={9} />
    </g>
  );
  const shade = `${id}s`;
  const clip = `${id}c`;
  return (
    <svg
      viewBox={`${VIEW.x} ${VIEW.y} ${VIEW.w} ${VIEW.h}`}
      width={size}
      height={Math.round((size * VIEW.h) / VIEW.w)}
      className={`${s.root} ${idle ? s.idle : ""} ${hover || auto ? s.play : ""} ${className ?? ""}`}
      style={{ "--tilt": `${p.tilt ?? 0}deg` } as CSSProperties}
      data-pose={shown}
      aria-hidden="true"
      focusable="false"
      onPointerEnter={(e) => e.pointerType === "mouse" && setHover(true)}
      onPointerLeave={() => setHover(false)}
      onClick={pettable ? pet : undefined}
    >
      <defs>
        <radialGradient id={shade}>
          <stop offset="0" stopColor={SHADE} />
          <stop offset="0.55" stopColor={SHADE} />
          <stop offset="1" stopColor={SHADE} stopOpacity="0" />
        </radialGradient>
        <radialGradient id={`${id}n`}>
          <stop offset="0" stopColor={SHADE} />
          <stop offset="0.62" stopColor={SHADE} />
          <stop offset="1" stopColor={SHADE} stopOpacity="0" />
        </radialGradient>
        <radialGradient id={`${id}f`}>
          <stop offset="0" stopColor={SHADE} stopOpacity="0.85" />
          <stop offset="0.3" stopColor={SHADE} stopOpacity="0.8" />
          <stop offset="1" stopColor={SHADE} stopOpacity="0" />
        </radialGradient>
        <clipPath id={clip}>
          <path d={SIL} />
        </clipPath>
        <mask id={`${id}m`} maskUnits="userSpaceOnUse" x={-600} y={0} width={2000} height={1800}>
          <rect x={-600} y={0} width={2000} height={1800} fill="white" />
          <path d={TORSO} fill="black" />
        </mask>
      </defs>

      <ellipse className={s.shadow} cx={365} cy={1334} rx={230} ry={14} fill="var(--ink)" opacity={0.08} />
      <g className={s.fig}>
        <g className={p.motion === "nod" ? s.nod : undefined}>
          <g stroke={LINE} strokeWidth={11} strokeLinejoin="round" strokeLinecap="round">
            <circle cx={160} cy={424} r={47} fill={FUR} />
            <circle cx={536} cy={414} r={47} fill={FUR} />
            <circle cx={158} cy={432} r={14} fill={EAR} strokeWidth={7} />
            <circle cx={532} cy={421} r={14} fill={EAR} strokeWidth={7} />
            <path d={SIL} fill={FUR} />
            <g clipPath={`url(#${clip})`} stroke="none">
              <ellipse cx={258} cy={655} rx={120} ry={112} fill={`url(#${id}n)`} />
              <ellipse cx={240} cy={1330} rx={105} ry={70} fill={`url(#${id}f)`} />
              <ellipse cx={445} cy={1330} rx={110} ry={70} fill={`url(#${id}f)`} />
            </g>
            <path d={SIL} fill="none" />
            <path d="M296 1264 C318 1268 330 1290 332 1332" fill="none" strokeWidth={12} />
            <path d="M168 842 C185 848 200 851 216 852" fill="none" />
            <path d="M440 852 L470 855 M484 858 L498 860" fill="none" strokeWidth={9} />
          </g>

          {/* Always under the arms; tieFront poses draw a second, identical tie over them. */}
          {tie}

          <g className={`${s.parts} ${swapping ? s.partsOut : ""}`}>
            {p.hoverFace ? (
              <>
                <g className={s.faceRest}>
                  <FaceArt face={p.face} scan={shown === "reading"} />
                </g>
                <g className={s.faceHover} opacity={0}>
                  <FaceArt face={p.hoverFace} />
                </g>
              </>
            ) : (
              <FaceArt face={p.face} />
            )}
            {p.prop}
            {armAt(FAR, p.far)}
            {p.near && armAt(NEAR, p.near)}
            {p.tieFront && tie}
          </g>
          {yuzu !== "none" && <g className={`${s.yuzu} ${yuzu === "drop" ? s.drop : ""}`}>{YUZU}</g>}
        </g>
      </g>
    </svg>
  );
}
