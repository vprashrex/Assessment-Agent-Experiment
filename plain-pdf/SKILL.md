---
name: plain-pdf
description: Render any document as a plain-text, Courier, mailing-list-style PDF with optional grayscale charts. Use when the user asks for a "plain PDF", "simple PDF", "Linus style", or a PDF with this typography for any purpose - developer notes, a handover, a PR review summary, a status update, a client or manager explainer with stats, a notification. The user decides the title, the sections and the audience; this skill only fixes how it looks and how it is built.
---

# Plain PDF

One font (Courier), black on white, no boxes, no colours, no logos, no header or footer except a page
number. Text wrapped at 72 columns. Tables are spaced columns. Charts, if any, are grayscale and look
like the text. It reads like a well-written mailing-list post, whoever the reader is.

What goes in it is the user's call: the title word for word, the sections, the length, the audience.
Ask for the title if the user did not give one. Do not impose a structure. Do not add sections the user
did not ask for. If the user gives only a purpose ("explain the pipeline to the client", "summarise the
review findings"), propose a short outline in one message and build on their answer.

## Steps

1. Get the facts. Numbers come from files, logs, git, ledgers, or the user; never from memory. A number
   that was not measured is marked "not measured" with an estimate and how it was made, or left out.
2. Write the text file (`<name>.txt`) by the format rules below, in the voice the audience needs.
3. Charts only if a number over time or across categories is clearer as a picture. Draw them with
   `scripts/chartstyle.py` (see Charts). PNGs next to the text file.
4. Render: `uv run --with reportlab --no-project python <skill>/scripts/txt2pdf.py <name>.txt <out>.pdf`
   (or `pip install reportlab` and `python`). The script prints any line over 72 characters.
5. Look at every page: `pdftoppm -r 55 -png out.pdf pg` and open the images. Fix overflowing lines,
   a header stranded at a page bottom, a chart cut at a page edge.
6. Put the PDF and the `.txt` side by side where the user wants them. Send the PDF. Say that the `.txt`
   is the source: edit it and re-run step 4.

## Voice

- Short sentences. Simple words. Casual, direct, no corporate padding. Say what a thing is before what it
  does. Blunt about what failed.
- Technical terms stay exact for a technical reader. For a non-technical reader, replace them with plain
  words and keep at most the few terms they already use; explain each once in a short list.
- Numbers: few, simple, the same ones throughout (counts, shares, averages, dollars). More than three
  numbers go in a table. Two sources that disagree are both shown, with why.
- Dates absolute (2026-11-27). Costs in dollars with what they cover.
- No personal data, no client or programme data beyond what the user put in the request. Ids and numbers,
  never pasted submissions, messages or names of private individuals.
- Length follows the purpose: a notification is one page, an explainer three to five, a review summary as
  long as the findings. If it runs long, cut, don't shrink the font.

## Format of the text file

- UTF-8, LF, no tabs, max 72 characters per line (Courier 9.2 pt, A4, 56 pt margins).
- First line is the title, exactly as the user gave it; second line `=` repeated to the same width.
- Section header: a line in caps (numbered or not, the user's choice) with a `-` underline of the same
  width. Sub-headers as `N.M title` or a short caps line, no underline.
- Paragraphs separated by one blank line. Two blank lines before a section header.
- Lists: `-` for bullets, `1.` for steps, indented two spaces. One or two lines per item.
- Definition lists (components, metrics, options): name in a left column of 10-12 characters, text
  indented to the column after it, continuation lines aligned under the text.
- Tables: header row, spaced columns, numbers right-aligned, no rules. A blank line above and below.
- Emphasis: CAPS for the one thing that must not be missed. Nothing else. No bold, no markdown.
- Characters Courier has: `+-` not `±`, `->` not `→`, `-` not an em dash, `x` not `×`, `$` and `%` fine.
- `[[image:/absolute/path.png:HEIGHT_PT]]` on its own line places a chart, width to scale. 200-230 pt for
  a 6.4 x 3 in figure. One sentence before it saying what to look at.

Example of the elements:

```
Nightly build, week 48
======================

Written 2026-11-27 for the platform team.

1. WHAT HAPPENED
----------------

Three builds failed, all on the same test. The fix landed Thursday.

  day        builds   failed   cause
  Mon           12        0
  Tue           11        2    flaky timeout in sync test
  Wed           14        1    same

  sync test    Talks to the staging database. Fails when the
               database is slow; the test, not the code, is wrong.

  - Fixed: timeout raised to 30 s. Not fixed: the test still
    depends on staging.

[[image:/Users/me/report/builds.png:200]]
```

## Charts

- `scripts/chartstyle.py` sets matplotlib to monospace, 9 pt, no top or right spines, left-aligned
  title, frameless legend; exports `GREYS`, `figure(title)`, `bars(ax, categories, series)`, `save(fig, path)`.
- 6.4 x 2.8-3.0 in, dpi 200. Title: one sentence saying what the chart shows and any marker meaning.
  Axis labels with units.
- Lines for a series over time or rounds; grouped bars for a few categories x a few series, with value
  labels; nothing else unless the user asks.
- Grayscale only. No grid, no shadow, no colour, no 3D.
- Draw with `uv run --with matplotlib --no-project python draw.py`.

## Before sending

- Every number is from a source read this session, from the user, or marked as an estimate.
- No line over 72 characters. No header alone at a page bottom. No chart cut off.
- Title is the user's. Audience and date on the first lines. The voice matches the audience.
