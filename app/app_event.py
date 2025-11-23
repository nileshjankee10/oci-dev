#!/usr/bin/env python3
# Oracle Technology Roundtable Feedback App — mobile-first, with industry & CTAs

import os, json, oracledb
from flask import Flask, request, render_template_string

# ====== Event Settings ======
EVENT_TITLE = "Oracle Technology Roundtable - Mauritius"
TOPICS = [
    "Keynote: Revolutionize Workflows with Oracle AI",
    "Oracle OCI: Cloud as it was meant to be",
    "Oracle Database – Bringing AI to Enterprise Data",
    "Leveraging AI Vectors to Empower Your Business",
    "Business Benefits with Oracle's Generative AI Services and Agents"
]
INDUSTRIES = [
    "Public Sector", "Education", "Health", "FSI",
    "Engineering", "Manufacturing", "Hospitality", "Others"
]
# =============================

# ---- ADB Connection ----
ADB_USER      = "ADMIN"
ADB_PASSWORD  = "NewHeights@2025"
WALLET_DIR    = os.path.expanduser("/home/opc/wallet")
HOST          = "adb.af-johannesburg-1.oraclecloud.com"
SERVICE_NAME  = "gd8f43e419a0d0f_demo2o25_tp.adb.oraclecloud.com"
DSN = (
    f"tcps://{HOST}:1522/{SERVICE_NAME}"
    f"?wallet_location={WALLET_DIR}"
    f"&retry_count=20&retry_delay=3&ssl_server_dn_match=true"
)

def get_conn():
    return oracledb.connect(
        user=ADB_USER,
        password=ADB_PASSWORD,
        dsn=DSN,
        wallet_password=ADB_PASSWORD
    )

app = Flask(__name__)

