import os
import uuid
import json
from datetime import datetime

from flask import (
    Flask,
    request,
    redirect,
    url_for,
    render_template_string,
    flash,
    jsonify,
)

import oracledb
import oci

# =============================
# 1. CONFIGURATION
# =============================

# --- ADB config (from you) ---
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

# --- OCI config ---
# Assumes ~/.oci/config is present. If you prefer instance principals, we can change this later.
OCI_CONFIG = oci.config.from_file()

# --- Object Storage details (your values) ---
OBJECT_STORAGE_NAMESPACE = "axg4dygrbmkf"
SPEECH_BUCKET_NAME       = "njocidemo"

# Embedding / LLM model IDs (placeholders for later)
EMBED_MODEL_ID = "cohere.embed-english-v3.0"    # example
GEN_MODEL_ID   = "cohere.command-a-03-2025"     # example


# =============================
# 2. APP & DB
# =============================

app = Flask(__name__)
app.secret_key = "changeme-demo-secret"  # required for flash messages


def get_db_conn():
    return oracledb.connect(
        user=ADB_USER,
        password=ADB_PASSWORD,
        dsn=DSN,
        wallet_password=ADB_PASSWORD
    )


# =============================
# 3. DB HELPER FUNCTIONS
# =============================

def create_session(industry, scenario, title, language_code):
    """
    Create a new row in CALL_SESSIONS with minimal info.
    Returns session_id (string).
    """
    session_id = str(uuid.uuid4())
    sql = """
        INSERT INTO CALL_SESSIONS
        (SESSION_ID, INDUSTRY, SCENARIO, TITLE, LANGUAGE_CODE, STATUS, UPLOAD_TIME)
        VALUES (:1, :2, :3, :4, :5, 'UPLOADED', SYSTIMESTAMP)
    """
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, [session_id, industry, scenario, title, language_code])
        conn.commit()
    return session_id


def update_session_after_analysis(session_id, duration_sec,
                                  overall_sentiment, overall_score,
                                  summary_short, summary_detailed,
                                  keywords_list):
    """
    Update CALL_SESSIONS after full pipeline (transcription + analysis).
    """
    keywords_json = json.dumps(keywords_list, ensure_ascii=False)
    sql = """
        UPDATE CALL_SESSIONS
        SET DURATION_SEC            = :1,
            OVERALL_SENTIMENT       = :2,
            OVERALL_SENTIMENT_SCORE = :3,
            SUMMARY_SHORT           = :4,
            SUMMARY_DETAILED        = :5,
            KEYWORDS_JSON           = :6,
            STATUS                  = 'ANALYZED'
        WHERE SESSION_ID = :7
    """
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, [
                duration_sec,
                overall_sentiment,
                overall_score,
                summary_short,
                summary_detailed,
                keywords_json,
                session_id
            ])
        conn.commit()


def update_session_audio_uri(session_id, audio_uri):
    """
    Save Object Storage URI for the audio file.
    """
    sql = """
        UPDATE CALL_SESSIONS
        SET AUDIO_OBJECT_URI = :1
        WHERE SESSION_ID = :2
    """
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, [audio_uri, session_id])
        conn.commit()


def insert_segments(session_id, segments):
    """
    Insert enriched segments into CALL_SEGMENTS.
    segments is a list of dicts:
      {
        "segment_index": int,
        "speaker_role": str,
        "start_sec": float,
        "end_sec": float,
        "text": str,
        "sentiment": str,
        "sentiment_score": float,
        "key_phrases": list[str],
        "embedding": list[float] or None
      }
    """
    sql = """
        INSERT INTO CALL_SEGMENTS (
            SESSION_ID,
            SEGMENT_INDEX,
            SPEAKER_ROLE,
            START_TIME_SEC,
            END_TIME_SEC,
            TEXT,
            SENTIMENT,
            SENTIMENT_SCORE,
            KEY_PHRASES_JSON,
            EMBEDDING
        )
        VALUES (
            :1, :2, :3, :4, :5, :6, :7, :8, :9, :10
        )
    """
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            for seg in segments:
                key_phrases_json = json.dumps(seg.get("key_phrases", []), ensure_ascii=False)
                cur.execute(sql, [
                    session_id,
                    seg["segment_index"],
                    seg.get("speaker_role"),
                    seg.get("start_sec"),
                    seg.get("end_sec"),
                    seg["text"],
                    seg.get("sentiment"),
                    seg.get("sentiment_score"),
                    key_phrases_json,
                    seg.get("embedding")  # VECTOR value or None
                ])
        conn.commit()


