# Failure Log

| Date | Task | Failure | Root cause | Fix | Regression evidence |
|---|---|---|---|---|---|
| 2026-12-02 | M6 retrieval (#50, original index PR #37) | A query with zero matching terms returned five unrelated sources and a Pivot verdict | The no-keyword fallback treated positive cosine values from shared hash buckets as relevance | Require actual term overlap for the hashed-vector fallback | HTTP collision regression failed before the fix and passed after. The same browser query then returned Insufficient evidence with zero scores. The 20-case retrieval gate passed. |
| 2026-12-01 | Repository fetch | Direct `git ls-remote` could not connect to github.com | Workspace network path blocked | Used connected GitHub repository integration for metadata; repository is verified empty | GitHub metadata response |
| 2026-12-01 | PDF text extraction | `pdftotext` unavailable | Bundled runtime provides Poppler renderer but not extractor | Used installed `pdfplumber` for complete text extraction | Full page output and rendered pages |
