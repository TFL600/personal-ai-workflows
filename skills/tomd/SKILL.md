---
name: tomd
description: Convert a URL, local PDF, Word/office file, slide deck or spreadsheet into clean, complete markdown. Full text, not a summary. Use when the user says "tomd", "to markdown", "convert this doc", "docx to markdown", "get this page as markdown", or drops a file or URL to be turned into markdown.
---

# tomd

AI agents work most naturally with clean text such as markdown, so whatever arrives (a web page, a PDF, a Word file, a deck, a spreadsheet) is converted to markdown first. In a vault that means the converted text sits next to your notes, where every later session can read, search and quote it.

**Full content, nothing summarised.** The job is to turn messy formatting into tidy text, not to shorten it.

## Route on the input

- Starts with `http`: **URL**.
- Ends in `.pdf`: **local PDF**.
- Ends in `.docx`, `.doc`, `.rtf`, `.odt`, `.html`: **office or Word file**.
- Ends in `.pptx`: **slides**.
- Ends in `.xlsx`, `.xlsm`, `.csv`: **spreadsheet**.

## URL

Use `markdown.new` through plain `curl` (not WebFetch, which summarises):

```bash
curl -sL --max-time 90 "https://markdown.new/<full-url>" -o /tmp/tomd.md
```

Then read `/tmp/tomd.md`.

## Office or Word file

`pandoc` is the default route. It keeps tables and headings:

```bash
pandoc "input.docx" -t gfm --wrap=none -o /tmp/tomd.md
```

Fallback if pandoc is missing: macOS's built-in `textutil`, good for text but weaker on structure:

```bash
textutil -convert txt "input.docx" -stdout > /tmp/tomd.txt
```

## Local PDF

Use the `pdf` skill to extract text and tables, then present it as markdown. For a higher-fidelity command-line route, `brew install poppler` (`pdftotext`) or install `marker`.

## Slides (.pptx)

Use the `pptx` skill to read the deck, then render it as markdown. `pandoc` also handles `.pptx`.

## Spreadsheet (.xlsx)

`pandoc` cannot read xlsx. Use `openpyxl` and **read the sheet twice**: the default load returns formulas, `data_only=True` returns the last cached values. Rotas and planners are usually a date seed plus `=C6+1` chains, so neither pass alone is enough: take the seed from the formula pass and compute the rest in Python.

```bash
python3 -c "
import openpyxl
wb=openpyxl.load_workbook('input.xlsx')
for ws in wb:
    print('==',ws.title)
    for row in ws.iter_rows():
        vals=[('' if c.value is None else str(c.value)) for c in row]
        if any(v.strip() for v in vals): print(' | '.join(vals))
"
```

For a values-only file, the `xlsx` skill also works. Check every sheet, not just the first: stale drafts often sit in `Sheet1`.

## Rules

- Never summarise or drop content. Convert the whole thing.
- Preserve headings, lists, tables and reading order as far as the tool allows.
- Say which route was used, and where the output is, in one line.
