# Gateway UI shell

The gateway serves the web client at `/ui/` and redirects `/` there. The client collects the
student profile, niche and optional validation idea, submits the typed Discover or Validate
contract, and follows lifecycle events with Server-Sent Events. On a deep-search request it
shows the quoted cost and waits for the student's approval or decline.

The verdict card displays M11's decision, overall score, confidence, stability, four gates with
their explanations, and six dimension scores with their weights and cited sources. The client
resolves citations by evidence ID, renders supplied text literally, and links only HTTP and HTTPS
sources. If the gateway abstains before it has scores, the client displays the reason and omits
the scorecard. Discover opens the top-ranked idea's verdict card and lets the student expand
the remaining cards individually.

Discover ranks ideas by the M11 verdict, then by overall score and confidence. Go precedes Pivot,
No-go, insufficient evidence, and unscored ideas. Equal results preserve source order. The activity
panel shows tool starts and spend during the run. It reconnects using event IDs and falls back to
polling when SSE is unavailable. Challenge, what-if and run comparison remain acceptance work.

Validate asks for a specific audience and problem when the idea contains fewer than three distinct
substantive terms after excluding generic product and filler words. The answer supplies search
context for the original run. A specific idea proceeds directly to retrieval.