def fetch_sessions(industry_filter=None):
    """
    Get sessions for listing.
    """
    base_sql = """
        SELECT SESSION_ID, INDUSTRY, SCENARIO, TITLE,
               UPLOAD_TIME, DURATION_SEC,
               OVERALL_SENTIMENT, OVERALL_SENTIMENT_SCORE, STATUS
        FROM CALL_SESSIONS
    """
    where_clause = ""
    params = []
    if industry_filter and industry_filter != "ALL":
        where_clause = " WHERE INDUSTRY = :1"
        params = [industry_filter]

    order_clause = " ORDER BY UPLOAD_TIME DESC"

    sql = base_sql + where_clause + order_clause

    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()

    sessions = []
    for r in rows:
        sessions.append({
            "session_id": r[0],
            "industry": r[1],
            "scenario": r[2],
            "title": r[3],
            "upload_time": r[4],
            "duration_sec": r[5],
            "overall_sentiment": r[6],
            "overall_score": r[7],
            "status": r[8],
        })
    return sessions


def fetch_session_details(session_id):
    """
    Get one session + its summaries/keywords.
    Handles CLOB/LOB values correctly and avoids DPY-1001.
    """
    sql = """
        SELECT SESSION_ID, INDUSTRY, SCENARIO, TITLE,
               LANGUAGE_CODE, AUDIO_OBJECT_URI, UPLOAD_TIME,
               DURATION_SEC, OVERALL_SENTIMENT, OVERALL_SENTIMENT_SCORE,
               SUMMARY_SHORT, SUMMARY_DETAILED, KEYWORDS_JSON, STATUS
        FROM CALL_SESSIONS
        WHERE SESSION_ID = :1
    """
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, [session_id])
            row = cur.fetchone()

            if not row:
                return None

            # helper: LOB -> str
            def lob_to_str(val):
                if isinstance(val, oracledb.LOB):
                    return val.read()
                return val

            summary_short    = lob_to_str(row[10])
            summary_detailed = lob_to_str(row[11])
            keywords_raw     = lob_to_str(row[12])

            # decode JSON safely
            try:
                keywords = json.loads(keywords_raw) if keywords_raw else []
            except Exception:
                keywords = []

            session = {
                "session_id": row[0],
                "industry": row[1],
                "scenario": row[2],
                "title": row[3],
                "language_code": row[4],
                "audio_uri": row[5],
                "upload_time": row[6],
                "duration_sec": row[7],
                "overall_sentiment": row[8],
                "overall_score": row[9],
                "summary_short": summary_short,
                "summary_detailed": summary_detailed,
                "keywords": keywords,
                "status": row[13],
            }

    return session


def fetch_segments_for_session(session_id):
    """
    Get all segments for a session, ordered.
    """
    sql = """
        SELECT SEGMENT_INDEX, SPEAKER_ROLE,
               START_TIME_SEC, END_TIME_SEC,
               TEXT, SENTIMENT, SENTIMENT_SCORE
        FROM CALL_SEGMENTS
        WHERE SESSION_ID = :1
        ORDER BY SEGMENT_INDEX
    """
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, [session_id])
            rows = cur.fetchall()

    segments = []
    for r in rows:
        segments.append({
            "segment_index": r[0],
            "speaker_role": r[1],
            "start_sec": r[2],
            "end_sec": r[3],
            "text": r[4],
            "sentiment": r[5],
            "sentiment_score": r[6]
        })
    return segments


# =============================
# 4. OBJECT STORAGE + PIPELINE STUBS
# =============================

def upload_audio_to_object_storage(local_path, industry, session_id):
    """
    Upload audio file to OCI Object Storage (private bucket).
    Returns object_uri usable by Speech and our DB.
    """
    object_name = f"{industry}/{session_id}.wav"

    object_client = oci.object_storage.ObjectStorageClient(OCI_CONFIG)

    with open(local_path, "rb") as f:
        object_client.put_object(
            namespace_name=OBJECT_STORAGE_NAMESPACE,
            bucket_name=SPEECH_BUCKET_NAME,
            object_name=object_name,
            put_object_body=f
        )

    # Logical URI stored in DB
    audio_uri = f"oci://{OBJECT_STORAGE_NAMESPACE}/{SPEECH_BUCKET_NAME}/{object_name}"
    return audio_uri


