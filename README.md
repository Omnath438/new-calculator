# Tally — A Printing Calculator

A full-stack calculator: Flask backend that safely evaluates expressions,
plus a vanilla HTML/CSS/JS frontend styled like an old printing/adding
machine — a paper tape "prints" your history above an LCD-style display.

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000**.

## How it's built

**Backend (`app.py`)**
- `safe_evaluate()` parses expressions with Python's `ast` module and walks
  the syntax tree itself — it never calls `eval()`, so there's no way for a
  request to run arbitrary code.
- Supports `+ - * / // % **`, parentheses, unary minus, `sqrt`, `abs`,
  `sin`, `cos`, `tan`, `log`, `ln`, `round`, and the constants `pi`/`e`.
- Every failure mode returns a clear message instead of a stack trace:
  division/modulo by zero, malformed syntax, unknown symbols or functions,
  wrong argument counts, NaN/∞ results, oversized expressions.
- `POST /api/calculate` — body `{"expression": "2+2*5"}` → `{"result": 12}`
  on success, or `{"error": "..."}` with a 400 status on a bad expression.
- 404 / 405 / 500 handlers always return JSON, never an HTML error page.

**Frontend (`templates/index.html`, `static/style.css`, `static/script.js`)**
- Calls `/api/calculate` for every result — no client-side `eval` either.
- Live preview as you type (debounced), full keyboard support
  (digits, operators, Enter, Backspace, Esc, %), and a scrolling paper-tape
  history of every calculation, including failed ones.
- Errors surface inline under the display in the calculator's own voice
  ("Can't divide by zero.") rather than a generic alert.

## Project layout

```
calculator/
├── app.py                # Flask backend + safe evaluator
├── requirements.txt
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```
