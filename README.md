# One-Page Market Brief with Proof
**Live demo:** https://market-brief-proof.vercel.app/ |  **Portfolio write-up:** [PORTFOLIO.md](Exception-Flagger_PORTFOLIO.md)


A web app that turns pasted public sources into a one-page market brief where every figure
is checked against its source text by plain Python (not by another AI opinion).

## How it works
1. Extract: the AI model pulls numeric facts, each with a verbatim quote from the source.
2. Draft: the AI model writes a brief using only those facts, tagging each one [F#].
3. Verify: code checks the quote exists in the source and each number in the brief matches its cited quote.
4. Human review: flagged figures are marked; the reviewer records corrected / removed / kept and exports a CSV.

## Run locally
    python -m venv venv
    venv\Scripts\activate        # macOS/Linux: source venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env         # then add your GROQ_API_KEY
    python app.py                # open http://127.0.0.1:5000

## Responsible use
- Paste public sources only; no personal data.
- Every figure links to a source quote.
- A human reviews flagged figures before anything is published.

## Results
(Fill in after testing: figures checked, verified, corrected, removed; what failed.)
