---
# Look only. SPEC §10 (docs/product/api-ui.md) decides what the UI holds and
# §8.2 the stack; a conflict goes to the user and SPEC wins until then.
name: LuatGT
colors:
  primary: "#1F3A5F" # navy; 11.5:1 on white
  primary-hover: "#172E4D"
  on-primary: "#FFFFFF"
  focus: "#2E5A8F" # 2 px ring, offset 2 px; 7.1:1 on white
  background: "#FFFFFF"
  surface: "#F6F7F9" # page bands, panel background
  text: "#1A1F2B" # 16.5:1
  text-muted: "#5A6475" # 6.0:1 on white, 5.6:1 on surface
  border: "#D5DAE1" # dividers only (decorative)
  input-border: "#7D8696" # form controls, 3.7:1 (WCAG 1.4.11)
  citation-bg: "#E9EEF5" # [n] chip; primary text on it 9.9:1
  warning: { fg: "#7A4B00", bg: "#FFF6E5" } # low confidence; 6.9:1
  danger: { fg: "#A8200D", bg: "#FDF1EF" } # errors; 6.6:1
  success: { fg: "#05603A", bg: "#ECFDF3" } # feedback sent; 7.3:1
typography:
  sans: "Be Vietnam Pro" # UI and answer text; drawn for Vietnamese diacritics
  serif: "Noto Serif" # verbatim legal text in the citation panel only
  source: "@fontsource, self-hosted (vietnamese + latin subsets); no font CDN"
  scale: # rem; line-height
    display: [1.75, 1.3] # page title, once
    title: [1.25, 1.4] # section headings
    body: [1.0, 1.65] # answers: long Vietnamese lines need air
    small: [0.875, 1.5] # metadata, validity dates
    legal: [1.0, 1.75] # serif, verbatim provisions
  weights: [400, 500, 600]
spacing: [4, 8, 12, 16, 24, 32, 48] # px; 8-based
radius: { control: 6, panel: 8, chip: 4 }
layout:
  sidebar: 240px # brand, "Hỏi đáp mới", Recent; hidden behind a menu < 1024px
  content-max: 720px # thread column
  panel: 400px # sources panel, only while a citation is open
  breakpoint: 1024px # >= panel on the right; < panel as a bottom sheet
motion: "150 ms ease-out on hover/focus/panel open; none when prefers-reduced-motion"
---

# LuatGT design

## Feel

A legal assistant, formal and quiet. Questions stack as a thread (SPEC §10:
each answered independently), but each answer reads like a short legal memo,
not chat banter. Calm over complete: one screen shows one answer and its key
numbers; everything else (sources text, older periods, other states) is one
click away, never all at once. Audience first: portfolio reviewers, so the
empty screen must show what the system does (temporal, cited answers) without
a tour.

Learned from the references (look and flow only; no feature is in scope
because a reference has it):

- Harvey AI: restraint, one dark accent on white, generous type.
- Perplexity: answer first, sources one click away, numbered markers.
- NotebookLM: the source panel beside the answer, verbatim text checkable.
- Vincent AI: a calm workspace shell (sidebar, one main surface).
- Legislation.gov.uk: provision versions and validity dates as a timeline.
- Thư Viện Pháp Luật: document number, article path and validity status
  labels Vietnamese users already know.
- iThong: fine amounts scannable at a glance.

The user's sketch `docs/UI/reference.svg` fixes the shell: sidebar, thread
with the input at the bottom, sources panel on the right. Its colors are not
used (navy stays, user decision 2026-12-05).

## Page

1. Sidebar (left, surface color): "LuatGT", a primary "+ Hỏi đáp mới"
   button, "Gần đây" list of past questions (browser only). Nothing else in
   M6b (no tool menu: user decision 2026-12-05).
2. Disclaimer (SPEC §10, US-06 AC3): one muted line under the thread title,
   always visible, with the data date. Not a colored banner: it must not
   compete with the answer.
3. Empty thread: one line of what LuatGT does and three example questions
   as buttons; the input sits at the bottom, centered in the thread column.
4. Thread: the question as a right-aligned plain bubble (surface color); the
   answer below without a bubble: meta line "Áp dụng tại ngày dd/MM/yyyy",
   answer text with `[n]` chips, then at most one penalty card per vehicle
   type. Timeline only when the intent is `compare_over_time`, and then it
   replaces the penalty cards. Feedback as two small icon buttons under the
   answer; the comment box opens only after a click.
5. Input (bottom, sticky): one textarea "Hỏi về mức phạt, ví dụ: xe máy vượt
   đèn đỏ năm 2021…" and a send icon button; a hint line "Mỗi câu hỏi được
   trả lời độc lập · ghi ngày vào câu hỏi nếu cần".
6. Sources panel: closed by default; a `[n]` click opens it on the right
   (bottom sheet below 1024 px) with "Nguồn pháp lý", the selected source
   first: document number, Article/Clause/Point path, validity, serif
   verbatim text. Other sources of that answer listed below as one-line rows.

## Components

- Penalty card: the one place a bordered box is allowed (it is the record).
  Vehicle type as title; three rows: fine (VND, tabular numbers), license
  suspension, points deducted; a "—" when none. No icons, no shadow.
- Timeline: vertical list, one row per period: decree, validity interval,
  fine range; "không đổi" for unchanged periods (US-03 AC2).
- Citation chip: `[n]` in primary on citation-bg, a button (keyboard,
  focus ring), opens and scrolls the panel to that source.
- States, each with its own text, not a generic spinner: loading, streaming
  (text appears in place, caret), waking-up (after 3 s, US-08), error with
  retry, refusal (no citations, scope hint, US-05), low confidence
  (warning band above the answer, US-06 AC2), out-of-range date (US-02 AC4).

## Do not

- Purple or any gradient; a second accent color.
- Decorative cards, badges, shadows, icons that do not aid scanning.
- Centered marketing hero, illustrations, stock photos.
- Heavy or scroll-linked motion.
- An answer bubble, avatars, or wording that implies the assistant
  remembers earlier questions (the API answers each one alone).
- More than one emphasis per answer: bold only the amounts in the text.
- Showing several states or all sources at once.
- Text below 4.5:1 contrast, or a focus state without the ring.

## Checks

- Fonts render all Vietnamese diacritics in the mockup screenshot (sample:
  "Tước quyền sử dụng giấy phép lái xe từ 01 tháng đến 03 tháng").
- Contrast ratios above are computed (WCAG 2.x formula), not estimated.
- Keyboard: ask → read answer → open citation → close, without a mouse
  (SPEC §1.5).