def process_session_pipeline(session_id, local_audio_path,
                             industry, scenario, title, language_code):
    """
    Main pipeline for:
    - Uploading audio to Object Storage
    - Calling OCI Speech
    - Splitting into segments
    - Enriching with sentiment, keywords, embeddings
    - Summarizing + updating DB

    For now, this is a STUB that:
    - Uploads audio
    - Inserts a dummy segment
    - Inserts a dummy summary & sentiment
    """
    # 1. Upload to Object Storage
    audio_uri = upload_audio_to_object_storage(local_audio_path, industry, session_id)
    update_session_audio_uri(session_id, audio_uri)

    # TODO: 2. Call OCI Speech, get transcript, build real segments
    # TODO: 3. Per-segment: sentiment, keywords, embeddings
    # TODO: 4. Compute overall sentiment & summaries

    # For now, we simulate a 10-second call with one segment
    dummy_segments = [
        {
            "segment_index": 0,
            "speaker_role": "CUSTOMER",
            "start_sec": 0.0,
            "end_sec": 10.0,
            "text": "This is a dummy transcript segment for testing the end-to-end UI & DB.",
            "sentiment": "NEUTRAL",
            "sentiment_score": 0.0,
            "key_phrases": ["dummy transcript", "testing"],
            "embedding": None  # TODO: add real embedding vector
        }
    ]
    insert_segments(session_id, dummy_segments)

    dummy_summary_short = "Customer spoke about a dummy test call for verification."
    dummy_summary_detailed = (
        "This is a placeholder detailed summary. "
        "In the real pipeline, we will use OCI Speech transcription "
        "and OCI Generative AI to produce rich summaries and sentiment insights."
    )
    dummy_keywords = ["dummy", "test", "verification"]

    update_session_after_analysis(
        session_id=session_id,
        duration_sec=10,
        overall_sentiment="NEUTRAL",
        overall_score=0.0,
        summary_short=dummy_summary_short,
        summary_detailed=dummy_summary_detailed,
        keywords_list=dummy_keywords
    )


def answer_question_about_session(session_id, question_text):
    """
    Q&A stub for now.
    Later:
      - Embed question
      - Vector search in CALL_SEGMENTS
      - Use LLM with retrieved segments
    For now: returns a placeholder answer.
    """
    return (
        "This is a placeholder answer. "
        "Once embeddings + LLM are wired, I will answer "
        "based strictly on the actual conversation."
    )


# =============================
# 5. FLASK ROUTES & UI
# =============================

HOME_TEMPLATE = """
<!doctype html>
<html>
<head>
  <title>OCI Speech Demo - Conversations</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 20px; }
    header { margin-bottom: 20px; }
    .session-card {
      border: 1px solid #ddd; border-radius: 8px;
      padding: 10px 15px; margin-bottom: 10px;
    }
    .badge { padding: 2px 8px; border-radius: 12px; font-size: 0.8em; }
    .badge-status { background: #eee; }
    .badge-sent-pos { background: #d4fccc; }
    .badge-sent-neg { background: #ffd6d6; }
    .badge-sent-neutral { background: #f0f0f0; }
  </style>
</head>
<body>
<header>
  <h1>AI Conversation Insights (OCI Speech + ADB)</h1>
  <p>Multi-industry demo: upload calls, transcribe, analyze, and chat with the conversations.</p>
  <p>
    <a href="{{ url_for('upload') }}">Upload / Record New Conversation</a>
  </p>
  <form method="get" action="{{ url_for('sessions') }}">
    <label>Industry:
      <select name="industry">
        <option value="ALL" {% if selected_industry == 'ALL' %}selected{% endif %}>All</option>
        {% for ind in ['TELCO', 'BANKING', 'HEALTH', 'RETAIL', 'PUBLIC', 'OTHER'] %}
          <option value="{{ ind }}" {% if selected_industry == ind %}selected{% endif %}>{{ ind }}</option>
        {% endfor %}
      </select>
    </label>
    <button type="submit">Filter</button>
  </form>
</header>

{% with messages = get_flashed_messages() %}
  {% if messages %}
    <ul>
      {% for msg in messages %}
        <li style="color: red;">{{ msg }}</li>
      {% endfor %}
    </ul>
  {% endif %}
{% endwith %}

{% for s in sessions %}
  <div class="session-card">
    <h3>{{ s.title or ('Session ' ~ s.session_id) }}</h3>
    <p>
      <strong>Industry:</strong> {{ s.industry }} |
      <strong>Scenario:</strong> {{ s.scenario or '-' }} |
      <strong>Uploaded:</strong> {{ s.upload_time }}
    </p>
    <p>
      <span class="badge badge-status">Status: {{ s.status }}</span>
      {% if s.overall_sentiment %}
        {% set cls = 'badge-sent-neutral' %}
        {% if s.overall_sentiment == 'POSITIVE' %}{% set cls = 'badge-sent-pos' %}{% endif %}
        {% if s.overall_sentiment == 'NEGATIVE' %}{% set cls = 'badge-sent-neg' %}{% endif %}
        <span class="badge {{ cls }}">Sentiment: {{ s.overall_sentiment }} ({{ s.overall_score }})</span>
      {% endif %}
      {% if s.duration_sec %}
        <span class="badge badge-status">Duration: {{ s.duration_sec }}s</span>
      {% endif %}
    </p>
    <p>
      <a href="{{ url_for('session_detail', session_id=s.session_id) }}">View & Analyze</a>
    </p>
  </div>
{% else %}
  <p>No sessions yet. <a href="{{ url_for('upload') }}">Upload your first conversation.</a></p>
{% endfor %}

</body>
</html>
"""


