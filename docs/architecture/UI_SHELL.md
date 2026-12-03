# Gateway UI shell

The gateway serves `web/index.html`, `web/app.js` and `web/styles.css` at `/ui/` and `/`. The shell
collects the student profile, niche and optional validation idea, submits the typed Discover or
Validate contract, and polls the run status endpoint to render lifecycle events and the current
JSON result.

This is a thin, dependency-free shell for integration evidence. It does not claim the complete
ranked-idea, evidence-citation, verdict-card, approval, challenge, history or SSE experience yet;
those remain end-to-end acceptance work.
