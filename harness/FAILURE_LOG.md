# Failure Log

| Date | Task | Failure | Root cause | Fix | Regression evidence |
|---|---|---|---|---|---|
| 2026-12-01 | Repository fetch | Direct `git ls-remote` could not connect to github.com | Workspace network path blocked | Used connected GitHub repository integration for metadata; repository is verified empty | GitHub metadata response |
| 2026-12-01 | PDF text extraction | `pdftotext` unavailable | Bundled runtime provides Poppler renderer but not extractor | Used installed `pdfplumber` for complete text extraction | Full page output and rendered pages |