UPLOAD_TEMPLATE = """
<!doctype html>
<html>
<head>
  <title>Upload / Record Conversation - OCI Speech Demo</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 20px; }
    form div { margin-bottom: 10px; }
    fieldset { margin-bottom: 20px; }
    #record-controls button { margin-right: 8px; }
    #record-status { font-size: 0.9em; color: #333; margin-top: 5px; }
  </style>
</head>
<body>
  <h1>Upload / Record Conversation</h1>
  <p>Choose an industry, provide context, then either upload a file or record live from your microphone.</p>

  <form id="upload-form" method="post" enctype="multipart/form-data">
    <fieldset>
      <legend>Conversation metadata</legend>
      <div>
        <label>Industry:
          <select name="industry" required>
            <option value="TELCO">TELCO</option>
            <option value="BANKING">BANKING</option>
            <option value="HEALTH">HEALTH</option>
            <option value="RETAIL">RETAIL</option>
            <option value="PUBLIC">PUBLIC</option>
            <option value="OTHER">OTHER</option>
          </select>
        </label>
      </div>
      <div>
        <label>Scenario:
          <input type="text" name="scenario" placeholder="Complaint, subscription, loan inquiry..." />
        </label>
      </div>
      <div>
        <label>Title:
          <input type="text" name="title" placeholder="Short label for this call" />
        </label>
      </div>
      <div>
        <label>Language code:
          <input type="text" name="language_code" value="en-US" />
        </label>
      </div>
    </fieldset>

    <fieldset>
      <legend>Option 1: Upload existing audio file</legend>
      <div>
        <label>Audio File:
          <input type="file" name="audio_file" accept="audio/*" />
        </label>
      </div>
      <div>
        <button type="submit">Upload File & Analyze</button>
        <a href="{{ url_for('sessions') }}">Back to sessions</a>
      </div>
    </fieldset>

    <fieldset>
      <legend>Option 2: Record live from microphone</legend>
      <div id="record-controls">
        <button type="button" id="btn-start">Start Recording</button>
        <button type="button" id="btn-stop" disabled>Stop & Analyze</button>
      </div>
      <div id="record-status">Idle.</div>
    </fieldset>
  </form>

  <script>
    let mediaRecorder = null;
    let recordedChunks = [];
    let recordedBlob = null;

    const btnStart  = document.getElementById('btn-start');
    const btnStop   = document.getElementById('btn-stop');
    const statusElt = document.getElementById('record-status');
    const formElt   = document.getElementById('upload-form');

    btnStart.addEventListener('click', async () => {
      try {
        recordedChunks = [];
        recordedBlob = null;

        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaRecorder = new MediaRecorder(stream);

        mediaRecorder.ondataavailable = (e) => {
          if (e.data && e.data.size > 0) {
            recordedChunks.push(e.data);
          }
        };

        mediaRecorder.onstop = () => {
          recordedBlob = new Blob(recordedChunks, { type: 'audio/webm' });
          statusElt.textContent = 'Recording stopped. Uploading and analyzing...';
          uploadRecording();
        };

        mediaRecorder.start();
        btnStart.disabled = true;
        btnStop.disabled = false;
        statusElt.textContent = 'Recording... Click "Stop & Analyze" when done.';
      } catch (err) {
        console.error('Error starting recording:', err);
        statusElt.textContent = 'Error accessing microphone. Check browser permissions.';
      }
    });

    btnStop.addEventListener('click', () => {
      if (mediaRecorder && mediaRecorder.state === 'recording') {
        mediaRecorder.stop();
        btnStop.disabled = true;
      }
    });

    function uploadRecording() {
      if (!recordedBlob) {
        statusElt.textContent = 'No recording available.';
        return;
      }

      const formData = new FormData();
      const industry      = formElt.querySelector('select[name="industry"]').value;
      const scenario      = formElt.querySelector('input[name="scenario"]').value;
      const title         = formElt.querySelector('input[name="title"]').value;
      const language_code = formElt.querySelector('input[name="language_code"]').value;

      formData.append('industry', industry);
      formData.append('scenario', scenario);
      formData.append('title', title);
      formData.append('language_code', language_code);
      formData.append('audio_file', recordedBlob, 'recording.webm');

      fetch("{{ url_for('upload') }}", {
        method: 'POST',
        headers: {
          'X-Requested-With': 'XMLHttpRequest'
        },
        body: formData
      })
      .then(res => {
        if (!res.ok) {
          throw new Error('Upload failed with status ' + res.status);
        }
        return res.json();
      })
      .then(data => {
        if (data.detail_url) {
          statusElt.textContent = 'Analysis complete. Redirecting...';
          window.location.href = data.detail_url;
        } else {
          statusElt.textContent = 'Upload succeeded, but no detail URL returned.';
        }
      })
      .catch(err => {
        console.error('Error uploading recording:', err);
        statusElt.textContent = 'Error uploading recording: ' + err;
      });
    }
  </script>
</body>
</html>
"""


