# Gateway UI shell

The gateway serves the web client at `/ui/` and redirects `/` there. The client collects the
student profile, niche and optional validation idea, submits the typed Discover or Validate
contract, and polls the run status endpoint for lifecycle events. On a deep-search request it
shows the quoted cost and waits for the student's approval or decline.

The verdict card displays M11's decision, overall score, confidence, stability, four gates with
their explanations, and six dimension scores with their weights and cited sources. The client
resolves citations by evidence ID, renders supplied text literally, and links only HTTP and HTTPS
sources. If the gateway abstains before it has scores, the client displays the reason and omits
the scorecard. Discover displays candidates in the order supplied by the gateway.

Merit-based ranking, per-candidate verdict cards, challenge, what-if, run comparison and live
event streaming remain end-to-end acceptance work.
