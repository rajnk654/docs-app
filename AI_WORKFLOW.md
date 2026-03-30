# AI Workflow Note

## AI tools used

- Codex for scaffolding, implementation, refactoring, and documentation support

## Where AI materially sped up the work

- Turning the product brief into an implementation plan and file structure
- Generating the first pass of the Flask routes, persistence helpers, templates, and CSS
- Drafting the submission artifacts quickly so the engineering work and documentation stayed aligned

## What I changed or rejected

- I tightened the initial app structure so the Flask app could be created in test mode with a separate database
- I rejected broader file type support like `.docx` because it would add parsing complexity without improving the core evaluation goals much
- I simplified the sharing model to owner-granted access only, which better fit the scope
- I adjusted the generated UI copy and styling so the product felt more intentional and readable

## How I verified correctness and quality

- Added automated tests for create, save, share, reopen, and markdown import flows
- Kept the persistence model explicit and easy to inspect in SQLite
- Preserved formatting by storing HTML and rehydrating the editor with saved content
- Added validation and flash-message error handling for invalid users, uploads, and share actions
- Reviewed the UX for clear owned versus shared states and obvious supported file types
