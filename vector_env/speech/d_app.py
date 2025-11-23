# d_app.py
import os
from flask import (
    Flask,
    request,
    redirect,
    url_for,
    render_template_string,
    flash,
    jsonify,
)

from b_db import (
    create_session,
    fetch_sessions,
    fetch_session_details,
    fetch_segments_for_session,
)
from c_ai import (
    process_session_pipeline,
    answer_question_about_session,
)

app = Flask(__name__)
app.secret_key = "speech-demo-secret-change-me"


# ==========================
# Templates
# ==========================

HOME_TEMPLATE = """
<!doctype html>
<html>
<head>
  <title>OCI Speech + GenAI Demo - Sessions</title>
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
  <h1>AI Conversation Insights (OCI Speech + ADB + GenAI)</h1>
  <p>Upload or record calls, transcribe with OCI Speech, store in ADB, analyze with GenAI, and later plug into OAC.</p>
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
  <title>Upload / Record Conversation</title>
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
  <p>Choose an industry, provide context, then either upload an audio file or record from your microphone.</p>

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
  <h1>{{ session.title or ('Conversation ' ~ session.session_id) }}</h1>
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
        {% if seg.speaker_role and 'AGENT' in seg.speaker_role %}
          <span class="speaker-agent">Agent:</span>
        {% elif seg.speaker_role and 'CUSTOMER' in seg.speaker_role %}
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


# ==========================
# Routes
# ==========================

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

    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    industry      = request.form.get("industry")
    scenario      = request.form.get("scenario", "")
    title         = request.form.get("title", "")
    language_code = request.form.get("language_code", "en-US")
    audio_file    = request.files.get("audio_file")

    if not audio_file:
        if is_ajax:
            return jsonify({"error": "Audio file is required."}), 400
        flash("Audio file is required.")
        return redirect(url_for("upload"))

    # 1. Create session
    session_id = create_session(industry, scenario, title, language_code)

    # 2. Save to /tmp
    upload_dir = "/tmp/oci_speech_uploads"
    os.makedirs(upload_dir, exist_ok=True)
    local_path = os.path.join(upload_dir, f"{session_id}.wav")
    audio_file.save(local_path)

    # 3. Process pipeline (upload -> speech -> embed -> summarize -> DB)
    try:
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
            return jsonify({"session_id": session_id, "detail_url": detail_url})
        flash("Conversation uploaded and analysis completed.")
        return redirect(detail_url)
    except Exception as e:
        if is_ajax:
            return jsonify({"error": str(e)}), 500
        flash(f"Error during pipeline: {e}")
        return redirect(url_for("sessions"))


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
    answer = answer_question_about_session(session_id, question)

    return render_template_string(
        SESSION_DETAIL_TEMPLATE,
        session=session,
        segments=segments,
        answer=answer
    )


if __name__ == "__main__":
    # For local / SSH-tunnel testing
    app.run(host="0.0.0.0", port=5000, debug=True)

