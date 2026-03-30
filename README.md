# Ajaia Docs

Ajaia Docs is a lightweight collaborative document editor built in Python with Flask and SQLite. It supports rich-text editing, file import, ownership and sharing, and persistence across refreshes.

## Features

- Create, rename, edit, save, and reopen documents
- Basic rich-text formatting in the browser: bold, italic, underline, headings, bulleted lists, numbered lists
- Import `.txt` or `.md` files into a new document or append them into an existing draft
- Seeded demo users to simulate ownership and sharing
- Clear separation between documents you own and documents shared with you
- SQLite persistence for documents and sharing relationships
- Automated tests covering creation, save/reopen, sharing, and file import

## Tech Stack

- Python 3.11+
- Flask
- SQLite
- Vanilla HTML, CSS, and JavaScript

## Local Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python app.py
```

4. Open `http://127.0.0.1:5000`

## Running Tests

```bash
python -m unittest discover -s tests
```

## Demo Users

- `Ajaia` / `ajaia@example.com`
- `Nina` / `nina@example.com`
- `Marco` / `marco@example.com`

There is no password flow in this timeboxed version. The user chooser on the landing page acts as lightweight mocked auth so sharing is easy to demonstrate locally.

## File Upload Notes

- Supported file types: `.txt`, `.md`
- Files must be UTF-8 encoded
- Imported files are converted into editable HTML and persisted with the document

## Project Files

- `app.py`: Flask app, routes, persistence helpers, and import logic
- `schema.sql`: SQLite schema
- `templates/`: HTML templates
- `static/`: CSS and editor JavaScript
- `tests/`: automated tests
- `ARCHITECTURE.md`: architecture notes and prioritization
- `AI_WORKFLOW.md`: AI-native workflow note
- `SUBMISSION.md`: submission inventory

## Limitations

- Rich-text editing uses `document.execCommand`, which is simple and widely supported enough for a prototype but not ideal for a production-grade editor
- Real authentication, granular permissions, concurrent editing, comments, and version history were intentionally deprioritized
- Markdown import is intentionally lightweight rather than fully spec-compliant
