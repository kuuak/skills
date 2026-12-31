# Booking

`book` runs after a verdict of `ok`, after a `tight` or `over` the user accepts, or after a `blocked` the user forces. Create every calendar event **without attendees**, on the user's **primary** calendar.

## Deploy

1. Event `Deploy · {client} · {what}`, busy, at the checked start for the checked duration (1h if none was given). The description holds the task link. When the client gave the start time, it also holds the line `Client time: {reason}` (for example `Client time: client asked for 18:00`); `report` reads it.
2. Right after it, a 30min busy buffer event `Deploy buffer · {client}`, with the same task link.
3. Both descriptions end with the line `Created by check-date`.

## Meeting proposals and holds

1. Each proposed slot (2 to 3) becomes a busy event `HOLD · {client}` on the primary calendar, with the description `Created by check-date` and the proposal date. Do it as soon as the slots are proposed, so the same slot is never offered twice.
2. When the client picks a slot, rename that hold to the meeting title (drop `HOLD · `, no attendees unless the user asks) and **delete the client's other holds**.
3. Holds older than `hold_expiry` working days are deleted on the next run.
4. **Only events titled `HOLD · ` whose description has `Created by check-date` are ever deleted**, with one exception: `workload-review` may delete a `Deploy · ` event and its `Deploy buffer · ` that carry the same line, once their task is closed and the user has approved that deletion. Never delete anything else, even if it looks like a hold.

## Due dates

A due date has no calendar event. Set the task due date (or tell the user the date to write in the reply) only after the verdict allows it.

## Forced bookings

A `blocked` verdict writes nothing unless the user says **force**. A forced booking writes `Forced: {clash}` (the failed rule or rules, in words) in the event description, or in the task description for a due date.
