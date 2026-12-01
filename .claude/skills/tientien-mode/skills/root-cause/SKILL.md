---
name: root-cause
description: Attack the premise. Use after two failed fixes that share an assumption, or when a bug "cannot happen". Finds the false assumption before a third fix.
---

# Root cause

1. Stop fixing. List the fixes tried and the one assumption they share
   (e.g. "the input is UTF-8", "this function runs once").
2. Write the assumption down as a falsifiable claim.
3. Test the claim directly, smallest probe first: print or assert the value,
   a one-line script, a failing test. Do not touch the fix yet.
4. Claim false → that is the root cause; fix it once in the shared code and
   add a regression test. Claim true → pick the next shared assumption.
5. Still stuck after two assumptions → get a second opinion (another model
   or a read-only subagent, diagnosis only), then report both positions.

Report: assumption, probe, result (measured), fix, and what stays unverified.