# ---- HTML Template ----
PAGE_HTML = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<title>{{ event_title }}</title>
<style>
  :root{
    --bg:#0a0f1d; --card:#111a33; --panel:#0f1730; --accent:#59d0ff; --accent2:#96f7d2;
    --text:#f2f5fa; --muted:#b3bed2; --line:#24335a;
  }
  *{box-sizing:border-box}
  html,body{margin:0;padding:0;background:var(--bg);color:var(--text);
            font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial}
  .wrap{max-width:720px;margin:auto;padding:16px}
  .hero{position:sticky;top:0;z-index:2;background:linear-gradient(180deg,var(--panel),transparent);
        padding:16px 12px 8px}
  .title{font-size:1.2rem;font-weight:800;margin:0}
  .sub{margin:6px 0 0;color:var(--muted);font-size:.92rem}
  .card{background:var(--card);border-radius:16px;padding:18px;box-shadow:0 6px 30px rgba(0,0,0,.35);
        border:1px solid var(--line)}
  label.lbl{display:block;margin:10px 0 6px 2px;font-weight:700;font-size:.98rem}
  input[type=text], textarea, select{
    width:100%;padding:16px;border-radius:12px;border:1px solid var(--line);
    background:#0b1430;color:var(--text);font-size:1.05rem;outline:none
  }
  textarea{min-height:120px;resize:vertical}
  .row{margin:12px 0}
  .topic{margin:14px 0;padding:12px;border:1px solid var(--line);border-radius:14px;background:#0c1633}
  .topic h3{margin:0 0 10px;font-size:1rem}
  .flex{display:flex;justify-content:space-between;align-items:center;gap:12px}
  .pill{font-size:.85rem;color:#06121b;background:var(--accent);border-radius:999px;padding:6px 10px;font-weight:800;min-width:50px;text-align:center}
  .scale{display:flex;justify-content:space-between;font-size:.82rem;color:var(--muted);margin:6px 2px 2px}
  input[type=range]{-webkit-appearance:none;width:100%;height:36px;background:transparent}
  input[type=range]::-webkit-slider-runnable-track{height:8px;background:#213260;border-radius:10px}
  input[type=range]::-moz-range-track{height:8px;background:#213260;border-radius:10px}
  input[type=range]::-webkit-slider-thumb{
    -webkit-appearance:none;margin-top:-10px;height:28px;width:28px;border-radius:50%;
    background:linear-gradient(180deg,var(--accent),#3bb3e8);border:2px solid #0a1228; box-shadow:0 4px 12px rgba(0,0,0,.35)
  }
  input[type=range]::-moz-range-thumb{
    height:28px;width:28px;border-radius:50%;background:linear-gradient(180deg,var(--accent),#3bb3e8);
    border:2px solid #0a1228; box-shadow:0 4px 12px rgba(0,0,0,.35)
  }
  .radios{display:flex;gap:10px;flex-wrap:wrap}
  .radio{
    display:flex;align-items:center;gap:8px;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:#0b1430
  }
  .btn{width:100%;appearance:none;border:0;padding:16px;border-radius:14px;background:var(--accent2);color:#06121b;
       font-weight:900;font-size:1.05rem;letter-spacing:.2px;cursor:pointer;margin-top:10px}
  .btn:active{transform:translateY(1px)}
  .ok{font-weight:700;color:var(--accent2);margin:8px 0 0}
  .foot{color:var(--muted);font-size:.85rem;text-align:center;margin-top:12px}
</style>
</head>
<body>
  <div class="hero">
    <div class="wrap">
      <p class="title">{{ event_title }}</p>
      <p class="sub">Rate each topic (1 = poor, 5 = excellent). Optimized for mobile.</p>
    </div>
  </div>

  <div class="wrap">
    <div class="card">
      {% if saved %}<p class="ok">✅ Thanks — your feedback is saved!</p>{% endif %}

      <form method="post" novalidate>
        <div class="row">
          <label class="lbl">Your name (optional)</label>
          <input name="user_name" inputmode="text" autocomplete="name" placeholder="Name & Surname">
        </div>

        <div class="row">
          <label class="lbl">Contact (optional)</label>
          <input name="contact" inputmode="email" autocomplete="email" placeholder="email or phone">
        </div>

        <div class="row">
          <label class="lbl">Industry</label>
          <select name="industry" required>
            <option value="" disabled selected>Select your industry</option>
            {% for ind in industries %}
              <option value="{{ ind }}">{{ ind }}</option>
            {% endfor %}
          </select>
        </div>

        <div class="row">
          <label class="lbl">Do you have any AI initiative in your organisation?</label>
          <div class="radios">
            <label class="radio"><input type="radio" name="ai_initiative" value="Y"> <span>Yes</span></label>
            <label class="radio"><input type="radio" name="ai_initiative" value="N" checked> <span>No</span></label>
          </div>
        </div>

        <div class="row">
          <label class="lbl">Would you like a 1-1 Discovery — AI Strategy Workshop with Oracle?</label>
          <div class="radios">
            <label class="radio"><input type="radio" name="wants_workshop" value="Y"> <span>Yes</span></label>
            <label class="radio"><input type="radio" name="wants_workshop" value="N" checked> <span>No</span></label>
          </div>
        </div>

        <label class="lbl" style="margin-top:10px;">Please rate the topics</label>

        {% for t in topics %}
          <div class="topic">
            <div class="flex">
              <h3>{{ t }}</h3>
              <div class="pill"><span id="v{{ loop.index0 }}">3</span>/5</div>
            </div>
            <div class="scale"><span>1</span><span>2</span><span>3</span><span>4</span><span>5</span></div>
            <input type="range" name="topic_{{ loop.index0 }}" min="1" max="5" value="3"
                   oninput="document.getElementById('v{{ loop.index0 }}').textContent=this.value">
            <input type="hidden" name="topic_name_{{ loop.index0 }}" value="{{ t }}">
          </div>
        {% endfor %}

        <div class="row">
          <label class="lbl">Overall comments (optional)</label>
          <textarea name="comments" placeholder="What worked well? What can we improve?"></textarea>
        </div>

        <button class="btn" type="submit">Submit feedback</button>
      </form>
      <p class="foot">Powered by Oracle Autonomous and OCI - Nov 2025.</p>
    </div>
  </div>
</body>
</html>
"""

# ---- Routes ----

@app.route("/health")
def health():
    return "ok"

@app.route("/", methods=["GET","POST"])
def home():
    if request.method == "POST":
        user_name = request.form.get("user_name") or None
        contact   = request.form.get("contact") or None
        industry  = request.form.get("industry") or None
        ai_init   = request.form.get("ai_initiative") or "N"
        wants_ws  = request.form.get("wants_workshop") or "N"
        comments  = request.form.get("comments") or None

        # Build per-topic ratings JSON
        topic_scores = {}
        i = 0
        while True:
            tname = request.form.get(f"topic_name_{i}")
            tval  = request.form.get(f"topic_{i}")
            if tname is None:
                break
            topic_scores[tname] = int(tval) if tval else None
            i += 1

        with get_conn() as conn:
            with conn.cursor() as cur:
                rid = cur.var(int)
                cur.execute("""
                  INSERT INTO event_feedback
                    (event_name, user_name, contact, industry, ai_initiative, wants_workshop,
                     rating, comments, topic_scores, created_at)
                  VALUES
                    (:1, :2, :3, :4, :5, :6, NULL, :7, :8, SYSTIMESTAMP)
                  RETURNING id INTO :rid
                """, (EVENT_TITLE, user_name, contact, industry, ai_init, wants_ws,
                      comments, json.dumps(topic_scores), rid))
                feedback_id = rid.getvalue()[0]

                for topic, score in topic_scores.items():
                    if score is None:
                        continue
                    cur.execute("""
                      INSERT INTO event_feedback_topic_scores (feedback_id, topic, score)
                      VALUES (:1, :2, :3)
                    """, (feedback_id, topic, int(score)))
            conn.commit()

        return render_template_string(PAGE_HTML,
                                      event_title=EVENT_TITLE,
                                      topics=TOPICS,
                                      industries=INDUSTRIES,
                                      saved=True)

    # GET
    return render_template_string(PAGE_HTML,
                                  event_title=EVENT_TITLE,
                                  topics=TOPICS,
                                  industries=INDUSTRIES,
                                  saved=False)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

