import type { Result } from "./api";
import type { Draft } from "./facts";
import { linkErrors, requestErrorCopy, type LinkedError } from "./request-errors.ts";

export interface IntakeFailure {
  kind: "invalid" | "request" | "rate" | "response" | "unavailable";
  message: string;
  details: LinkedError[];
  retryUntil?: number;
}

export function intakeFailure<T>(result: Result<T>, draft: Draft, answers: { question_id: string }[]): IntakeFailure {
  if (result.network)
    return {
      kind: result.invalid ? "response" : "unavailable",
      message: result.invalid
        ? "Our service returned a response we couldn't read. Your answers are still here. Please try again."
        : "Our service isn't responding. Your answers are still here, so nothing has been lost.",
      details: [],
    };
  if (result.status === 429)
    return {
      kind: "rate",
      message:
        result.retryAfterSeconds === undefined
          ? "Too many requests have been sent. The service has not provided a wait time."
          : `Too many requests have been sent. You can try again in ${result.retryAfterSeconds} second${result.retryAfterSeconds === 1 ? "" : "s"}.`,
      details: [],
      ...(result.retryAfterSeconds === undefined ? {} : { retryUntil: Date.now() + result.retryAfterSeconds * 1000 }),
    };
  if (result.status === 422)
    return {
      kind: "invalid",
      message: "We couldn't use these answers. Change them and try again.",
      details: linkErrors(result.envelope.errors, draft, answers),
    };
  if (result.status === 500 || result.status === 503)
    return {
      kind: "unavailable",
      message: "Our service isn't responding. Your answers are still here, so nothing has been lost.",
      details: [],
    };
  return { kind: "request", message: requestErrorCopy(result.status), details: [] };
}
