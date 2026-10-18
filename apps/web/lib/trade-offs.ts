import type { TradeOff } from "./types";
export const TRADE_OFF_LABELS: Record<TradeOff["reason"], string> = {
  exclusive_route: "Alternative routes cannot be combined",
  prerequisite_slot: "A prerequisite uses a place in the plan",
  lower_value: "Lower value in the base scenario",
  adds_nothing: "No additional value",
  unknown_value: "Value is unknown",
};
export function difference(pence: number | null) {
  return pence === null
    ? "Not enough verified information to estimate"
    : new Intl.NumberFormat("en-GB", {
        style: "currency",
        currency: "GBP",
        minimumFractionDigits: 2,
      }).format(pence / 100);
}
