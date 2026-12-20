# Needs a human

## F-00: browser go/no-go (human-verified, after F-00-T02)
- **Question:** does NumPy import in the browser, and does 500x500 reach at least 15 gen/s with rendering?
- **How:** follow `docs/process/spike-results.md` in current Chrome and record the numbers there.
- **Waits on it:** no F-00 task. F-07 (browser release) depends on it.

## F-00: if the answer is no-go
- **Question:** what replaces the planned 500x500 NumPy browser build?
- **Options:** (a) smaller browser world; (b) pure-Python browser backend, only if measurably faster;
  (c) ship desktop first.
- **Recommendation:** if NumPy imports but is slow, (a). If NumPy does not import, (c), then measure (b) later.
- **Waits on it:** no F-00 task. F-07.

## D2: browser gen/s target (NFR-04)
- **Question:** what gen/s target does the browser build commit to?
- **Options:** (a) 15, the go/no-go floor; (b) a higher value chosen from the spike's measurement.
- **Recommendation:** (b), about 80% of the measured gen/s, never below 15, to leave room for UI and stats.
- **Waits on it:** no F-00 task. F-07 acceptance.
