// Machine-readable progress lines on stdout (IF-28 to IF-30): one line when an attempt starts and one when it ends, so
// the core can show the current task and repeat while the run is going. The core reads lines with this prefix and does
// not echo them; every other stdout line is a progress line for the person, and the last one is the RESULT summary.
import type { AttemptOutcome } from "./loop.ts";

export const ATTEMPT_PREFIX = "ATTEMPT:";

export function attemptStartLine(task: string, attempt: number): string {
  return ATTEMPT_PREFIX + JSON.stringify({ event: "start", task, attempt });
}

export function attemptEndLine(task: string, attempt: number, outcome: AttemptOutcome): string {
  return ATTEMPT_PREFIX + JSON.stringify({ event: "end", task, attempt, status: outcome.status,
    rounds: outcome.rounds, toolCalls: outcome.toolCalls, seconds: Math.round(outcome.seconds * 10) / 10 });
}
