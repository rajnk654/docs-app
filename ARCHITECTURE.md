# Architecture Note

## What I prioritized

I prioritized a complete end-to-end workflow over deeper complexity in any single area:

- Fast document creation and reopening
- A usable browser editor with basic formatting
- A simple but clear sharing model
- Persistence that survives refreshes and user switching
- Deliverables that make the project easy to run and review

## System design

The app uses a single Flask server-rendered application with SQLite persistence.

- `users` stores seeded demo accounts
- `documents` stores owner, title, HTML content, and timestamps
- `document_shares` stores which users have access to which documents

The browser editor is built with `contenteditable`, a hidden input, and a small formatting toolbar. Document content is saved as sanitized HTML so styling is preserved when reopening a document.

## Product decisions

- I used seeded users instead of full authentication to keep the timebox focused on collaboration workflows.
- I supported `.txt` and `.md` imports because they are product-relevant and easy to explain in the UI.
- Owned and shared documents are separated on the dashboard so the sharing model is obvious at a glance.
- Sharing is owner-driven, which keeps permission logic small and understandable.

## Tradeoffs and deprioritization

- No real-time collaboration or presence indicators
- No revision history, comments, or suggestion mode
- No attachment library beyond text import
- Sanitization is lightweight and appropriate for a prototype, not hardened for untrusted production traffic
- The editor intentionally favors speed of delivery over the sophistication of a library like ProseMirror or Slate
