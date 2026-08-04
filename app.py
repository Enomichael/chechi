import os
import sqlite3
import uuid
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, send_from_directory, abort
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "portfolio.db")
UPLOAD_PHOTOS = os.path.join(BASE_DIR, "static", "uploads", "photos")
UPLOAD_PROJECTS = os.path.join(BASE_DIR, "static", "uploads", "projects")

ALLOWED_PHOTO_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
ALLOWED_PROJECT_EXT = {"pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx",
                        "zip", "png", "jpg", "jpeg", "gif", "webp", "mp4", "txt"}

DEFAULT_ADMIN_USER = "admin"
DEFAULT_ADMIN_PASS = "janet2026"  # change this after first login from the dashboard

app = Flask(__name__)
app.secret_key = "change-this-secret-key-before-deploying"  # treat like a password: replace before going live
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25MB max upload

os.makedirs(UPLOAD_PHOTOS, exist_ok=True)
os.makedirs(UPLOAD_PROJECTS, exist_ok=True)


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS admin_user (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS profile (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        name TEXT, badge TEXT, tagline TEXT, bio TEXT,
        photo_filename TEXT, location TEXT, status TEXT,
        email TEXT, phone TEXT,
        linkedin TEXT, twitter TEXT, instagram TEXT, github TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS about (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        body TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS education (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        degree TEXT, institution TEXT, period TEXT, description TEXT,
        sort_order INTEGER DEFAULT 0
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS experience (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT, org TEXT, period TEXT, description TEXT,
        sort_order INTEGER DEFAULT 0
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS project (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT, description TEXT, tags TEXT,
        cover_filename TEXT,
        file_filename TEXT, file_original_name TEXT,
        created_at TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS article (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT, excerpt TEXT, date TEXT,
        file_filename TEXT, file_original_name TEXT, link TEXT
    )""")

    # Seed admin user
    row = c.execute("SELECT * FROM admin_user WHERE username = ?", (DEFAULT_ADMIN_USER,)).fetchone()
    if not row:
        c.execute("INSERT INTO admin_user (username, password_hash) VALUES (?, ?)",
                   (DEFAULT_ADMIN_USER, generate_password_hash(DEFAULT_ADMIN_PASS)))

    # Seed profile
    row = c.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    if not row:
        c.execute("""INSERT INTO profile
            (id, name, badge, tagline, bio, photo_filename, location, status,
             email, phone, linkedin, twitter, instagram, github)
            VALUES (1, ?, ?, ?, ?, '', ?, ?, ?, ?, '', '', '', '')""",
            ("Okafor Uchechi Janet",
             "Open to IT Internships",
             "Mass Communication Student — Anchor University · Building into IT",
             "Telling stories through media, and now learning to build the systems that carry them. "
             "I'm bridging communication and technology, one project at a time.",
             "Nigeria",
             "Status: Active",
             "okafor.janet@example.com",
             "+234 000 000 0000"))

    row = c.execute("SELECT * FROM about WHERE id = 1").fetchone()
    if not row:
        c.execute("""INSERT INTO about (id, body) VALUES (1, ?)""",
            ("I'm a Mass Communication student at Anchor University with a growing focus on Information "
             "Technology. My background in media has sharpened how I research, structure, and communicate "
             "ideas — skills I now bring into building websites, tools, and digital products. I'm currently "
             "developing my technical foundation and looking for an IT internship where I can learn fast, "
             "contribute early, and grow into a hybrid media-and-tech role.",))

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login", next=request.path))
        return f(*args, **kwargs)
    return wrapped


def allowed_file(filename, allowed_set):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_set


def save_upload(file_storage, folder, allowed_set):
    """Saves an uploaded file with a unique name. Returns (stored_filename, original_filename) or (None, None)."""
    if not file_storage or file_storage.filename == "":
        return None, None
    original = secure_filename(file_storage.filename)
    if not allowed_file(original, allowed_set):
        return None, None
    ext = original.rsplit(".", 1)[1].lower()
    stored = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(folder, stored))
    return stored, original


def delete_file_quietly(folder, filename):
    if not filename:
        return
    path = os.path.join(folder, filename)
    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    conn = get_db()
    profile = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    about = conn.execute("SELECT * FROM about WHERE id = 1").fetchone()
    education = conn.execute("SELECT * FROM education ORDER BY sort_order ASC, id DESC").fetchall()
    experience = conn.execute("SELECT * FROM experience ORDER BY sort_order ASC, id DESC").fetchall()
    projects = conn.execute("SELECT * FROM project ORDER BY id DESC").fetchall()
    articles = conn.execute("SELECT * FROM article ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", profile=profile, about=about,
                            education=education, experience=experience,
                            projects=projects, articles=articles)


@app.route("/projects/download/<int:project_id>")
def download_project(project_id):
    conn = get_db()
    proj = conn.execute("SELECT * FROM project WHERE id = ?", (project_id,)).fetchone()
    conn.close()
    if not proj or not proj["file_filename"]:
        abort(404)
    return send_from_directory(UPLOAD_PROJECTS, proj["file_filename"],
                                as_attachment=False,
                                download_name=proj["file_original_name"] or proj["file_filename"])


@app.route("/articles/download/<int:article_id>")
def download_article(article_id):
    conn = get_db()
    art = conn.execute("SELECT * FROM article WHERE id = ?", (article_id,)).fetchone()
    conn.close()
    if not art or not art["file_filename"]:
        abort(404)
    return send_from_directory(UPLOAD_PROJECTS, art["file_filename"],
                                as_attachment=False,
                                download_name=art["file_original_name"] or art["file_filename"])


# ---------------------------------------------------------------------------
# Admin auth routes
# ---------------------------------------------------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM admin_user WHERE username = ?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["admin_logged_in"] = True
            session["admin_username"] = username
            flash("Welcome back — edit mode is on.", "success")
            next_url = request.args.get("next") or url_for("admin_dashboard")
            return redirect(next_url)
        flash("Incorrect username or password.", "error")
    return render_template("login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("You've been logged out.", "success")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Admin dashboard
# ---------------------------------------------------------------------------
@app.route("/admin")
@login_required
def admin_dashboard():
    conn = get_db()
    profile = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    about = conn.execute("SELECT * FROM about WHERE id = 1").fetchone()
    education = conn.execute("SELECT * FROM education ORDER BY sort_order ASC, id DESC").fetchall()
    experience = conn.execute("SELECT * FROM experience ORDER BY sort_order ASC, id DESC").fetchall()
    projects = conn.execute("SELECT * FROM project ORDER BY id DESC").fetchall()
    articles = conn.execute("SELECT * FROM article ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("dashboard.html", profile=profile, about=about,
                            education=education, experience=experience,
                            projects=projects, articles=articles)


# --- Profile & About ---
@app.route("/admin/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    conn = get_db()
    profile = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    if request.method == "POST":
        photo_filename = profile["photo_filename"]
        upload = request.files.get("photo_file")
        if upload and upload.filename:
            stored, _ = save_upload(upload, UPLOAD_PHOTOS, ALLOWED_PHOTO_EXT)
            if stored:
                delete_file_quietly(UPLOAD_PHOTOS, photo_filename)
                photo_filename = stored
            else:
                flash("That photo file type isn't supported.", "error")

        conn.execute("""UPDATE profile SET name=?, badge=?, tagline=?, bio=?, photo_filename=?,
                         location=?, status=?, email=?, phone=?, linkedin=?, twitter=?, instagram=?, github=?
                         WHERE id = 1""",
            (request.form.get("name", "").strip(),
             request.form.get("badge", "").strip(),
             request.form.get("tagline", "").strip(),
             request.form.get("bio", "").strip(),
             photo_filename,
             request.form.get("location", "").strip(),
             request.form.get("status", "").strip(),
             request.form.get("email", "").strip(),
             request.form.get("phone", "").strip(),
             request.form.get("linkedin", "").strip(),
             request.form.get("twitter", "").strip(),
             request.form.get("instagram", "").strip(),
             request.form.get("github", "").strip()))
        conn.commit()
        conn.close()
        flash("Profile updated.", "success")
        return redirect(url_for("admin_dashboard"))
    conn.close()
    return render_template("edit_profile.html", profile=profile)


@app.route("/admin/about/edit", methods=["GET", "POST"])
@login_required
def edit_about():
    conn = get_db()
    about = conn.execute("SELECT * FROM about WHERE id = 1").fetchone()
    if request.method == "POST":
        conn.execute("UPDATE about SET body = ? WHERE id = 1",
                      (request.form.get("body", "").strip(),))
        conn.commit()
        conn.close()
        flash("About section updated.", "success")
        return redirect(url_for("admin_dashboard"))
    conn.close()
    return render_template("edit_about.html", about=about)


# --- Education ---
@app.route("/admin/education/add", methods=["GET", "POST"])
@app.route("/admin/education/edit/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit_education(item_id=None):
    conn = get_db()
    item = None
    if item_id:
        item = conn.execute("SELECT * FROM education WHERE id = ?", (item_id,)).fetchone()
        if not item:
            conn.close()
            abort(404)
    if request.method == "POST":
        degree = request.form.get("degree", "").strip()
        institution = request.form.get("institution", "").strip()
        period = request.form.get("period", "").strip()
        description = request.form.get("description", "").strip()
        if item_id:
            conn.execute("UPDATE education SET degree=?, institution=?, period=?, description=? WHERE id=?",
                         (degree, institution, period, description, item_id))
        else:
            conn.execute("INSERT INTO education (degree, institution, period, description) VALUES (?,?,?,?)",
                         (degree, institution, period, description))
        conn.commit()
        conn.close()
        flash("Education saved.", "success")
        return redirect(url_for("admin_dashboard"))
    conn.close()
    return render_template("edit_education.html", item=item)


@app.route("/admin/education/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_education(item_id):
    conn = get_db()
    conn.execute("DELETE FROM education WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    flash("Education entry deleted.", "success")
    return redirect(url_for("admin_dashboard"))


# --- Experience ---
@app.route("/admin/experience/add", methods=["GET", "POST"])
@app.route("/admin/experience/edit/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit_experience(item_id=None):
    conn = get_db()
    item = None
    if item_id:
        item = conn.execute("SELECT * FROM experience WHERE id = ?", (item_id,)).fetchone()
        if not item:
            conn.close()
            abort(404)
    if request.method == "POST":
        role = request.form.get("role", "").strip()
        org = request.form.get("org", "").strip()
        period = request.form.get("period", "").strip()
        description = request.form.get("description", "").strip()
        if item_id:
            conn.execute("UPDATE experience SET role=?, org=?, period=?, description=? WHERE id=?",
                         (role, org, period, description, item_id))
        else:
            conn.execute("INSERT INTO experience (role, org, period, description) VALUES (?,?,?,?)",
                         (role, org, period, description))
        conn.commit()
        conn.close()
        flash("Experience saved.", "success")
        return redirect(url_for("admin_dashboard"))
    conn.close()
    return render_template("edit_experience.html", item=item)


@app.route("/admin/experience/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_experience(item_id):
    conn = get_db()
    conn.execute("DELETE FROM experience WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    flash("Experience entry deleted.", "success")
    return redirect(url_for("admin_dashboard"))


# --- Projects (file upload instead of link) ---
@app.route("/admin/project/add", methods=["GET", "POST"])
@app.route("/admin/project/edit/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit_project(item_id=None):
    conn = get_db()
    item = None
    if item_id:
        item = conn.execute("SELECT * FROM project WHERE id = ?", (item_id,)).fetchone()
        if not item:
            conn.close()
            abort(404)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        tags = request.form.get("tags", "").strip()

        cover_filename = item["cover_filename"] if item else None
        cover_upload = request.files.get("cover_file")
        if cover_upload and cover_upload.filename:
            stored, _ = save_upload(cover_upload, UPLOAD_PROJECTS, ALLOWED_PHOTO_EXT)
            if stored:
                if item:
                    delete_file_quietly(UPLOAD_PROJECTS, cover_filename)
                cover_filename = stored
            else:
                flash("Cover image type not supported.", "error")

        file_filename = item["file_filename"] if item else None
        file_original = item["file_original_name"] if item else None
        project_upload = request.files.get("project_file")
        if project_upload and project_upload.filename:
            stored, original = save_upload(project_upload, UPLOAD_PROJECTS, ALLOWED_PROJECT_EXT)
            if stored:
                if item:
                    delete_file_quietly(UPLOAD_PROJECTS, file_filename)
                file_filename, file_original = stored, original
            else:
                flash("That project file type isn't supported.", "error")

        if not title:
            flash("Please give the project a title.", "error")
        elif not item and not file_filename:
            flash("Please upload a project file.", "error")
        else:
            if item:
                conn.execute("""UPDATE project SET title=?, description=?, tags=?, cover_filename=?,
                                 file_filename=?, file_original_name=? WHERE id=?""",
                             (title, description, tags, cover_filename, file_filename, file_original, item_id))
            else:
                conn.execute("""INSERT INTO project
                                 (title, description, tags, cover_filename, file_filename, file_original_name, created_at)
                                 VALUES (?,?,?,?,?,?,?)""",
                             (title, description, tags, cover_filename, file_filename, file_original,
                              datetime.utcnow().isoformat()))
            conn.commit()
            conn.close()
            flash("Project saved.", "success")
            return redirect(url_for("admin_dashboard"))
    conn.close()
    return render_template("edit_project.html", item=item)


@app.route("/admin/project/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_project(item_id):
    conn = get_db()
    item = conn.execute("SELECT * FROM project WHERE id = ?", (item_id,)).fetchone()
    if item:
        delete_file_quietly(UPLOAD_PROJECTS, item["cover_filename"])
        delete_file_quietly(UPLOAD_PROJECTS, item["file_filename"])
        conn.execute("DELETE FROM project WHERE id = ?", (item_id,))
        conn.commit()
    conn.close()
    flash("Project deleted.", "success")
    return redirect(url_for("admin_dashboard"))


# --- Articles ---
@app.route("/admin/article/add", methods=["GET", "POST"])
@app.route("/admin/article/edit/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit_article(item_id=None):
    conn = get_db()
    item = None
    if item_id:
        item = conn.execute("SELECT * FROM article WHERE id = ?", (item_id,)).fetchone()
        if not item:
            conn.close()
            abort(404)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        excerpt = request.form.get("excerpt", "").strip()
        date = request.form.get("date", "").strip()
        link = request.form.get("link", "").strip()

        file_filename = item["file_filename"] if item else None
        file_original = item["file_original_name"] if item else None
        upload = request.files.get("article_file")
        if upload and upload.filename:
            stored, original = save_upload(upload, UPLOAD_PROJECTS, ALLOWED_PROJECT_EXT)
            if stored:
                if item:
                    delete_file_quietly(UPLOAD_PROJECTS, file_filename)
                file_filename, file_original = stored, original
            else:
                flash("That file type isn't supported.", "error")

        if not title:
            flash("Please give the article a title.", "error")
        else:
            if item:
                conn.execute("""UPDATE article SET title=?, excerpt=?, date=?, file_filename=?,
                                 file_original_name=?, link=? WHERE id=?""",
                             (title, excerpt, date, file_filename, file_original, link, item_id))
            else:
                conn.execute("""INSERT INTO article (title, excerpt, date, file_filename, file_original_name, link)
                                 VALUES (?,?,?,?,?,?)""",
                             (title, excerpt, date, file_filename, file_original, link))
            conn.commit()
            conn.close()
            flash("Article saved.", "success")
            return redirect(url_for("admin_dashboard"))
    conn.close()
    return render_template("edit_article.html", item=item)


@app.route("/admin/article/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_article(item_id):
    conn = get_db()
    item = conn.execute("SELECT * FROM article WHERE id = ?", (item_id,)).fetchone()
    if item:
        delete_file_quietly(UPLOAD_PROJECTS, item["file_filename"])
        conn.execute("DELETE FROM article WHERE id = ?", (item_id,))
        conn.commit()
    conn.close()
    flash("Article deleted.", "success")
    return redirect(url_for("admin_dashboard"))


# --- Change password ---
@app.route("/admin/password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM admin_user WHERE username = ?",
                             (session["admin_username"],)).fetchone()
        if not user or not check_password_hash(user["password_hash"], current):
            flash("Current password is incorrect.", "error")
        elif len(new) < 4:
            flash("New password should be at least 4 characters.", "error")
        else:
            conn.execute("UPDATE admin_user SET password_hash = ? WHERE username = ?",
                         (generate_password_hash(new), session["admin_username"]))
            conn.commit()
            flash("Password updated.", "success")
            conn.close()
            return redirect(url_for("admin_dashboard"))
        conn.close()
    return render_template("change_password.html")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
else:
    init_db()
