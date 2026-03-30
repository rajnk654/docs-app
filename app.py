import html
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "app.db"

SCRIPT_TAG_RE = re.compile(r"<\s*(script|style).*?>.*?<\s*/\s*\1\s*>", re.IGNORECASE | re.DOTALL)
EVENT_HANDLER_RE = re.compile(r"\son[a-zA-Z]+\s*=\s*(['\"]).*?\1", re.IGNORECASE | re.DOTALL)
JAVASCRIPT_URL_RE = re.compile(r"javascript\s*:", re.IGNORECASE)


def create_app(test_config: Optional[dict] = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY="development-secret-key",
        DATABASE=str(DATABASE_PATH),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        SUPPORTED_UPLOADS={".txt", ".md"},
    )

    if test_config:
        app.config.update(test_config)

    @app.before_request
    def load_current_user() -> None:
        g.user = None
        user_id = session.get("user_id")
        if user_id:
            g.user = get_user_by_id(user_id)

    @app.context_processor
    def inject_helpers():
        return {"current_user": g.get("user")}

    @app.route("/", methods=["GET", "POST"])
    def home():
        if request.method == "POST":
            selected_user = request.form.get("user_id", type=int)
            if not selected_user or not get_user_by_id(selected_user):
                flash("Please choose a valid demo user.", "error")
                return redirect(url_for("home"))

            session["user_id"] = selected_user
            flash("Signed in successfully.", "success")
            return redirect(url_for("dashboard"))

        return render_template("login.html", users=list_users())

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        flash("Signed out.", "success")
        return redirect(url_for("home"))

    @app.route("/dashboard")
    @require_login
    def dashboard():
        return render_template(
            "dashboard.html",
            owned_docs=list_owned_documents(g.user["id"]),
            shared_docs=list_shared_documents(g.user["id"]),
            supported_uploads=", ".join(sorted(app.config["SUPPORTED_UPLOADS"])),
        )

    @app.route("/documents/new", methods=["POST"])
    @require_login
    def create_document_route():
        title = request.form.get("title", "").strip() or "Untitled document"
        doc_id = create_document(g.user["id"], title)
        flash("Document created.", "success")
        return redirect(url_for("open_document", doc_id=doc_id))

    @app.route("/documents/<int:doc_id>")
    @require_login
    def open_document(doc_id: int):
        document = get_accessible_document(doc_id, g.user["id"])
        if not document:
            abort(404)

        collaborators = list_document_shares(doc_id)
        return render_template(
            "editor.html",
            document=document,
            collaborators=collaborators,
            users=list_other_users(document["owner_id"]),
            supported_uploads=", ".join(sorted(app.config["SUPPORTED_UPLOADS"])),
        )

    @app.route("/documents/<int:doc_id>/save", methods=["POST"])
    @require_login
    def save_document(doc_id: int):
        document = get_accessible_document(doc_id, g.user["id"])
        if not document:
            abort(404)

        title = request.form.get("title", "").strip() or "Untitled document"
        content = sanitize_html(request.form.get("content", ""))
        update_document(doc_id, title, content)
        flash("Document saved.", "success")
        return redirect(url_for("open_document", doc_id=doc_id))

    @app.route("/documents/<int:doc_id>/share", methods=["POST"])
    @require_login
    def share_document_route(doc_id: int):
        document = get_owned_document(doc_id, g.user["id"])
        if not document:
            abort(404)

        target_user_id = request.form.get("target_user_id", type=int)
        if not target_user_id:
            flash("Choose a user to share with.", "error")
            return redirect(url_for("open_document", doc_id=doc_id))

        if target_user_id == g.user["id"]:
            flash("You already own this document.", "error")
            return redirect(url_for("open_document", doc_id=doc_id))

        target_user = get_user_by_id(target_user_id)
        if not target_user:
            flash("That user does not exist.", "error")
            return redirect(url_for("open_document", doc_id=doc_id))

        share_document(doc_id, g.user["id"], target_user_id)
        flash(f'Shared with {target_user["name"]}.', "success")
        return redirect(url_for("open_document", doc_id=doc_id))

    @app.route("/documents/import", methods=["POST"])
    @require_login
    def import_document():
        upload = request.files.get("file")
        if not upload or not upload.filename:
            flash("Choose a .txt or .md file to import.", "error")
            return redirect(url_for("dashboard"))

        suffix = Path(upload.filename).suffix.lower()
        if suffix not in app.config["SUPPORTED_UPLOADS"]:
            flash("Unsupported file type. Use .txt or .md.", "error")
            return redirect(url_for("dashboard"))

        raw_bytes = upload.read()
        try:
            raw_text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            flash("Only UTF-8 text files are supported.", "error")
            return redirect(url_for("dashboard"))

        title = Path(upload.filename).stem or "Imported document"
        html_content = convert_uploaded_text_to_html(raw_text, suffix)
        doc_id = create_document(g.user["id"], title, html_content)
        flash("File imported as a new document.", "success")
        return redirect(url_for("open_document", doc_id=doc_id))

    @app.route("/documents/<int:doc_id>/import", methods=["POST"])
    @require_login
    def import_into_document(doc_id: int):
        document = get_accessible_document(doc_id, g.user["id"])
        if not document:
            abort(404)

        upload = request.files.get("file")
        if not upload or not upload.filename:
            flash("Choose a .txt or .md file to import.", "error")
            return redirect(url_for("open_document", doc_id=doc_id))

        suffix = Path(upload.filename).suffix.lower()
        if suffix not in app.config["SUPPORTED_UPLOADS"]:
            flash("Unsupported file type. Use .txt or .md.", "error")
            return redirect(url_for("open_document", doc_id=doc_id))

        raw_bytes = upload.read()
        try:
            raw_text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            flash("Only UTF-8 text files are supported.", "error")
            return redirect(url_for("open_document", doc_id=doc_id))

        imported_html = convert_uploaded_text_to_html(raw_text, suffix)
        merged_content = (document["content"] or "") + imported_html
        update_document(doc_id, document["title"], sanitize_html(merged_content))
        flash("Imported content appended to the current document.", "success")
        return redirect(url_for("open_document", doc_id=doc_id))

    with app.app_context():
        init_db()

    return app


