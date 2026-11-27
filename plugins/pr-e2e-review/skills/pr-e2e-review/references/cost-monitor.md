# Cost monitor — what a test run spends

Goal: know which actions trigger paid work (AI/LLM, OCR, image generation, email/SMS, payments, paid
third-party APIs), how many times, what it cost, and catch waste: paid calls from actions that should
be free, duplicates, retries, calls on every keystroke/poll.

**Lesson from the first trial (keep this in mind):** paid work usually happens *server-side behind an
innocently named endpoint*. An upload that ran 2 LLM calls showed on the network only as
`POST /api/v1/imports` plus 5 status polls — no "ai"/"generate" in sight — while a free
endpoint called `generation-drafts` matched an "AI" name regex. Name-matching gets it wrong in both
directions. Use the sources below in order, and never call something "paid" or "free" from its name alone.

## Source A (best): the app's own usage ledger
Many products log their own AI/vendor usage (an `llm_usage`/`usage_events` table, an admin
"usage"/"observability"/"billing" page or API). Find it in step 1: grep the backend for usage models
or routes (`usage`, `observability`, `cost_usd`, `tokens`, `billing`) or ask the user. If it exists
and your login can read it:
1. Note the time just before the case (`new Date().toISOString()` via `javascript_tool`).
2. Run the case.
3. Read the ledger for that window, grouped by feature — in-page `fetch` with the user's session,
   **GET only**. Record requests, tokens, `cost_usd` per feature key.
That is the authoritative number. If two cases fall in one window, say so — don't split it by guess.

## Source B: map paid endpoints from the code (once per run, in step 1)
Grep the backend for vendor clients (`openai`, `anthropic`, `bedrock`, `gemini`, `genai`, `litellm`,
`chat.completions`, `messages.create`, OCR/vision SDKs, `stripe`, `twilio`, `sendgrid`, `ses`, `sns`,
`s3.put_object`/presign) and trace each to the route that reaches it. Write the result as the run's
**paid-endpoint list** (or read it from `.claude/pr-e2e-review.md` if the project keeps one). Then a
network call is "paid" only if it's on that list.

## Source C: the network, every case
- `read_network_requests` (armed at tab open with `clear: true`; filter `urlPattern` to the API host).
- Backup when that returns nothing: the browser's own resource log via `javascript_tool`:

```js
// START of a case
performance.setResourceTimingBufferSize(2000);
window.__qaMark = performance.getEntriesByType('resource').length; window.__qaT0 = new Date().toISOString(); 'marked'
```

```js
// END of a case — compact list, longest first; PAID = on your paid-endpoint list (edit PAID)
const PAID = [/\/imports$/, /\/generate/];   // ← from Source B / project config, not guessed
const SKIP = /\.(js|css|png|jpe?g|svg|woff2?|ico|map)(\?|$)|analytics|sentry|mixpanel|segment|hotjar|unleash|metrics|_next\/static/i;
const g = {};
performance.getEntriesByType('resource').slice(window.__qaMark || 0).filter(e => !SKIP.test(e.name))
  .forEach(e => { const p = new URL(e.name).pathname.replace(/[0-9a-f-]{36}|\b\d{3,}\b/g, ':id');
    g[p] = g[p] || { n: 0, ms: 0 }; g[p].n++; g[p].ms += Math.round(e.duration); });
Object.entries(g).sort((a, b) => b[1].ms - a[1].ms)
  .map(([p, v]) => (PAID.some(r => r.test(p)) ? 'PAID ' : '     ') + v.n + 'x ' + v.ms + 'ms ' + p).join('\n')
```
The resource log has no HTTP method or status — use it for counts, timing and duplicates; take
method/status from `read_network_requests` when it works. If the paid list is empty, everything prints
unmarked: that's correct — it means "unknown", not "free".

## Source D: what the UI says it will spend
Copy verbatim any spend the product shows ("About 11 of 21 items will be written by AI",
"credits left", "tokens used") and compare it with A/C.

## Cost ledger (in evidence.md and the report)

| Case | Tag | Paid work (feature / endpoint) | Calls | Tokens | Cost | Source | Expected? |
|---|---|---|---|---|---|---|---|
| U1 upload | costs | document.import.read + .classify | 1 + 1 | ~4.6k | ~$0.0017 | A (ledger) | Yes |
| F1-T7 | none | report generation | 1 | … | … | A | **No — validation case spent** |

State capture quality at the top: `ledger read` / `network verified` / `perf-log only` / `cost not measured`.

## What becomes a finding
- Paid work from a case tagged `none` — P1 if real users can trigger it repeatedly.
- More paid calls than one per user action (double submit, retry without idempotency, an effect
  firing twice) — P1/P2 by volume.
- Paid work on every keystroke, preview render or poll tick — P2, P1 if unbounded.
- Paid work repeated on refresh, back, or reopening something that should be cached — P2.
- The UI's spend estimate disagreeing with the ledger — P2.
- Duplicate *free* calls (same GET twice per screen) — note as P3 performance, not cost.

## Rules
- GET only when reading ledgers or responses in-page; never re-send a POST to look at it.
- Use the user's existing session; never paste or print tokens. If the ledger needs a permission the
  login lacks, record `cost not measured (ledger needs <permission>)` — don't hunt for other credentials.