SESSION_DETAIL_TEMPLATE = """
<!doctype html>
<html>
<head>
  <title>Conversation Detail - {{ session.title or session.session_id }}</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 20px; }
    .segment {
      border-bottom: 1px solid #eee;
      padding: 5px 0;
    }
    .speaker-agent { font-weight: bold; color: #004b8d; }
    .speaker-customer { font-weight: bold; color: #aa0000; }
    .badge { padding: 2px 8px; border-radius: 12px; font-size: 0.8em; background: #eee; }
    .qna-box { margin-top: 20px; padding: 10px; border: 1px solid #ddd; border-radius: 8px; }
    textarea { width: 100%; height: 80px; }
    pre { background: #f8f8f8; padding: 10px; border-radius: 5px; white-space: pre-wrap; }
  </style>
</head>
<body>
  <h1>{{ session.title or 'Conversation ' ~ session.session_id }}</h1>
  <p>
    <strong>Industry:</strong> {{ session.industry }} |
    <strong>Scenario:</strong> {{ session.scenario or '-' }} |
    <strong>Language:</strong> {{ session.language_code or '-' }}
  </p>
  <p>
    <strong>Uploaded:</strong> {{ session.upload_time }} |
    <strong>Duration:</strong> {{ session.duration_sec or '-' }} s
  </p>
  <p>
    <strong>Sentiment:</strong>
    {% if session.overall_sentiment %}
      {{ session.overall_sentiment }} ({{ session.overall_score }})
    {% else %}
      Not analyzed yet
    {% endif %}
  </p>
  <p>
    <strong>Audio URI:</strong> {{ session.audio_uri or '-' }}
  </p>

  {% if session.summary_short %}
    <h2>Summary (short)</h2>
    <p>{{ session.summary_short }}</p>
  {% endif %}

  {% if session.summary_detailed %}
    <h2>Summary (detailed)</h2>
    <pre>{{ session.summary_detailed }}</pre>
  {% endif %}

  {% if session.keywords %}
    <h3>Keywords / Topics</h3>
    <p>
      {% for kw in session.keywords %}
        <span class="badge">{{ kw }}</span>
      {% endfor %}
    </p>
  {% endif %}

  <h2>Transcript</h2>
  {% for seg in segments %}
    <div class="segment">
      <div>
        [{{ "%.1f"|format(seg.start_sec or 0) }}s - {{ "%.1f"|format(seg.end_sec or 0) }}s]
        {% if seg.speaker_role == 'AGENT' %}
          <span class="speaker-agent">Agent:</span>
        {% elif seg.speaker_role == 'CUSTOMER' %}
          <span class="speaker-customer">Customer:</span>
        {% else %}
          <strong>{{ seg.speaker_role or 'Speaker' }}:</strong>
        {% endif %}
      </div>
      <div>{{ seg.text }}</div>
      {% if seg.sentiment %}
        <div><small>Sentiment: {{ seg.sentiment }} ({{ seg.sentiment_score }})</small></div>
      {% endif %}
    </div>
  {% else %}
    <p>No segments found yet.</p>
  {% endfor %}

  <div class="qna-box">
    <h2>Ask a question about this conversation</h2>
    <form method="post" action="{{ url_for('ask_session_question', session_id=session.session_id) }}">
      <textarea name="question" placeholder="Why did the customer call? What was the resolution?" required></textarea>
      <div style="margin-top: 10px;">
        <button type="submit">Ask</button>
        <a href="{{ url_for('sessions') }}">Back to sessions</a>
      </div>
    </form>

    {% if answer %}
      <h3>Answer</h3>
      <pre>{{ answer }}</pre>
    {% endif %}
  </div>

</body>
</html>
"""


