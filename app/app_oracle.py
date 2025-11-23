#!/usr/bin/env python3
# Oracle Technology Roundtable – Minimal Redwood UI
# Keeps existing DB schema/logic. Mobile-first & touch-friendly.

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

# ---- Minimal Redwood HTML/CSS ----
PAGE = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{{ event_title }}</title>
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<style>
  :root{
    --rw-red:#C74634;            /* Oracle Red */
    --rw-red-700:#AC3D2E;
    --rw-bg:#F5F3F2;             /* Redwood canvas */
    --rw-surface:#FFFFFF;        /* cards */
    --rw-text:#2F2F2F;
    --rw-muted:#6B6B6B;
    --rw-line:#E7E3E2;
    --rw-focus:#005FB8;          /* accessible focus blue */
  }
  *{box-sizing:border-box}
  html,body{margin:0;background:var(--rw-bg);color:var(--rw-text);
            font-family: "Oracle Sans", "Helvetica Neue", Arial, sans-serif; line-height:1.35}
  .header{
    position:sticky; top:0; z-index:10; background:#fff; border-bottom:1px solid var(--rw-line);
  }
  .wrap{max-width:840px;margin:0 auto;padding:16px}
  .brand{display:flex;align-items:center;gap:12px}
  .logo{
    width:28px;height:28px;border-radius:6px;background:var(--rw-red);
    display:inline-block; box-shadow:0 0 0 1px rgba(0,0,0,.04) inset;
  }
  h1{font-size:1.15rem;margin:0;font-weight:800}
  .sub{margin:2px 0 0;color:var(--rw-muted);font-size:.92rem}

  .card{background:var(--rw-surface); border:1px solid var(--rw-line); border-radius:12px; padding:18px; box-shadow:0 2px 10px rgba(0,0,0,.03);}
  .stack{display:grid; gap:14px}
  label.lbl{font-weight:700; font-size:.96rem; margin:2px 0 6px 2px}
  input[type=text], select, textarea{
    width:100%; padding:14px 12px; border-radius:10px; border:1px solid var(--rw-line);
    background:#fff; color:var(--rw-text); font-size:1rem; outline:none;
  }
  input[type=text]:focus, select:focus, textarea:focus{ border-color:var(--rw-focus); box-shadow:0 0 0 3px rgba(0,95,184,.15) }
  textarea{min-height:120px; resize:vertical}

  .topic{border:1px solid var(--rw-line); border-radius:12px; padding:14px}
  .topic h3{margin:0 0 8px; font-size:1rem}
  .pill{display:inline-flex; align-items:center; gap:6px; background:#FAF7F6; border:1px solid var(--rw-line);
        padding:6px 10px; border-radius:999px; font-weight:800; font-size:.85rem}
  .scale{display:flex; justify-content:space-between; font-size:.8rem; color:var(--rw-muted); margin:6px 2px 2px}

  input[type=range]{-webkit-appearance:none; width:100%; height:32px; background:transparent}
  input[type=range]::-webkit-slider-runnable-track{height:6px;background:var(--rw-line); border-radius:6px}
  input[type=range]::-moz-range-track{height:6px;background:var(--rw-line); border-radius:6px}
  input[type=range]::-webkit-slider-thumb{
    -webkit-appearance:none; margin-top:-10px; height:24px; width:24px; border-radius:50%;
    background:var(--rw-red); border:2px solid #fff; box-shadow:0 1px 3px rgba(0,0,0,.25)
  }
  input[type=range]::-moz-range-thumb{
    height:24px; width:24px; border-radius:50%; background:var(--rw-red); border:2px solid #fff;
    box-shadow:0 1px 3px rgba(0,0,0,.25)
  }

  .radios{display:flex; gap:10px; flex-wrap:wrap}
  .radio{display:flex; align-items:center; gap:8px; padding:10px 12px; border:1px solid var(--rw-line);
         border-radius:10px; background:#fff}
  .radio input{accent-color:var(--rw-red)}

  .submitbar{
    position:sticky; bottom:0; background:transparent; padding:16px 0 12px;
  }
  .btn{
    width:100%; appearance:none; border:0; padding:14px; border-radius:12px; background:var(--rw-red); color:#fff;
    font-weight:800; font-size:1.05rem; letter-spacing:.2px; cursor:pointer;
  }
  .btn:hover{background:var(--rw-red-700)}
  .ok{border-left:4px solid var(--rw-red); background:#FFF6F5; padding:10px 12px; border-radius:8px; font-weight:700}
  .foot{color:var(--rw-muted); font-size:.86rem; text-align:center; margin-top:12px}
</style>
</head>
<body>
  <div class="header">
    <div class="wrap">
      <div class="brand">
        <span class="logo" aria-hidden="true"></span>
        <div>
          <h1>{{ event_title }}</h1>
          <p class="sub">Rate each topic (1 = poor, 5 = excellent). Minimal  UI, Mobile-first.</p>
        </div>
      </div>
    </div>
  </div>

  <main class="wrap" style="padding-top:14px; padding-bottom:90px;">
    <div class="card">
      {% if saved %}<p class="ok">Thanks — your feedback is saved.</p>{% endif %}

      <form method="post" class="stack" novalidate>
        <div>
          <label class="lbl" for="nm">Your name (optional)</label>
          <input id="nm" name="user_name" inputmode="text" autocomplete="name" placeholder="Name & Surname">
        </div>

        <div>
          <label class="lbl" for="ct">Contact (optional)</label>
          <input id="ct" name="contact" inputmode="email" autocomplete="email" placeholder="email or phone">
        </div>

        <div>
          <label class="lbl" for="ind">Industry</label>
          <select id="ind" name="industry" required>
            <option value="" disabled selected>Select your industry</option>
            {% for ind in industries %}
              <option value="{{ ind }}">{{ ind }}</option>
            {% endfor %}
          </select>
        </div>

        <div>
          <label class="lbl">Do you have any AI initiative in your organisation?</label>
          <div class="radios">
            <label class="radio"><input type="radio" name="ai_initiative" value="Y"> <span>Yes</span></label>
            <label class="radio"><input type="radio" name="ai_initiative" value="N" checked> <span>No</span></label>
          </div>
        </div>

        <div>
          <label class="lbl">Would you like a 1-1 Discovery — AI Strategy Workshop with Oracle?</label>
          <div class="radios">
            <label class="radio"><input type="radio" name="wants_workshop" value="Y"> <span>Yes</span></label>
            <label class="radio"><input type="radio" name="wants_workshop" value="N" checked> <span>No</span></label>
          </div>
        </div>

        <div>
          <label class="lbl">Please rate the topics</label>
          <div class="stack">
            {% for t in topics %}
              <div class="topic">
                <div style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
                  <h3>{{ t }}</h3>
                  <span class="pill"><span id="v{{ loop.index0 }}">3</span>/5</span>
                </div>
                <div class="scale"><span>1</span><span>2</span><span>3</span><span>4</span><span>5</span></div>
                <input type="range" name="topic_{{ loop.index0 }}" min="1" max="5" value="3"
                       oninput="document.getElementById('v{{ loop.index0 }}').textContent=this.value">
                <input type="hidden" name="topic_name_{{ loop.index0 }}" value="{{ t }}">
              </div>
            {% endfor %}
          </div>
        </div>

        <div>
          <label class="lbl" for="cm">Overall comments (optional)</label>
          <textarea id="cm" name="comments" placeholder="Share your thoughts..."></textarea>
        </div>

        <div class="submitbar">
          <button class="btn" type="submit" aria-label="Submit feedback">Submit feedback</button>
          <p class="foot">Powered by OCI & Oracle Autonomous Database  — ready for OAC.</p>
        </div>
      </form>
    </div>
  </main>
</body>
</html>
"""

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
                    (:1,:2,:3,:4,:5,:6,NULL,:7,:8,SYSTIMESTAMP)
                  RETURNING id INTO :rid
                """, (EVENT_TITLE, user_name, contact, industry, ai_init, wants_ws,
                      comments, json.dumps(topic_scores), rid))
                feedback_id = rid.getvalue()[0]

                for topic, score in topic_scores.items():
                    if score is None: continue
                    cur.execute("""
                      INSERT INTO event_feedback_topic_scores (feedback_id, topic, score)
                      VALUES (:1,:2,:3)
                    """, (feedback_id, topic, int(score)))
            conn.commit()

        return render_template_string(PAGE,
                                      event_title=EVENT_TITLE,
                                      topics=TOPICS,
                                      industries=INDUSTRIES,
                                      saved=True)

    return render_template_string(PAGE,
                                  event_title=EVENT_TITLE,
                                  topics=TOPICS,
                                  industries=INDUSTRIES,
                                  saved=False)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

