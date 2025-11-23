import os, oracledb
from flask import Flask, request, render_template_string

# --- ADB connection (same working settings as your test) ---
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
    return oracledb.connect(user=ADB_USER,
                            password=ADB_PASSWORD,
                            dsn=DSN,
                            wallet_password=ADB_PASSWORD)

app = Flask(__name__)

FORM_HTML = """
<!doctype html>
<title>Event Feedback</title>
<h2>Event Feedback</h2>
<form method="post">
  <label>Event name: <input name="event_name" required></label><br>
  <label>Your name: <input name="user_name"></label><br>
  <label>Contact (email/phone): <input name="contact"></label><br>
  <label>Rating (1-5): <input name="rating" type="number" min="1" max="5"></label><br>
  <label>Comments:<br><textarea name="comments" rows="6" cols="40"></textarea></label><br>
  <button type="submit">Send</button>
</form>
"""

@app.route("/health")
def health():
  return "ok"

@app.route("/", methods=["GET","POST"])
def feedback():
  if request.method == "POST":
    data = (
      request.form.get("event_name"),
      request.form.get("user_name"),
      request.form.get("contact"),
      request.form.get("rating"),
      request.form.get("comments"),
    )
    with get_conn() as conn:
      with conn.cursor() as cur:
        cur.execute("""
          INSERT INTO event_feedback(event_name,user_name,contact,rating,comments,created_at)
          VALUES(:1,:2,:3,:4,:5,SYSTIMESTAMP)
        """, data)
        conn.commit()
    return "<h3>Thanks — feedback saved!</h3>"
  return render_template_string(FORM_HTML)

if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000)
