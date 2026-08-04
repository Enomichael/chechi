# Okafor Uchechi Janet — Portfolio (Flask + SQLite)

A real backend portfolio site: a public page anyone can view (like a supervisor),
and a private admin dashboard to add/edit/delete everything — including uploading
actual project files (PDF, Word, PowerPoint, ZIP, images, video) instead of just links.

## What's inside
- Public portfolio page: About, Education, Experience, Projects, Articles, Contact
- Admin dashboard (`/admin`) — login required — to edit the profile photo, bio,
  add/edit/delete education, experience, projects, and articles
- Projects and articles support real file uploads, stored on the server and
  downloadable/viewable straight from the public page
- SQLite database (`portfolio.db`) — created automatically the first time you run the app

## 1. Setup (Windows)

Open a terminal in this folder, then:

```
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
py app.py
```

Then open **http://127.0.0.1:5000** in your browser. The database and upload folders
are created automatically the first time the app runs.

## 2. Setup (Mac/Linux)

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

## 3. Logging in as admin

Go to **http://127.0.0.1:5000/admin/login**

- Username: `admin`
- Password: `janet2026`

Change this password immediately from the dashboard (**Change password** link)
once you're set up — treat it like any other password.

## 4. Before your supervisor sees it — two things to change

1. **Change the admin password** (see above).
2. Open `app.py` and change this line near the top to a random string of your own:
   ```python
   app.secret_key = "change-this-secret-key-before-deploying"
   ```
   This key protects login sessions — don't leave the placeholder value in place
   if the site goes anywhere public.

## 5. Letting your supervisor view it

Right now the app only runs on your own computer (`127.0.0.1` = "this machine only").
To let someone else open the link, you have two options:

**Quick and temporary** — same Wi-Fi network:
Run `py app.py`, find your computer's local IP address (Windows: `ipconfig`, look for
"IPv4 Address"), then share `http://YOUR-IP:5000` with them while your computer and
the app are running. This stops working once you close the app or leave the network.

**Permanent link** — deploy it for free:
Services like **Render** or **Railway** can host this for free and give you a
permanent URL you can send anyone, anytime. Both work well with a Flask app like
this one. A few notes if you deploy:
- Set the `SECRET_KEY` as an environment variable rather than leaving it in the code.
- Free tiers on some hosts reset the filesystem on redeploy/restart, which would
  wipe uploaded files and the database — if that matters, look for a host or plan
  with a persistent disk/volume (Railway offers volumes; Render offers persistent
  disks on paid plans).
- Ask me for step-by-step deployment help when you're ready — I can walk it through.

## 6. File structure

```
app.py                  → all backend logic and routes
requirements.txt        → Python packages needed
templates/               → all HTML pages (Jinja2)
static/css/style.css     → styling
static/uploads/photos/   → uploaded profile photos
static/uploads/projects/ → uploaded project files, cover images, and article files
portfolio.db             → SQLite database (created automatically)
```

## 7. Common issues

- **"database is locked"** — close DB Browser for SQLite if you have `portfolio.db`
  open in it while the app is running.
- **Port already in use** — another program is using port 5000. Stop it, or run
  `py app.py` with a different port by editing the last line of `app.py`:
  `app.run(debug=True, port=5050)`.