def require_login(view_func):
    def wrapped_view(*args, **kwargs):
        if not g.get("user"):
            flash("Please choose a demo user to continue.", "error")
            return redirect(url_for("home"))
        return view_func(*args, **kwargs)

    wrapped_view.__name__ = view_func.__name__
    return wrapped_view


def current_app():
    from flask import current_app as flask_current_app

    return flask_current_app


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app().config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    app = current_app()
    app.teardown_appcontext(close_db)
    schema_path = BASE_DIR / "schema.sql"
    db = get_db()
    with open(schema_path, "r", encoding="utf-8") as schema_file:
        db.executescript(schema_file.read())
    seed_users(db)
    db.commit()


def seed_users(db) -> None:
    users = [
        ("Ajaia", "ajaia@example.com"),
        ("Nina", "nina@example.com"),
        ("Marco", "marco@example.com"),
    ]
    db.executemany(
        "INSERT OR IGNORE INTO users (name, email) VALUES (?, ?)",
        users,
    )


def list_users():
    return get_db().execute("SELECT id, name, email FROM users ORDER BY name").fetchall()


def list_other_users(user_id: int):
    return get_db().execute(
        "SELECT id, name, email FROM users WHERE id != ? ORDER BY name",
        (user_id,),
    ).fetchall()


