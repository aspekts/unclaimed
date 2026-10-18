import type { AnswerRecord } from "./store";
import type { Facts, NextQuestion, Question } from "./types";

export interface FollowUps {
  byId: Record<string, AnswerRecord>;
  path: string[];
  cursor: string | null;
  last: { key: string; next: Question | null; complete: boolean } | null;
}
export const emptyFollowUps = (): FollowUps => ({ byId: {}, path: [], cursor: null, last: null });
export const records = (f: FollowUps) => Object.values(f.byId);

/** Stable under set ordering and answer insertion order; no household data leaves memory. */
export function requestKey(facts: Facts, byId: FollowUps["byId"]): string {
  return JSON.stringify({
    ...facts,
    already_claimed_ids: [...(facts.already_claimed_ids ?? [])].sort(),
    answers: Object.values(byId).filter(a => !a.skipped).sort((a, b) => a.question_id.localeCompare(b.question_id))
      .map(({ question_id, value }) => ({ question_id, value })),
    skipped: Object.values(byId).filter(a => a.skipped).map(a => a.question_id).sort(),
  });
}
export function reconcile(f: FollowUps, res: NextQuestion, key: string) {
  const byId = { ...f.byId };
  let removedCount = 0;
  for (const id of res.stale_question_ids) {
    if (byId[id] && !byId[id].skipped) removedCount++;
    delete byId[id];
  }
  return {
    followUps: { byId, path: res.settled_question_ids, cursor: null,
      last: { key, next: res.question, complete: res.complete } } satisfies FollowUps,
    removedCount,
  };
}
export function saveAnswer(f: FollowUps, record: AnswerRecord): FollowUps {
  const old = f.byId[record.question_id];
  const unchanged = old?.skipped === record.skipped && JSON.stringify(old?.value) === JSON.stringify(record.value);
  if (unchanged) return forward(f);
  // Retain other answers for the engine to judge. The request key invalidates the cache.
  return { ...f, byId: { ...f.byId, [record.question_id]: record }, cursor: null, last: null };
}
export function forward(f: FollowUps): FollowUps {
  const index = f.cursor === null ? -1 : f.path.indexOf(f.cursor);
  return { ...f, cursor: index >= 0 ? f.path[index + 1] ?? null : null };
}
export function back(f: FollowUps): FollowUps {
  const index = f.cursor === null ? f.path.length : f.path.indexOf(f.cursor);
  return { ...f, cursor: f.path[index - 1] ?? null };
}