@app.route("/")
def home():
    return redirect(url_for("sessions"))


@app.route("/sessions")
def sessions():
    industry = request.args.get("industry", "ALL")
    sessions_list = fetch_sessions(industry_filter=industry)
    return render_template_string(
        HOME_TEMPLATE,
        sessions=sessions_list,
        selected_industry=industry
    )


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "GET":
        return render_template_string(UPLOAD_TEMPLATE)

    # POST
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    industry = request.form.get("industry")
    scenario = request.form.get("scenario", "")
    title = request.form.get("title", "")
    language_code = request.form.get("language_code", "en-US")
    audio_file = request.files.get("audio_file")

    if not audio_file:
        if is_ajax:
            return jsonify({"error": "Audio file is required."}), 400
        else:
            flash("Audio file is required.")
            return redirect(url_for("upload"))

    # 1. Create session in DB
    session_id = create_session(industry, scenario, title, language_code)

    # 2. Save file locally (temp)
    upload_dir = "/tmp/oci_speech_uploads"
    os.makedirs(upload_dir, exist_ok=True)
    local_path = os.path.join(upload_dir, f"{session_id}.wav")
    audio_file.save(local_path)

    # 3. Run pipeline (currently stub)
    process_session_pipeline(
        session_id=session_id,
        local_audio_path=local_path,
        industry=industry,
        scenario=scenario,
        title=title,
        language_code=language_code
    )

    detail_url = url_for("session_detail", session_id=session_id)

    if is_ajax:
        # Live recording path: respond with JSON so JS can redirect
        return jsonify({
            "session_id": session_id,
            "detail_url": detail_url
        })
    else:
        # Classic file upload flow
        flash("Conversation uploaded and (stub) analysis completed.")
        return redirect(detail_url)


@app.route("/session/<session_id>", methods=["GET"])
def session_detail(session_id):
    session = fetch_session_details(session_id)
    if not session:
        flash("Session not found.")
        return redirect(url_for("sessions"))

    segments = fetch_segments_for_session(session_id)
    return render_template_string(
        SESSION_DETAIL_TEMPLATE,
        session=session,
        segments=segments,
        answer=None
    )


@app.route("/session/<session_id>/ask", methods=["POST"])
def ask_session_question(session_id):
    question = request.form.get("question", "").strip()
    if not question:
        flash("Please enter a question.")
        return redirect(url_for("session_detail", session_id=session_id))

    session = fetch_session_details(session_id)
    if not session:
        flash("Session not found.")
        return redirect(url_for("sessions"))

    segments = fetch_segments_for_session(session_id)

    # For now, use stub
    answer = answer_question_about_session(session_id, question)

    return render_template_string(
        SESSION_DETAIL_TEMPLATE,
        session=session,
        segments=segments,
        answer=answer
    )


if __name__ == "__main__":
    # For testing; for “event mode” you can wrap this with nohup
    app.run(host="0.0.0.0", port=5000, debug=True)

