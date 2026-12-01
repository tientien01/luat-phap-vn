---
name: explain
description: Help the human own the code. Use when the user asks how or why something works, and before shipping a large or authority-touching diff. Writes a one-page brief at the profile's explain_level, optionally with teach-back questions.
---

# Explain

Pitch: the profile's `explain_level` (`fresher`: no jargon without a
one-line definition, an analogy per idea; `junior`: name patterns and
trade-offs; `senior`: only the non-obvious). Language: `language.chat`.

Brief (one page, read-only work; heavy reading goes to a subagent):
1. Purpose: what problem this code or diff solves, in two sentences.
2. Flow: the path data takes, as a short numbered list with `file:line`.
3. The 3 places to read: the lines that carry the risk or the idea, each
   with why it matters.
4. Why this way: the main choice made and the option rejected.
5. Risks and rollback: what breaks if it is wrong, how to undo it.

Teach-back (when the user asks, or the diff is large): ask two "what happens
if X changes?" questions answerable from the brief. A wrong answer gets a
re-explanation of that part only, not a lecture.

Save the brief to a file only when the user asks or it explains a whole
milestone; otherwise answer in chat.
