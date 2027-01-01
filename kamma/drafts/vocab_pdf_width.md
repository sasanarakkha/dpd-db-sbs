# The vocabulary PDF of dpd-pali-courses cuts off its last columns

- **Need:** in `vocab.pdf` the table is wider than the page from class 3 on, so the last columns cannot be read.
  `scripts/verify_pdf_content.py` in dpd-pali-courses reports 257 pages with cut-off text with the vocabulary pages of all class words,
  and 236 with the older pages. No words are missing.
- **Where:** repo `../dpd-pali-courses`. `generate_reference_pdfs` in `scripts/generate_pdfs.py` builds the PDF with WeasyPrint;
  the table styles are in `identity/extra.css`, which the website uses too.
- **Ideas, not tried:** a landscape page, a smaller font or a fixed table layout for this PDF only, so that the website and the
  other PDFs stay as they are.
- **Done when:** `verify_pdf_content.py` reports no cut-off text in `vocab.pdf`, and a few pages look right as images.
- **Not checked:** whether `abbreviations.pdf` has the same fault, and why the table is too wide.
- **Came from:** 2027-01-01, thread `20270101_decks_chain_repairs`. The fault is older than that thread.
- **Waits for:** nothing. A push in dpd-pali-courses publishes the website, so ask the owner first.
