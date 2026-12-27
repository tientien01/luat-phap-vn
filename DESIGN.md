---
# Look only. SPEC §10 (docs/product/api-ui.md) decides what the UI holds and
# §8.2 the stack; a conflict goes to the user and SPEC wins until then.
name: Rành Luật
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
    body: [1.0625, 1.6] # 17 px; answers: long Vietnamese lines need air
    table: [0.9375, 1.45] # 15 px; answer tables, sidebar, steps
    small: [0.875, 1.5] # metadata, validity dates
    legal: [1.0, 1.75] # serif, verbatim provisions
  weights: [400, 500, 600]
spacing: [4, 8, 12, 16, 24, 32, 48] # px; 8-based
radius: { control: 6, panel: 8, chip: 4 }
layout:
  sidebar: 260px # brand, "Hỏi đáp mới", Recent; hidden behind a menu < 1024px
  rail: 64px # the collapsed sidebar: logo, open, new question, history
  content-max: 768px # thread column and question box share the same edges
  panel: 400px # sources panel, only while a citation is open
  breakpoint: 1024px # >= panel on the right; < panel as a bottom sheet
motion: "150 ms ease-out on hover/focus/panel open; none when prefers-reduced-motion"
---

# Rành Luật design

Mock-ups of the 2026-12-25 interview (private to the user):
https://claude.ai/artifact/9F4w8JPWrWc9RGjsRGjqYd

## Feel

A legal assistant that talks like a person who knows the law: clear, quiet and
friendly. Questions stack as a thread (SPEC §10: each answered
independently). An answer starts with prose; a table or list follows only when
there are several things to compare. Calm over complete: sources, steps and
older conversations are one click away, never all at once.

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

1. Sidebar (left, surface color): logo and "Rành Luật", a collapse button, a
   primary "Hỏi đáp mới" button, the "Gần đây" list of conversations (browser
   only; rename, delete), and at the bottom "Dự án cá nhân, không thuộc công
   ty luật nào". Collapsed, it is a rail of icons. It stays in place: only the
   thread scrolls. No tool menu (user decision 2026-12-05).
2. Header: the name of the conversation, nothing else.
3. First screen: "Chào bạn, bạn cần tra luật gì?", a small note on what is
   covered now, and the question box right under them, in the middle. No
   example questions. After the first ask the box is at the bottom.
4. Thread: the question as a right-aligned plain bubble (surface color); the
   answer below without a bubble: steps line (agent answers), prose with `[n]`
   chips, then the table or period list, then the feedback buttons.
5. Question box: a textarea "Bạn muốn hỏi gì về luật?" and a round send
   button. On focus its own border darkens to `primary`; no outer ring. Under
   it, always visible, "Chỉ mang tính tham khảo, không phải tư vấn pháp lý"
   (US-06 AC3).
6. Sources panel: closed by default; a `[n]` click opens it on the right
   (bottom sheet below 1024 px) with "Nguồn pháp lý", the selected source
   first: document number, Article/Clause/Point path, validity, serif
   verbatim text. Other sources of that answer listed below as one-line rows.

## Components

- Logo: the open law book, text lines on the left page and a check mark on the
  right, in `primary`; a simpler drawing for the 16 px tab icon.
- Answer table: a plain `<table>`, thin row lines, no outer box: behavior with
  its `[n]`, vehicle type only when rows differ in it, fine, points, license
  suspension only when a row has one, and a bold total row. Numbers are right
  aligned and tabular; "–" when none; "Không tính tổng" when a violation has no
  match. On a phone the table scrolls inside its own box.
- Period list: one bullet per period, oldest first: document, validity
  interval, fine, `[n]`; "không đổi" for unchanged periods (US-03).
- Steps line: one muted line that changes in place while the agent runs; then
  "Đã tra cứu n bước trong t giây", a button that opens the list.
- Feedback: two thin line icons in `text-muted`, no border, filled `primary` on
  `citation-bg` when chosen. No emoji.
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
- Text below 4.5:1 contrast, or a focus state without the ring (the question
  box is the one exception, see Page 5).

## Checks

- Fonts render all Vietnamese diacritics in the mockup screenshot (sample:
  "Tước quyền sử dụng giấy phép lái xe từ 01 tháng đến 03 tháng").
- Contrast ratios above are computed (WCAG 2.x formula), not estimated.
- Keyboard: ask → read answer → open citation → close, without a mouse
  (SPEC §1.5).
