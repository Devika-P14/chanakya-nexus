import base64
import socket
from flask import Flask, jsonify, redirect, render_template_string, request, session, url_for
from dsa_engine import ChanakyaNexusEngine
from storage import load_state, save_state

app = Flask(__name__)
app.secret_key = "chanakya_nexus_university_secret_key"

engine = ChanakyaNexusEngine()

PROGRAMME_CHOICES = [
    "B.Tech CSAI",
    "B.Tech EECS",
    "B.Tech EVE",
    "B.Tech CSE",
    "BCA",
    "MCA",
    "B.Sc Data Science",
]

YEAR_CHOICES = [
    "1st Year",
    "2nd Year",
    "3rd Year",
    "4th Year",
]


def persist():
    save_state(engine.export_state())


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def seed_initial_data():
    """Creates realistic Chanakya University demo accounts with strong salted passwords."""
    students = [
        ("sanjana", "Sanjana@2026", "Sanjana MV", "B.Tech CSAI", "2nd Year",
         "Building AI & full-stack systems, microcontroller prototypes, and NSS community initiatives.",
         "Python, Flask, PyTorch, LangChain, C++, Arduino"),
        ("arjun", "Arjun@2026", "Arjun Rao", "B.Tech CSAI", "2nd Year",
         "Interested in graph algorithms, competitive programming, and backend engineering.",
         "C++, Python, DSA, SQL, Linux"),
        ("meera", "Meera@2026", "Meera Nair", "B.Tech EECS", "2nd Year",
         "Embedded systems and robotics enthusiast working on STM32 & ESP32 sensor networks.",
         "Embedded C, ESP32, MATLAB, Verilog, Python"),
        ("rohan", "Rohan@2026", "Rohan Kulkarni", "B.Tech EVE", "3rd Year",
         "VLSI design, FPGA prototyping, and hardware-software co-design.",
         "Verilog, SystemVerilog, C++, Python"),
        ("kavya", "Kavya@2026", "Kavya Shetty", "B.Tech CSAI", "2nd Year",
         "NLP researcher and hackathon builder exploring RAG pipelines and computer vision.",
         "Python, PyTorch, LangChain, React, FastAPI"),
        ("vikram", "Vikram@2026", "Vikramaditya S", "B.Tech CSAI", "1st Year",
         "First-year CSAI student learning data structures, web dev, and open source.",
         "Python, HTML, CSS, JavaScript"),
    ]
    for u, pw, name, prog, yr, bio, skills in students:
        engine.signup(u, pw, name, prog, yr, bio, skills)

    edges = [
        ("sanjana", "arjun"),
        ("sanjana", "kavya"),
        ("arjun", "meera"),
        ("arjun", "kavya"),
        ("meera", "rohan"),
        ("kavya", "vikram"),
    ]
    for a, b in edges:
        engine.adj_list[a].add(b)
        engine.adj_list[b].add(a)

    engine.pending_requests["sanjana"].append("vikram")
    engine._push_notification("sanjana", "Vikramaditya S (@vikram) sent you a connection request.", "request")

    engine.create_community("csai_builders", "CSAI Builders Club", "AI, ML, RAG & Full-Stack projects at Chanakya University.", "sanjana")
    engine.communities["csai_builders"]["members"].update(["arjun", "kavya", "vikram"])

    engine.create_community("embedded_iot", "Embedded & Robotics Lab", "Arduino, ESP32, STM32, and VLSI hardware hackers.", "meera")
    engine.communities["embedded_iot"]["members"].update(["sanjana", "rohan"])

    engine.create_community("nss_impact", "NSS & Social Impact", "Community teaching, rural tech awareness & volunteering.", "sanjana")

    p1 = engine.create_post(
        "kavya",
        "Built a RAG PDF Assistant with LangChain & FAISS",
        "Just finished benchmarking semantic chunking on lecture notes! Using FAISS + HuggingFace embeddings cut retrieval latency under 120ms.",
        community_id="csai_builders"
    )
    engine.toggle_like("sanjana", p1)
    engine.toggle_like("arjun", p1)
    engine.add_comment("arjun", p1, "Awesome work Kavya! Did you use cosine similarity or L2 distance in FAISS?")
    parent_cid = engine.posts[p1]["comments"][0]["comment_id"]
    engine.add_comment("kavya", p1, "Normalized vectors + Inner Product (cosine similarity)!", parent_comment_id=parent_cid)

    p2 = engine.create_post(
        "arjun",
        "Visualizing BFS & Jaccard Similarity for Campus Graphs",
        "Modeling student connections as an unweighted adjacency list makes 1st/2nd/3rd degree pathfinding run in O(V + E).",
        community_id="csai_builders"
    )
    engine.toggle_like("sanjana", p2)

    p3 = engine.create_post(
        "meera",
        "ESP32 + Ultrasonic Sensor Smart Attendance Node",
        "Tested our low-power ESP32 prototype in the EECS lab today with I2C LCD feedback.",
        community_id="embedded_iot"
    )
    engine.toggle_like("rohan", p3)

    persist()


saved = load_state()
if saved:
    engine.import_state(saved)
else:
    seed_initial_data()


