# Student Card Generator (Python + HTML + CSS)

Run locally with Python only.

## Quickstart

1. Create a virtual environment (recommended):

   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\\Scripts\\activate

2. Install deps:

   pip install -r requirements.txt

3. Start the server:

   flask --app app run --debug

4. Open http://127.0.0.1:5000 in your browser.

- Fill the form and click "Download PNG" to get your card.
- No data is stored on the server; the image is generated in memory.