def get_user_by_id(user_id: int):
    return get_db().execute(
        "SELECT id, name, email FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()


def create_document(owner_id: int, title: str, content: str = "") -> int:
    now = datetime.utcnow().isoformat(timespec="seconds")
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO documents (owner_id, title, content, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (owner_id, title, sanitize_html(content), now, now),
    )
    db.commit()
    return int(cursor.lastrowid)


def update_document(doc_id: int, title: str, content: str) -> None:
    now = datetime.utcnow().isoformat(timespec="seconds")
    db = get_db()
    db.execute(
        """
        UPDATE documents
        SET title = ?, content = ?, updated_at = ?
        WHERE id = ?
        """,
        (title, content, now, doc_id),
    )
    db.commit()


def list_owned_documents(user_id: int):
    return get_db().execute(
        """
        SELECT d.id, d.title, d.updated_at, u.name AS owner_name
        FROM documents d
        JOIN users u ON u.id = d.owner_id
        WHERE d.owner_id = ?
        ORDER BY d.updated_at DESC
        """,
        (user_id,),
    ).fetchall()


def list_shared_documents(user_id: int):
    return get_db().execute(
        """
        SELECT d.id, d.title, d.updated_at, u.name AS owner_name
        FROM document_shares s
        JOIN documents d ON d.id = s.document_id
        JOIN users u ON u.id = d.owner_id
        WHERE s.user_id = ?
        ORDER BY d.updated_at DESC
        """,
        (user_id,),
    ).fetchall()


def get_owned_document(doc_id: int, owner_id: int):
    return get_db().execute(
        """
        SELECT d.id, d.owner_id, d.title, d.content, d.created_at, d.updated_at, u.name AS owner_name
        FROM documents d
        JOIN users u ON u.id = d.owner_id
        WHERE d.id = ? AND d.owner_id = ?
        """,
        (doc_id, owner_id),
    ).fetchone()


def get_accessible_document(doc_id: int, user_id: int):
    return get_db().execute(
        """
        SELECT d.id, d.owner_id, d.title, d.content, d.created_at, d.updated_at, u.name AS owner_name
        FROM documents d
        JOIN users u ON u.id = d.owner_id
        LEFT JOIN document_shares s ON s.document_id = d.id AND s.user_id = ?
        WHERE d.id = ? AND (d.owner_id = ? OR s.user_id = ?)
        """,
        (user_id, doc_id, user_id, user_id),
    ).fetchone()


def share_document(doc_id: int, owner_id: int, user_id: int) -> None:
    db = get_db()
    db.execute(
        """
        INSERT OR IGNORE INTO document_shares (document_id, owner_id, user_id)
        VALUES (?, ?, ?)
        """,
        (doc_id, owner_id, user_id),
    )
    db.commit()


def list_document_shares(doc_id: int):
    return get_db().execute(
        """
        SELECT u.id, u.name, u.email
        FROM document_shares s
        JOIN users u ON u.id = s.user_id
        WHERE s.document_id = ?
        ORDER BY u.name
        """,
        (doc_id,),
    ).fetchall()


def sanitize_html(content: str) -> str:
    content = content or ""
    sanitized = SCRIPT_TAG_RE.sub("", content)
    sanitized = EVENT_HANDLER_RE.sub("", sanitized)
    sanitized = JAVASCRIPT_URL_RE.sub("", sanitized)
    return sanitized.strip()


def convert_uploaded_text_to_html(raw_text: str, suffix: str) -> str:
    lines = raw_text.replace("\r\n", "\n").split("\n")
    if suffix == ".md":
        return markdownish_to_html(lines)
    return plaintext_to_html(lines)


def plaintext_to_html(lines) -> str:
    blocks = []
    for line in lines:
        escaped = html.escape(line.strip())
        if not escaped:
            continue
        blocks.append(f"<p>{escaped}</p>")
    return "".join(blocks) or "<p></p>"


def markdownish_to_html(lines) -> str:
    parts = []
    list_mode = None
    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped:
            if list_mode:
                parts.append(f"</{list_mode}>")
                list_mode = None
            continue

        if stripped.startswith("# "):
            if list_mode:
                parts.append(f"</{list_mode}>")
                list_mode = None
            parts.append(f"<h1>{html.escape(stripped[2:].strip())}</h1>")
            continue

        if stripped.startswith("## "):
            if list_mode:
                parts.append(f"</{list_mode}>")
                list_mode = None
            parts.append(f"<h2>{html.escape(stripped[3:].strip())}</h2>")
            continue

        if re.match(r"^(\-|\*)\s+", stripped):
            if list_mode != "ul":
                if list_mode:
                    parts.append(f"</{list_mode}>")
                parts.append("<ul>")
                list_mode = "ul"
            item = re.sub(r"^(\-|\*)\s+", "", stripped)
            parts.append(f"<li>{html.escape(item)}</li>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            if list_mode != "ol":
                if list_mode:
                    parts.append(f"</{list_mode}>")
                parts.append("<ol>")
                list_mode = "ol"
            item = re.sub(r"^\d+\.\s+", "", stripped)
            parts.append(f"<li>{html.escape(item)}</li>")
            continue

        if list_mode:
            parts.append(f"</{list_mode}>")
            list_mode = None
        paragraph = html.escape(stripped)
        paragraph = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", paragraph)
        paragraph = re.sub(r"\*(.+?)\*", r"<em>\1</em>", paragraph)
        parts.append(f"<p>{paragraph}</p>")

    if list_mode:
        parts.append(f"</{list_mode}>")
    return "".join(parts) or "<p></p>"


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