# ==============================================================================
# HTML TEMPLATE (V2.0)
# ==============================================================================
BASE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chanakya Nexus v2.0 | Campus DSA Network</title>
    <style>
        :root {
            --primary: #1e3a8a;
            --accent: #2563eb;
            --bg: #f1f5f9;
            --card: #ffffff;
            --text: #0f172a;
            --muted: #64748b;
            --border: #e2e8f0;
            --success: #16a34a;
            --danger: #dc2626;
        }
        * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
        body { margin: 0; background: var(--bg); color: var(--text); }
        header {
            background: var(--primary); color: white; padding: 12px 24px;
            display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;
            position: sticky; top: 0; z-index: 100; box-shadow: 0 2px 6px rgba(0,0,0,0.15);
        }
        .brand { font-size: 1.3rem; font-weight: 700; }
        .brand span { color: #93c5fd; font-weight: 400; font-size: 0.9rem; }
        .search-wrap { position: relative; width: 370px; max-width: 100%; }
        .search-wrap input {
            width: 100%; padding: 8px 14px; border-radius: 20px; border: none; outline: none; font-size: 0.9rem;
        }
        .search-results {
            position: absolute; top: 42px; left: 0; right: 0; background: white; color: var(--text);
            border-radius: 10px; box-shadow: 0 10px 25px rgba(0,0,0,0.2); display: none; z-index: 200;
            max-height: 360px; overflow-y: auto;
        }
        .search-item {
            display: block; padding: 10px 14px; text-decoration: none; color: var(--text);
            border-bottom: 1px solid var(--border);
        }
        .search-item:hover { background: #eff6ff; }
        nav a {
            color: white; text-decoration: none; margin-left: 16px; font-weight: 500; font-size: 0.95rem;
        }
        nav a:hover { text-decoration: underline; }
        .container {
            max-width: 1250px; margin: 22px auto; padding: 0 16px;
            display: grid; grid-template-columns: 285px 1fr 315px; gap: 20px;
        }
        .card {
            background: var(--card); border-radius: 12px; padding: 16px;
            border: 1px solid var(--border); margin-bottom: 16px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        }
        h2, h3, h4 { margin-top: 0; color: var(--primary); }
        .badge {
            display: inline-flex; align-items: center; gap: 6px; background: #dbeafe; color: #1e40af;
            padding: 4px 10px; border-radius: 999px; font-size: 0.78rem; margin: 3px 2px; font-weight: 500;
        }
        .badge button {
            background: none; border: none; color: #1e3a8a; font-weight: 700; cursor: pointer;
            padding: 0 2px; font-size: 0.9rem; line-height: 1;
        }
        .badge button:hover { color: var(--danger); }
        .btn {
            display: inline-block; padding: 7px 14px; border-radius: 6px; border: none;
            background: var(--accent); color: white; cursor: pointer; font-size: 0.88rem;
            text-decoration: none; font-weight: 500;
        }
        .btn:hover { opacity: 0.92; }
        .btn-sm { padding: 4px 10px; font-size: 0.8rem; }
        .btn-outline { background: transparent; border: 1px solid var(--accent); color: var(--accent); }
        .btn-danger { background: var(--danger); }
        .btn-success { background: var(--success); }
        input[type="text"], input[type="password"], textarea, select {
            width: 100%; padding: 9px; margin: 6px 0 12px; border: 1px solid #cbd5e1;
            border-radius: 6px; font-size: 0.92rem; background: #fff;
        }
        .post-img { max-width: 100%; max-height: 320px; border-radius: 8px; margin: 10px 0; display: block; }
        .comment-box {
            border-left: 2px solid #93c5fd; padding-left: 12px; margin-top: 8px; font-size: 0.9rem;
        }
        details summary { cursor: pointer; color: var(--accent); font-size: 0.82rem; font-weight: 600; }
        .flash {
            max-width: 1250px; margin: 12px auto 0; padding: 10px 16px;
            background: #dbeafe; color: #1e3a8a; border-radius: 8px; font-weight: 500;
        }
        .path-pill {
            background: #f0fdf4; border: 1px solid #86efac; color: #166534;
            padding: 8px 12px; border-radius: 8px; font-weight: 600; margin: 8px 0;
        }
        .pw-hint { font-size: 0.78rem; color: #475569; margin: -8px 0 10px; }
        .lan-banner {
            background: #eff6ff; border-bottom: 1px solid #bfdbfe; color: #1e40af;
            font-size: 0.82rem; padding: 6px 24px; text-align: center;
        }
        @media (max-width: 960px) { .container { grid-template-columns: 1fr; } }
    </style>
</head>
<body>
<header>
    <div class="brand">Chanakya Nexus <span>| v2.0 Campus Graph Network</span></div>
    {% if current_user %}
    <div class="search-wrap">
        <input type="text" id="trieSearch" placeholder="Trie search: Name, Year, Skill, or Programme..." autocomplete="off">
        <div class="search-results" id="searchDropdown"></div>
    </div>
    <nav>
        <a href="{{ url_for('home') }}">Home Feed</a>
        <a href="{{ url_for('network') }}">Network & Graph</a>
        <a href="{{ url_for('profile', username=current_user.username) }}">My Profile</a>
        <a href="{{ url_for('logout') }}">Logout ({{ current_user.username }})</a>
    </nav>
    {% endif %}
</header>
<div class="lan-banner">
    Multi-Window / Multi-Device Live URL on Same Wi-Fi: <strong>http://{{ lan_ip }}:5000</strong>
</div>

{% if msg %}
<div class="flash">{{ msg }}</div>
{% endif %}

{{ body | safe }}

<script>
const searchInput = document.getElementById('trieSearch');
const dropdown = document.getElementById('searchDropdown');
if (searchInput) {
    searchInput.addEventListener('input', async () => {
        const q = searchInput.value.trim();
        if (!q) { dropdown.style.display = 'none'; return; }
        const res = await fetch('/api/search?q=' + encodeURIComponent(q));
        const users = await res.json();
        if (!users.length) {
            dropdown.innerHTML = '<div class="search-item" style="color:#64748b;">No matching students found</div>';
        } else {
            dropdown.innerHTML = users.map(u => {
                const skillTags = (u.skills || []).slice(0, 4).map(s =>
                    `<span style="background:#e0e7ff; color:#1e3a8a; padding:1px 6px; border-radius:8px; font-size:0.72rem; margin-right:3px;">${s}</span>`
                ).join('');
                return `<a class="search-item" href="/profile/${u.username}">
                    <strong>${u.name}</strong> <span style="color:#64748b;">@${u.username}</span><br>
                    <small style="color:#334155;">${u.programme} • <b>${u.year}</b></small><br>
                    <div style="margin-top:3px;">${skillTags}</div>
                </a>`;
            }).join('');
        }
        dropdown.style.display = 'block';
    });
    document.addEventListener('click', (e) => {
        if (!searchInput.contains(e.target)) dropdown.style.display = 'none';
    });
}

function toggleOtherProgramme(selectEl, inputId) {
    const customInput = document.getElementById(inputId);
    if (!customInput) return;
    if (selectEl.value === '__OTHER__') {
        customInput.style.display = 'block';
        customInput.required = true;
        customInput.focus();
    } else {
        customInput.style.display = 'none';
        customInput.required = false;
    }
}
</script>
</body>
</html>
"""


def render_page(body_html, msg=""):
    uname = session.get("username")
    curr = engine.users.get(uname) if uname else None
    return render_template_string(BASE_HTML, body=body_html, current_user=curr, msg=msg, lan_ip=get_local_ip())


def resolve_programme(form_data):
    selected = form_data.get("programme_select", "").strip()
    if selected == "__OTHER__":
        return form_data.get("programme_other", "").strip() or "Other"
    return selected or "B.Tech CSAI"


def render_comments_tree(comments, post_id, current_username):
    if not comments:
        return ""
    html = ""
    for c in comments:
        author_name = engine.users.get(c["author"], {}).get("name", c["author"])
        edited_tag = ' <em style="color:#64748b; font-size:0.78rem;">(edited)</em>' if c.get("edited") else ""
        edit_box = ""
        if c["author"] == current_username:
            edit_box = f"""
            <details style="display:inline-block; margin-left:8px;">
                <summary>Edit</summary>
                <form method="POST" action="/post/{post_id}/comment/{c['comment_id']}/edit" style="display:flex; gap:6px; margin-top:4px;">
                    <input type="text" name="text" value="{c['text']}" required style="margin:0; padding:4px 8px; font-size:0.82rem;">
                    <button class="btn btn-sm btn-success" type="submit">Save</button>
                </form>
            </details>
            """
        html += f"""
        <div class="comment-box">
            <strong>{author_name}</strong> <span style="color:#64748b;">(@{c['author']})</span>: {c['text']}{edited_tag} {edit_box}
            <form method="POST" action="/post/{post_id}/comment" style="display:flex; gap:6px; margin-top:4px;">
                <input type="hidden" name="parent_id" value="{c['comment_id']}">
                <input type="text" name="text" placeholder="Reply to {c['author']}..." style="margin:0; padding:4px 8px; font-size:0.82rem;">
                <button class="btn btn-sm btn-outline" type="submit">Reply</button>
            </form>
            {render_comments_tree(c.get("replies", []), post_id, current_username)}
        </div>
        """
    return html


# ==============================================================================
# AUTHENTICATION ROUTES (WITH PROGRAMME & YEAR DROPDOWNS + OTHER OPTION)
# ==============================================================================
@app.route("/auth", methods=["GET", "POST"])
def auth():
    msg = request.args.get("msg", "")
    if request.method == "POST":
        action = request.form.get("action")
        if action == "login":
            ok, m = engine.login(request.form["username"], request.form["password"])
            if ok:
                session["username"] = request.form["username"].strip().lower()
                return redirect(url_for("home"))
            msg = m
        elif action == "signup":
            programme_val = resolve_programme(request.form)
            year_val = request.form.get("year_select", "1st Year").strip()
            ok, m = engine.signup(
                request.form["username"],
                request.form["password"],
                request.form["name"],
                programme_val,
                year_val,
                request.form["bio"],
                request.form["skills"],
            )
            if ok:
                persist()
                session["username"] = request.form["username"].strip().lower()
                return redirect(url_for("home"))
            msg = m

    prog_options = "".join(f'<option value="{p}">{p}</option>' for p in PROGRAMME_CHOICES) + \
                   '<option value="__OTHER__">Other (Enter custom programme)...</option>'
    year_options = "".join(f'<option value="{y}">{y}</option>' for y in YEAR_CHOICES)

    body = f"""
    <div style="max-width:950px; margin:30px auto; display:grid; grid-template-columns:1fr 1fr; gap:24px; padding:0 16px;">
        <div class="card">
            <h2>Student Login</h2>
            <p style="color:#64748b; font-size:0.88rem;">Demo logins: <b>sanjana</b> / <code>Sanjana@2026</code>, <b>arjun</b> / <code>Arjun@2026</code></p>
            <form method="POST">
                <input type="hidden" name="action" value="login">
                <label>Username</label>
                <input type="text" name="username" required placeholder="e.g. sanjana">
                <label>Password</label>
                <input type="password" name="password" required placeholder="••••••••">
                <button class="btn" type="submit">Log In</button>
            </form>
        </div>
        <div class="card">
            <h2>Create Chanakya Nexus Account</h2>
            <form method="POST">
                <input type="hidden" name="action" value="signup">
                <label>Unique Username</label>
                <input type="text" name="username" required placeholder="e.g. rahul_csai">
                <label>Strong Password (Salted PBKDF2-SHA256)</label>
                <input type="password" name="password" required
                       pattern="(?=.*\\d)(?=.*[a-z])(?=.*[A-Z])(?=.*[^A-Za-z0-9]).{{8,}}"
                       title="Min 8 chars, 1 uppercase, 1 lowercase, 1 digit, 1 special symbol">
                <div class="pw-hint">Must have ≥8 chars, 1 uppercase, 1 lowercase, 1 number & 1 special character (@, #, $, !).</div>
                <label>Full Name</label>
                <input type="text" name="name" required placeholder="Rahul Sharma">
                <label>Programme</label>
                <select name="programme_select" onchange="toggleOtherProgramme(this, 'signupOtherProg')" required>
                    {prog_options}
                </select>
                <input type="text" id="signupOtherProg" name="programme_other"
                       placeholder="Enter your programme (e.g., B.Tech Robotics)" style="display:none; margin-top:-6px;">
                <label>Academic Year</label>
                <select name="year_select" required>
                    {year_options}
                </select>
                <label>Short Bio</label>
                <input type="text" name="bio" placeholder="Interested in AI, Systems & Open Source">
                <label>Skills (comma-separated)</label>
                <input type="text" name="skills" placeholder="Python, C++, DSA, Flask">
                <button class="btn btn-success" type="submit">Sign Up</button>
            </form>
        </div>
    </div>
    """
    return render_page(body, msg)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth", msg="Logged out safely."))


# ==============================================================================
# HOME FEED, POSTS, COMMUNITIES (WITH ADD COMMUNITY BAR) & NOTIFICATIONS
# ==============================================================================
@app.route("/")
def home():
    uname = session.get("username")
    if not uname or uname not in engine.users:
        return redirect(url_for("auth"))

    comm_filter = request.args.get("community", "")
    me = engine.users[uname]
    feed = engine.get_home_feed(uname, community_filter=comm_filter)
    trending = engine.get_trending_posts()
    recs = engine.recommend_people(uname, limit=4)
    notifs = list(engine.notifications.get(uname, []))[:6]
    incoming = list(engine.pending_requests.get(uname, []))

    skills_html = "".join(f'<span class="badge">{s}</span>' for s in me["skills"])
    comm_html = f'<div style="margin-bottom:8px;"><a href="/" class="btn btn-sm {"btn" if not comm_filter else "btn-outline"}">All Feeds</a></div>'
    for cid, c in engine.communities.items():
        joined = uname in c["members"]
        btn_label = "Leave" if joined else "Join"
        btn_cls = "btn-outline" if joined else "btn"
        comm_html += f"""
        <div style="border-bottom:1px solid #e2e8f0; padding:8px 0;">
            <a href="/?community={cid}" style="font-weight:700; color:#1e3a8a; text-decoration:none;">{c['name']}</a>
            <small style="color:#64748b;">({len(c['members'])})</small>
            <div style="font-size:0.82rem; color:#475569; margin:3px 0;">{c['description']}</div>
            <form method="POST" action="/community/{cid}/toggle">
                <button class="btn btn-sm {btn_cls}" type="submit">{btn_label}</button>
            </form>
        </div>
        """

    add_community_bar = """
    <div style="margin-top:12px; padding-top:10px; border-top:1px dashed #cbd5e1;">
        <strong style="font-size:0.86rem; color:#1e3a8a;">+ Add New Campus Community</strong>
        <form method="POST" action="/community/create" style="margin-top:6px;">
            <input type="text" name="name" placeholder="Community Name (e.g., AI Research)" required style="padding:6px 8px; margin:4px 0 6px; font-size:0.84rem;">
            <input type="text" name="description" placeholder="Short description..." style="padding:6px 8px; margin:0 0 8px; font-size:0.84rem;">
            <button class="btn btn-sm btn-success" type="submit" style="width:100%;">Create Community</button>
        </form>
    </div>
    """

    left_col = f"""
    <div>
        <div class="card">
            <h3>{me['name']}</h3>
            <div style="color:#64748b; font-size:0.9rem;">@{me['username']} • {me['programme']} ({me['year']})</div>
            <p style="font-size:0.9rem;">{me['bio']}</p>
            <div>{skills_html}</div>
            <div style="margin-top:10px;">
                <a href="/profile/{uname}" class="btn btn-sm btn-outline">+ Add / Edit Skills</a>
            </div>
            <hr style="border:none; border-top:1px solid #e2e8f0; margin:12px 0;">
            <div><strong>Connections:</strong> {len(engine.adj_list[uname])}</div>
            <div><strong>Pending Requests:</strong> {len(incoming)}</div>
        </div>
        <div class="card">
            <h4>Campus Communities</h4>
            {comm_html}
            {add_community_bar}
        </div>
    </div>
    """

    comm_options = '<option value="">General Campus Feed</option>' + "".join(
        f'<option value="{cid}">{c["name"]}</option>' for cid, c in engine.communities.items()
    )

    posts_html = ""
    for p in feed:
        liked = uname in p["likes"]
        like_text = f"Unlike ({len(p['likes'])})" if liked else f"Like ({len(p['likes'])})"
        edited_badge = ' <em style="color:#64748b; font-size:0.8rem;">(edited)</em>' if p.get("edited") else ""

        owner_controls = ""
        if p["author"] == uname:
            edit_comm_opts = '<option value="">General Campus Feed</option>' + "".join(
                f'<option value="{cid}" {"selected" if p.get("community_id")==cid else ""}>{c["name"]}</option>'
                for cid, c in engine.communities.items()
            )
            owner_controls = f"""
            <form method="POST" action="/post/{p["post_id"]}/delete" style="margin:0;">
                <button class="btn btn-sm btn-danger" type="submit">Delete</button>
            </form>
            """
            edit_drawer = f"""
            <details style="margin:8px 0; background:#f8fafc; padding:8px; border-radius:8px;">
                <summary>Edit Post</summary>
                <form method="POST" action="/post/{p["post_id"]}/edit" style="margin-top:8px;">
                    <input type="text" name="title" value="{p['title']}" required>
                    <textarea name="content" rows="2" required>{p['content']}</textarea>
                    <select name="community_id">{edit_comm_opts}</select>
                    <button class="btn btn-sm btn-success" type="submit">Save Changes</button>
                </form>
            </details>
            """
        else:
            edit_drawer = ""

        img_tag = f'<img src="{p["image_data"]}" class="post-img" alt="Project attachment">' if p.get("image_data") else ""
        comm_badge = (
            f'<span class="badge" style="background:#fef3c7; color:#92400e;">{engine.communities[p["community_id"]]["name"]}</span>'
            if p.get("community_id") and p["community_id"] in engine.communities else ""
        )
        comments_html = render_comments_tree(p["comments"], p["post_id"], uname)

        posts_html += f"""
        <div class="card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div>
                    <a href="/profile/{p['author']}" style="text-decoration:none; color:#1e3a8a; font-weight:700;">
                        {p['author_obj']['name']}
                    </a>
                    <span style="color:#64748b; font-size:0.85rem;">(@{p['author']}) • {p['created_str']}</span>
                    {comm_badge}
                </div>
                {owner_controls}
            </div>
            <h4 style="margin:8px 0 4px;">{p['title']}{edited_badge}</h4>
            <p style="margin:4px 0 10px; line-height:1.45;">{p['content']}</p>
            {img_tag}
            {edit_drawer}
            <div style="display:flex; gap:10px; align-items:center; margin-top:8px;">
                <form method="POST" action="/post/{p['post_id']}/like" style="margin:0;">
                    <button class="btn btn-sm btn-outline" type="submit">{like_text}</button>
                </form>
                <span style="font-size:0.85rem; color:#64748b;">{p['comment_count']} comments</span>
            </div>
            <form method="POST" action="/post/{p['post_id']}/comment" style="display:flex; gap:8px; margin-top:10px;">
                <input type="text" name="text" placeholder="Add a technical comment..." required style="margin:0;">
                <button class="btn btn-sm" type="submit">Comment</button>
            </form>
            {comments_html}
        </div>
        """

    center_col = f"""
    <div>
        <div class="card">
            <h3>Share a Project or Technical Idea</h3>
            <form method="POST" action="/post/create" enctype="multipart/form-data">
                <input type="text" name="title" placeholder="Project / Idea Title" required>
                <textarea name="content" rows="3" placeholder="Describe your architecture, results, or ask peers for feedback..." required></textarea>
                <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
                    <div>
                        <label style="font-size:0.82rem; color:#475569;">Optional Image Upload</label>
                        <input type="file" name="image_file" accept="image/*">
                    </div>
                    <div>
                        <label style="font-size:0.82rem; color:#475569;">Post to Community</label>
                        <select name="community_id" style="margin-top:4px;">{comm_options}</select>
                    </div>
                </div>
                <button class="btn" type="submit">Publish Post</button>
            </form>
        </div>
        <h3>Home Feed <small style="font-weight:400; color:#64748b;">(Max-Heap Merged, Newest First)</small></h3>
        {posts_html or '<div class="card">No posts in this view yet.</div>'}
    </div>
    """

    notif_html = "".join(
        f'<div style="font-size:0.84rem; padding:6px 0; border-bottom:1px solid #f1f5f9;">• {n["message"]} <span style="color:#94a3b8;">({n["time"]})</span></div>'
        for n in notifs
    ) or '<div style="color:#64748b; font-size:0.85rem;">No notifications yet.</div>'

    trend_html = "".join(
        f'<div style="padding:6px 0; border-bottom:1px solid #f1f5f9; font-size:0.88rem;">'
        f'<strong>{t["title"]}</strong> by @{t["author"]}<br>'
        f'<small style="color:#16a34a;">Score: {t["score"]} ({len(t["likes"])} likes, {t["comment_count"]} comments)</small></div>'
        for t in trending
    ) or '<div style="color:#64748b; font-size:0.85rem;">No trending posts yet.</div>'

    rec_html = ""
    for r in recs:
        u = r["user"]
        rec_html += f"""
        <div style="padding:8px 0; border-bottom:1px solid #f1f5f9;">
            <a href="/profile/{u['username']}" style="font-weight:600; color:#1e3a8a; text-decoration:none;">{u['name']}</a>
            <div style="font-size:0.8rem; color:#64748b;">Jaccard: {r['jaccard']} • {r['mutual_count']} mutual • {r['shared_skills']} shared skills</div>
            <form method="POST" action="/connect/send/{u['username']}" style="margin-top:4px;">
                <button class="btn btn-sm" type="submit">Connect</button>
            </form>
        </div>
        """

    right_col = f"""
    <div>
        <div class="card">
            <h4>Notifications <small style="color:#64748b;">(FIFO Queue)</small></h4>
            {notif_html}
        </div>
        <div class="card">
            <h4>Trending Posts <small style="color:#64748b;">(Max-Heap)</small></h4>
            {trend_html}
        </div>
        <div class="card">
            <h4>People You May Know</h4>
            {rec_html or '<div style="color:#64748b; font-size:0.85rem;">Connected with everyone!</div>'}
        </div>
    </div>
    """

    return render_page(f'<div class="container">{left_col}{center_col}{right_col}</div>', request.args.get("msg", ""))


# ==============================================================================
# NETWORK EXPLORER: ADJACENCY LISTS, REQUEST QUEUES & BFS PATHFINDER
# ==============================================================================
@app.route("/network", methods=["GET", "POST"])
def network():
    uname = session.get("username")
    if not uname:
        return redirect(url_for("auth"))

    bfs_result_html = ""
    if request.method == "POST":
        target = request.form.get("target_user", "").strip().lower()
        deg, path = engine.bfs_shortest_path(uname, target)
        mutuals = engine.get_mutual_connections(uname, target)
        if deg is None:
            bfs_result_html = f'<div class="path-pill" style="background:#fef2f2; border-color:#fca5a5; color:#991b1b;">No connection path exists between @{uname} and @{target}.</div>'
        else:
            chain_str = " ➔ ".join(f"@{node}" for node in path)
            suffix = ['th', 'st', 'nd', 'rd'][deg] if deg < 4 else 'th'
            bfs_result_html = f"""
            <div class="path-pill">
                Degree of Connection: {deg}{suffix} Degree<br>
                Shortest BFS Chain: {chain_str}<br>
                <small>Mutual Connections ({len(mutuals)}): {', '.join('@'+m for m in mutuals) or 'None'}</small>
            </div>
            """

    incoming = list(engine.pending_requests.get(uname, []))
    sent = engine.get_sent_requests(uname)
    friends = sorted(list(engine.adj_list.get(uname, set())))
    all_others = [u for u in sorted(engine.users.keys()) if u != uname]

    inc_html = "".join(
        f'<div style="padding:8px 0; border-bottom:1px solid #e2e8f0; display:flex; justify-content:space-between;">'
        f'<span><strong>{engine.users[s]["name"]}</strong> (@{s})</span>'
        f'<span>'
        f'<form method="POST" action="/connect/accept/{s}" style="display:inline;"><button class="btn btn-sm btn-success">Accept</button></form> '
        f'<form method="POST" action="/connect/reject/{s}" style="display:inline;"><button class="btn btn-sm btn-danger">Reject</button></form>'
        f'</span></div>'
        for s in incoming
    ) or "<p style='color:#64748b;'>No incoming requests in queue.</p>"

    sent_html = "".join(
        f'<div style="padding:8px 0; border-bottom:1px solid #e2e8f0; display:flex; justify-content:space-between;">'
        f'<span>@{r}</span>'
        f'<form method="POST" action="/connect/cancel/{r}" style="display:inline;"><button class="btn btn-sm btn-outline">Cancel Request</button></form>'
        f'</div>'
        for r in sent
    ) or "<p style='color:#64748b;'>No outgoing pending requests.</p>"

    friends_html = "".join(
        f'<div style="padding:8px 0; border-bottom:1px solid #e2e8f0; display:flex; justify-content:space-between;">'
        f'<a href="/profile/{f}" style="font-weight:600; color:#1e3a8a; text-decoration:none;">{engine.users[f]["name"]} (@{f})</a>'
        f'<form method="POST" action="/connect/remove/{f}" style="display:inline;"><button class="btn btn-sm btn-danger">Remove</button></form>'
        f'</div>'
        for f in friends
    ) or "<p style='color:#64748b;'>No connections yet.</p>"

    options = "".join(f'<option value="{u}">{engine.users[u]["name"]} (@{u})</option>' for u in all_others)

    body = f"""
    <div style="max-width:1050px; margin:22px auto; padding:0 16px; display:grid; grid-template-columns:1fr 1fr; gap:20px;">
        <div>
            <div class="card">
                <h3>BFS Degree & Shortest Path Finder</h3>
                <p style="font-size:0.88rem; color:#64748b;">Compute 1st, 2nd, or 3rd degree distance and one shortest chain in G(V, E).</p>
                <form method="POST">
                    <select name="target_user">{options}</select>
                    <button class="btn" type="submit">Find Shortest Connection Chain</button>
                </form>
                {bfs_result_html}
            </div>
            <div class="card">
                <h3>Incoming Request Queue ({len(incoming)})</h3>
                {inc_html}
            </div>
            <div class="card">
                <h3>Outgoing Sent Requests ({len(sent)})</h3>
                {sent_html}
            </div>
        </div>
        <div>
            <div class="card">
                <h3>My 1st-Degree Connections ({len(friends)})</h3>
                {friends_html}
            </div>
            <div class="card">
                <h3>Live Graph Adjacency List G(V, E)</h3>
                <pre style="background:#0f172a; color:#e2e8f0; padding:12px; border-radius:8px; font-size:0.82rem; overflow-x:auto;">""" + "\n".join(
                    f"{u} -> {sorted(list(nbrs))}" for u, nbrs in sorted(engine.adj_list.items())
                ) + """</pre>
            </div>
        </div>
    </div>
    """
    return render_page(body, request.args.get("msg", ""))


# ==============================================================================
# USER PROFILE, QUICK SKILL UPGRADE, EDIT PROFILE & STACK BACK NAVIGATION
# ==============================================================================
@app.route("/profile/<username>", methods=["GET", "POST"])
def profile(username):
    viewer = session.get("username")
    if not viewer:
        return redirect(url_for("auth"))

    username = username.lower()
    if username not in engine.users:
        return redirect(url_for("home", msg="Student profile not found."))

    msg = request.args.get("msg", "")
    if request.method == "POST" and viewer == username:
        form_type = request.form.get("form_type")
        if form_type == "add_skill":
            _, msg = engine.add_skill(viewer, request.form.get("new_skill", ""))
            persist()
        elif form_type == "remove_skill":
            engine.remove_skill(viewer, request.form.get("skill_name", ""))
            persist()
            msg = "Skill removed and Trie updated."
        elif form_type == "edit_profile":
            programme_val = resolve_programme(request.form)
            year_val = request.form.get("year_select", engine.users[viewer]["year"]).strip()
            _, msg = engine.update_profile(
                viewer,
                request.form["name"],
                programme_val,
                year_val,
                request.form["bio"],
                request.form["skills"],
            )
            persist()
        elif form_type == "change_password":
            _, msg = engine.change_password(
                viewer,
                request.form["current_password"],
                request.form["new_password"],
            )
            persist()

    engine.record_profile_visit(viewer, username)
    target = engine.users[username]
    deg, path = engine.bfs_shortest_path(viewer, username)
    mutuals = engine.get_mutual_connections(viewer, username)
    user_posts = [p for p in engine.posts.values() if p["author"] == username]
    user_posts.sort(key=lambda x: x["timestamp"], reverse=True)

    action_html = ""
    if viewer != username:
        if username in engine.adj_list[viewer]:
            action_html = f'<form method="POST" action="/connect/remove/{username}"><button class="btn btn-danger">Remove Connection</button></form>'
        elif username in engine.get_sent_requests(viewer):
            action_html = f'<form method="POST" action="/connect/cancel/{username}"><button class="btn btn-outline">Cancel Request</button></form>'
        elif viewer in engine.pending_requests.get(username, []):
            action_html = f'<form method="POST" action="/connect/accept/{username}"><button class="btn btn-success">Accept Request</button></form>'
        else:
            action_html = f'<form method="POST" action="/connect/send/{username}"><button class="btn">Send Connection Request</button></form>'

    if viewer == username:
        skills_badges = "".join(
            f'<span class="badge">{s}'
            f'<form method="POST" style="display:inline; margin:0;">'
            f'<input type="hidden" name="form_type" value="remove_skill">'
            f'<input type="hidden" name="skill_name" value="{s}">'
            f'<button type="submit" title="Remove skill">×</button></form></span>'
            for s in target["skills"]
        )
        quick_skill_bar = """
        <form method="POST" style="display:flex; gap:8px; margin-top:12px; max-width:440px;">
            <input type="hidden" name="form_type" value="add_skill">
            <input type="text" name="new_skill" placeholder="Upgrade profile: add a new skill (e.g., Docker, React)..." required style="margin:0;">
            <button class="btn btn-sm btn-success" type="submit">+ Add Skill</button>
        </form>
        """
    else:
        skills_badges = "".join(f'<span class="badge">{s}</span>' for s in target["skills"])
        quick_skill_bar = ""

    edit_forms = ""
    if viewer == username:
        is_custom_prog = target["programme"] not in PROGRAMME_CHOICES
        edit_prog_opts = "".join(
            f'<option value="{p}" {"selected" if target["programme"]==p else ""}>{p}</option>'
            for p in PROGRAMME_CHOICES
        ) + f'<option value="__OTHER__" {"selected" if is_custom_prog else ""}>Other (Enter custom programme)...</option>'

        edit_year_opts = "".join(
            f'<option value="{y}" {"selected" if target["year"]==y else ""}>{y}</option>'
            for y in YEAR_CHOICES
        )
        other_display = "block" if is_custom_prog else "none"
        other_val = target["programme"] if is_custom_prog else ""

        edit_forms = f"""
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:16px;">
            <div class="card">
                <h3>Edit Full Profile Details</h3>
                <form method="POST">
                    <input type="hidden" name="form_type" value="edit_profile">
                    <label>Full Name</label><input type="text" name="name" value="{target['name']}" required>
                    <label>Programme</label>
                    <select name="programme_select" onchange="toggleOtherProgramme(this, 'editOtherProg')" required>
                        {edit_prog_opts}
                    </select>
                    <input type="text" id="editOtherProg" name="programme_other" value="{other_val}"
                           placeholder="Enter custom programme" style="display:{other_display}; margin-top:-6px;">
                    <label>Academic Year</label>
                    <select name="year_select" required>
                        {edit_year_opts}
                    </select>
                    <label>Short Bio</label><input type="text" name="bio" value="{target['bio']}">
                    <label>All Skills (comma-separated)</label><input type="text" name="skills" value="{', '.join(target['skills'])}">
                    <button class="btn" type="submit">Save Profile Changes</button>
                </form>
            </div>
            <div class="card">
                <h3>Change Password</h3>
                <form method="POST">
                    <input type="hidden" name="form_type" value="change_password">
                    <label>Current Password</label><input type="password" name="current_password" required>
                    <label>New Strong Password</label>
                    <input type="password" name="new_password" required
                           pattern="(?=.*\\d)(?=.*[a-z])(?=.*[A-Z])(?=.*[^A-Za-z0-9]).{{8,}}">
                    <div class="pw-hint">Min 8 chars, uppercase, lowercase, number & special character.</div>
                    <button class="btn btn-success" type="submit">Update Password</button>
                </form>
            </div>
        </div>
        """

    path_box = ""
    if viewer != username:
        if deg is not None:
            path_box = f'<div class="path-pill">Degree: {deg} | Shortest Path: {" ➔ ".join("@"+x for x in path)} | Mutuals: {len(mutuals)}</div>'
        else:
            path_box = '<div class="path-pill" style="background:#fef2f2; color:#991b1b;">Not connected yet (No path)</div>'

    posts_list = "".join(
        f'<div class="card"><h4>{p["title"]}</h4><p>{p["content"]}</p><small style="color:#64748b;">{p["created_str"]} • {len(p["likes"])} likes</small></div>'
        for p in user_posts
    ) or "<div class='card'>No posts published yet.</div>"

    body = f"""
    <div style="max-width:900px; margin:22px auto; padding:0 16px;">
        <div style="margin-bottom:10px;">
            <a href="/profile/back" class="btn btn-sm btn-outline">← Back (Stack History)</a>
        </div>
        <div class="card">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                <div>
                    <h2>{target['name']} <small style="color:#64748b;">(@{target['username']})</small></h2>
                    <div><strong>{target['programme']}</strong> • {target['year']}</div>
                    <p>{target['bio']}</p>
                    <div>{skills_badges}</div>
                    {quick_skill_bar}
                </div>
                <div>{action_html}</div>
            </div>
            {path_box}
        </div>
        {edit_forms}
        <h3>Posts by {target['name']}</h3>
        {posts_list}
    </div>
    """
    return render_page(body, msg)


@app.route("/profile/back")
def profile_back():
    viewer = session.get("username")
    if not viewer:
        return redirect(url_for("auth"))
    prev = engine.pop_previous_profile(viewer)
    if prev and prev in engine.users:
        return redirect(url_for("profile", username=prev))
    return redirect(url_for("home"))


# ==============================================================================
# GRAPH, POST EDIT/DELETE, COMMENT EDIT, COMMUNITY CREATE & API ROUTES
# ==============================================================================
@app.route("/connect/<action>/<target>", methods=["POST"])
def connect_action(action, target):
    uname = session.get("username")
    if not uname:
        return redirect(url_for("auth"))
    msg = ""
    if action == "send":
        _, msg = engine.send_request(uname, target)
    elif action == "accept":
        _, msg = engine.accept_request(uname, target)
    elif action == "reject":
        _, msg = engine.reject_request(uname, target)
    elif action == "cancel":
        _, msg = engine.cancel_request(uname, target)
    elif action == "remove":
        _, msg = engine.remove_connection(uname, target)
    persist()
    return redirect(request.referrer or url_for("network", msg=msg))


@app.route("/post/create", methods=["POST"])
def post_create():
    uname = session.get("username")
    if not uname:
        return redirect(url_for("auth"))

    img_data = ""
    uploaded = request.files.get("image_file")
    if uploaded and uploaded.filename:
        raw = uploaded.read()
        mime = uploaded.mimetype or "image/png"
        img_data = f"data:{mime};base64,{base64.b64encode(raw).decode('utf-8')}"

    engine.create_post(
        uname,
        request.form.get("title", ""),
        request.form.get("content", ""),
        image_data=img_data,
        community_id=request.form.get("community_id", ""),
    )
    persist()
    return redirect(url_for("home", msg="Post published to network!"))


@app.route("/post/<post_id>/edit", methods=["POST"])
def post_edit(post_id):
    uname = session.get("username")
    if uname and engine.edit_post(
        uname,
        post_id,
        request.form.get("title", ""),
        request.form.get("content", ""),
        request.form.get("community_id", ""),
    ):
        persist()
    return redirect(url_for("home", msg="Post updated!"))


@app.route("/post/<post_id>/delete", methods=["POST"])
def post_delete(post_id):
    uname = session.get("username")
    if uname and engine.delete_post(uname, post_id):
        persist()
    return redirect(url_for("home", msg="Post deleted."))


@app.route("/post/<post_id>/like", methods=["POST"])
def post_like(post_id):
    uname = session.get("username")
    if uname and engine.toggle_like(uname, post_id):
        persist()
    return redirect(request.referrer or url_for("home"))


@app.route("/post/<post_id>/comment", methods=["POST"])
def post_comment(post_id):
    uname = session.get("username")
    if uname:
        engine.add_comment(
            uname,
            post_id,
            request.form.get("text", ""),
            parent_comment_id=request.form.get("parent_id") or None,
        )
        persist()
    return redirect(request.referrer or url_for("home"))


@app.route("/post/<post_id>/comment/<comment_id>/edit", methods=["POST"])
def comment_edit(post_id, comment_id):
    uname = session.get("username")
    if uname and engine.edit_comment(uname, post_id, comment_id, request.form.get("text", "")):
        persist()
    return redirect(request.referrer or url_for("home"))


@app.route("/community/create", methods=["POST"])
def community_create():
    uname = session.get("username")
    if not uname:
        return redirect(url_for("auth"))
    ok, msg = engine.create_community(
        "",
        request.form.get("name", ""),
        request.form.get("description", ""),
        uname,
    )
    if ok:
        persist()
    return redirect(url_for("home", msg=msg))


@app.route("/community/<cid>/toggle", methods=["POST"])
def community_toggle(cid):
    uname = session.get("username")
    if uname and engine.toggle_community_membership(uname, cid):
        persist()
    return redirect(url_for("home"))


@app.route("/api/search")
def api_search():
    q = request.args.get("q", "")
    results = engine.search_users(q)
    return jsonify([
        {
            "username": u["username"],
            "name": u["name"],
            "programme": u["programme"],
            "year": u["year"],
            "skills": u["skills"],
        }
        for u in results
    ])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)