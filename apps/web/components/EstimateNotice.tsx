import { Icon } from "./Icon";

// The API's exact estimate_notice, with DESIGN.md notice anatomy: the first sentence is the
// bold lead-in and the rest is normal weight. The text is split, never reworded.
export function EstimateNotice({ text, iconSize = 22, className = "" }: { text: string; iconSize?: number; className?: string }) {
  const end = text.indexOf(". ") + 1;
  const [lead, rest] = end > 0 ? [text.slice(0, end), text.slice(end)] : [text, ""];
  return (
    <p className={`notice notice-info ${className}`.trim()}>
      <Icon name="info" size={iconSize} />
      <span>
        <strong>{lead}</strong>
        {rest}
      </span>
    </p>
  );
}
