# c_ai.py
import json
import time
import array
import re

from a_config import (
    OBJECT_STORAGE_NAMESPACE,
    SPEECH_BUCKET_NAME,
    COMPARTMENT_OCID,  # used for GenAI calls
    GEN_MODEL_ID,
    EMBED_MODEL_ID,
    genai_client,
    GenModels,
    speech_client,
    object_storage_client,
    get_db_conn,
)
from b_db import (
    update_session_audio_uri,
    insert_segments,
    update_session_after_analysis,
)

from oci.ai_speech.models import (
    CreateTranscriptionJobDetails,
    ObjectListInlineInputLocation,
    ObjectLocation,
    OutputLocation,
    TranscriptionSettings,
    TranscriptionModelDetails,
    Diarization,
)

# ==========================
# Object Storage: upload audio
# ==========================

def upload_audio_to_object_storage(local_path, industry, session_id):
    """
    Upload audio file to Object Storage and return logical oci:// URI.
    We always store as {industry}/{session_id}.wav.
    """
    object_name = f"{industry}/{session_id}.wav"

    with open(local_path, "rb") as f:
        object_storage_client.put_object(
            namespace_name=OBJECT_STORAGE_NAMESPACE,
            bucket_name=SPEECH_BUCKET_NAME,
            object_name=object_name,
            put_object_body=f
        )

    audio_uri = f"oci://{OBJECT_STORAGE_NAMESPACE}/{SPEECH_BUCKET_NAME}/{object_name}"
    return audio_uri


# ==========================
# Embeddings (Cohere embed via OCI GenAI)
# ==========================

def embed_texts(texts, input_type="SEARCH_DOCUMENT"):
    """
    Use OCI Generative AI (Cohere embed model) to embed a list of texts.
    Returns a list of array('d') vectors compatible with VECTOR columns.
    """
    if not texts:
        return []

    details = GenModels.EmbedTextDetails(
        inputs=texts,
        serving_mode=GenModels.OnDemandServingMode(model_id=EMBED_MODEL_ID),
        compartment_id=COMPARTMENT_OCID,
        input_type=input_type,
        truncate="NONE",
    )

    resp = genai_client.embed_text(details)
    embs = resp.data.embeddings

    vectors = []
    for emb in embs:
        # emb can be a plain list, or an object with `.values`
        if isinstance(emb, list):
            vec = emb
        elif hasattr(emb, "values"):
            vec = list(emb.values)
        else:
            vec = list(emb)
        vectors.append(array.array("d", vec))

    return vectors


def enrich_segments_with_embeddings(segments):
    """
    Attach embeddings to each segment dict under 'embedding' key.
    """
    texts = [s.get("text", "") for s in segments]
    vectors = embed_texts(texts, input_type="SEARCH_DOCUMENT")
    for seg, vec in zip(segments, vectors):
        seg["embedding"] = vec
    return segments


# ==========================
# Summarization (Cohere Command via OCI GenAI)
# ==========================

def summarize_call_with_llm(segments):
    """
    Summarize a call and compute overall sentiment/keywords using GEN_MODEL_ID.
    Uses CohereLlmInferenceRequest + GenerateTextDetails (new SDK style).
    """
    full_text = "\n".join(
        f"[{s['speaker_role']}] {s['text']}" for s in segments if s.get("text")
    )

    if not full_text.strip():
        return {
            "short": "No transcript available.",
            "detailed": "No transcript text was found for this call.",
            "overall_sentiment": None,
            "overall_score": None,
            "keywords": []
        }

    prompt = f"""
You are analyzing a customer service call transcript.

Transcript:
\"\"\"
{full_text}
\"\"\"

Return a JSON object with the following keys:
- short_summary: 2-3 line executive summary
- detailed_summary: a detailed but concise paragraph about the call
- overall_sentiment: one of ["POSITIVE", "NEUTRAL", "NEGATIVE"]
- overall_sentiment_score: a float from -1.0 (very negative) to 1.0 (very positive)
- keywords: a list of 5-10 key phrases

Respond with ONLY valid JSON, no extra text.
"""

    # --- NEW: build CohereLlmInferenceRequest first ---
    llm_request = GenModels.CohereLlmInferenceRequest(
        prompt=prompt,
        is_stream=False,
        max_tokens=400,
        temperature=0.2,
        top_p=0.9,
        frequency_penalty=0.0,
        presence_penalty=0.0,
    )

    details = GenModels.GenerateTextDetails(
        compartment_id=COMPARTMENT_OCID,
        serving_mode=GenModels.OnDemandServingMode(model_id=GEN_MODEL_ID),
        inference_request=llm_request,
    )

    resp = genai_client.generate_text(details)
    # Cohere-style response
    text = resp.data.inference_response.generated_texts[0].text.strip()

    try:
        data = json.loads(text)
    except Exception:
        # If model returns plain text instead of JSON, still show something
        return {
            "short": text[:200],
            "detailed": text,
            "overall_sentiment": None,
            "overall_score": None,
            "keywords": []
        }

    return {
        "short": data.get("short_summary"),
        "detailed": data.get("detailed_summary"),
        "overall_sentiment": data.get("overall_sentiment"),
        "overall_score": data.get("overall_sentiment_score"),
        "keywords": data.get("keywords") or [],
    }


# ==========================
# Helpers for parsing Speech JSON
# ==========================

def _time_to_sec(v):
    """
    Convert either '1.23s' or numeric to float seconds.
    """
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if s.endswith("s"):
        s = s[:-1]
    try:
        return float(s)
    except Exception:
        return 0.0


def _build_segments_from_tokens(tokens):
    """
    Build sentence-like segments from a token list with startTime/endTime.
    We split on punctuation tokens like '.', '?', '!'.
    """
    segments = []
    current = []

    def flush():
        nonlocal segments, current
        if not current:
            return
        text = " ".join(t.get("token", "") for t in current)
        text = (
            text.replace(" ,", ",")
                .replace(" .", ".")
                .replace(" !", "!")
                .replace(" ?", "?")
        )
        start = _time_to_sec(current[0].get("startTime") or current[0].get("start_time"))
        end = _time_to_sec(current[-1].get("endTime") or current[-1].get("end_time"))
        segments.append({
            "segment_index": len(segments),
            "speaker_role": "SPEAKER",   # diarization off for now
            "start_sec": start,
            "end_sec": end,
            "text": text.strip(),
            "sentiment": None,
            "sentiment_score": None,
            "key_phrases": [],
            "embedding": None,
        })
        current = []

    for tok in tokens:
        token_text = tok.get("token", "")
        tok_type = tok.get("type")
        current.append(tok)

        if tok_type == "PUNCTUATION" and token_text in [".", "!", "?"]:
            flush()

    flush()
    return segments


def _build_segments_from_transcription_text(full_text):
    """
    Fallback: if we only have a big transcription string, chunk it into
    sentence-like segments without timings.
    """
    segments = []
    parts = re.split(r'(?<=[\.!?])\s+', full_text.strip())
    idx = 0
    for part in parts:
        p = part.strip()
        if not p:
            continue
        segments.append({
            "segment_index": idx,
            "speaker_role": "SPEAKER",
            "start_sec": 0.0,
            "end_sec": 0.0,
            "text": p,
            "sentiment": None,
            "sentiment_score": None,
            "key_phrases": [],
            "embedding": None,
        })
        idx += 1
    return segments


def _parse_speech_json(result_json):
    """
    Robust parser that works with:
      - transcriptions[0].segments
      - or transcriptions[0].tokens
      - or just transcriptions[0].transcription
    """
    transcriptions = result_json.get("transcriptions") or []
    if not transcriptions:
        return [], 0.0

    t0 = transcriptions[0]

    # 1) Try direct segments (if the output has them)
    raw_segments = t0.get("segments")
    if raw_segments:
        segments = []
        total_duration = 0.0
        for i, seg in enumerate(raw_segments):
            start = seg.get("startTime") or seg.get("start_time")
            end = seg.get("endTime") or seg.get("end_time")
            text = seg.get("text", "")
            speaker = seg.get("speakerLabel") or seg.get("speaker_label") or "SPEAKER"
            s = _time_to_sec(start)
            e = _time_to_sec(end)
            total_duration = max(total_duration, e)
            segments.append({
                "segment_index": i,
                "speaker_role": speaker,
                "start_sec": s,
                "end_sec": e,
                "text": text,
                "sentiment": None,
                "sentiment_score": None,
                "key_phrases": [],
                "embedding": None,
            })
        return segments, total_duration

    # 2) Try tokens
    tokens = t0.get("tokens") or t0.get("words") or []
    full_text = t0.get("transcription") or t0.get("formattedTranscription") or ""

    if tokens:
        segments = _build_segments_from_tokens(tokens)
        total_duration = 0.0
        for seg in segments:
            total_duration = max(total_duration, seg["end_sec"])
        return segments, total_duration

    # 3) Fallback: just use full transcription as text, no timing
    if full_text.strip():
        segments = _build_segments_from_transcription_text(full_text)
        return segments, 0.0

    # 4) Nothing usable
    return [], 0.0


# ==========================
# OCI Speech transcription (batch)
# ==========================

def transcribe_with_oci_speech(industry, session_id, language_code):
    """
    Run OCI Speech on audio in Object Storage and build segments.
    Uses ObjectListInlineInputLocation + ObjectLocation.

    Returns (segments, total_duration).
    """
    object_name = f"{industry}/{session_id}.wav"
    lang = language_code or "en-US"

    input_location = ObjectListInlineInputLocation(
        location_type="OBJECT_LIST_INLINE_INPUT_LOCATION",
        object_locations=[
            ObjectLocation(
                namespace_name=OBJECT_STORAGE_NAMESPACE,
                bucket_name=SPEECH_BUCKET_NAME,
                object_names=[object_name],
            )
        ],
    )

    model_details = TranscriptionModelDetails(
        domain=TranscriptionModelDetails.DOMAIN_GENERIC,
        language_code=lang,
        transcription_settings=TranscriptionSettings(
            diarization=Diarization(
                is_diarization_enabled=False,  # you can turn on later
                number_of_speakers=2
            )
        ),
    )

    job_details = CreateTranscriptionJobDetails(
        compartment_id=COMPARTMENT_OCID,
        display_name=f"speech_{session_id}",
        input_location=input_location,
        output_location=OutputLocation(
            namespace_name=OBJECT_STORAGE_NAMESPACE,
            bucket_name=SPEECH_BUCKET_NAME,
            prefix=f"speech-results/{session_id}",
        ),
        model_details=model_details,
    )

    create_resp = speech_client.create_transcription_job(job_details)
    job_id = create_resp.data.id

    # Poll until the job finishes
    while True:
        job = speech_client.get_transcription_job(job_id).data
        if job.lifecycle_state in ("SUCCEEDED", "FAILED", "CANCELED"):
            break
        time.sleep(5)

    if job.lifecycle_state != "SUCCEEDED":
        raise RuntimeError(
            f"Speech job failed: {job.lifecycle_state} - {job.lifecycle_details}"
        )

    out_loc    = job.output_location
    out_ns     = out_loc.namespace_name
    out_bucket = out_loc.bucket_name
    out_prefix = out_loc.prefix

    # Find JSON result file
    list_resp = object_storage_client.list_objects(
        namespace_name=out_ns,
        bucket_name=out_bucket,
        prefix=out_prefix,
    )

    result_key = None
    for obj in list_resp.data.objects:
        if obj.name.endswith(".json"):
            result_key = obj.name
            break

    if not result_key:
        raise RuntimeError("No transcription JSON found in Speech output.")

    obj_resp = object_storage_client.get_object(
        namespace_name=out_ns,
        bucket_name=out_bucket,
        object_name=result_key,
    )
    content_bytes = obj_resp.data.content
    result_json   = json.loads(content_bytes)

    # ✅ robust parsing
    segments, total_duration = _parse_speech_json(result_json)
    return segments, total_duration


# ==========================
# Main pipeline
# ==========================

def process_session_pipeline(session_id, local_audio_path,
                             industry, scenario, title, language_code):
    """
    Full pipeline:
      1. Upload audio to Object Storage
      2. Run OCI Speech transcription
      3. Embeddings
      4. Summarization + sentiment + keywords
      5. Persist to DB
    """
    # 1. Upload audio
    audio_uri = upload_audio_to_object_storage(local_audio_path, industry, session_id)
    update_session_audio_uri(session_id, audio_uri)

    # 2. Transcribe with OCI Speech
    segments, total_duration = transcribe_with_oci_speech(
        industry, session_id, language_code
    )

    if not segments:
        update_session_after_analysis(
            session_id=session_id,
            duration_sec=None,
            overall_sentiment=None,
            overall_score=None,
            summary_short="No transcript segments produced.",
            summary_detailed="OCI Speech finished but returned no usable segments.",
            keywords_list=[]
        )
        return

    # 3. Embeddings
    enrich_segments_with_embeddings(segments)

    # 4. Summarize
    summary = summarize_call_with_llm(segments)

    # 5. Persist
    insert_segments(session_id, segments)

    update_session_after_analysis(
        session_id=session_id,
        duration_sec=int(total_duration),
        overall_sentiment=summary["overall_sentiment"],
        overall_score=summary["overall_score"],
        summary_short=summary["short"],
        summary_detailed=summary["detailed"],
        keywords_list=summary["keywords"],
    )


# ==========================
# Q&A over one session (vector search)
# ==========================

def answer_question_about_session(session_id, question_text):
    """
    Vector-based Q&A on one call:
      1. Embed question as SEARCH_QUERY
      2. Vector search CALL_SEGMENTS for that session
      3. Use top-K segments as context for GEN_MODEL_ID
    """
    # 1. Embed question
    q_vec_list = embed_texts([question_text], input_type="SEARCH_QUERY")
    if not q_vec_list:
        return "I couldn't embed the question."

    q_vec = q_vec_list[0]

    # 2. Vector search
    sql = """
        SELECT TEXT, SPEAKER_ROLE, START_TIME_SEC, END_TIME_SEC
        FROM CALL_SEGMENTS
        WHERE SESSION_ID = :sid
        ORDER BY VECTOR_DISTANCE(EMBEDDING, :qvec USING COSINE)
        FETCH FIRST 5 ROWS ONLY
    """

    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, {"sid": session_id, "qvec": q_vec})
            rows = cur.fetchall()

    if not rows:
        return "I couldn't find any transcript segments for this conversation."

    context_lines = []
    for text, speaker, start, end in rows:
        context_lines.append(
            f"[{speaker or 'SPEAKER'} {float(start):.1f}s–{float(end):.1f}s] {text}"
        )
    context = "\n".join(context_lines)

    # 3. Ask LLM (RAG-style prompt)
    prompt = f"""
You are an assistant answering questions about a single phone conversation.
You MUST base your answer ONLY on the context below. If the answer is not in the context, say you don't know.

Context:
\"\"\"
{context}
\"\"\"

Question: {question_text}

Answer in a concise paragraph suitable for a call analytics dashboard.
"""

    llm_request = GenModels.CohereLlmInferenceRequest(
        prompt=prompt,
        is_stream=False,
        max_tokens=256,
        temperature=0.2,
        top_p=0.9,
        frequency_penalty=0.0,
        presence_penalty=0.0,
    )

    details = GenModels.GenerateTextDetails(
        compartment_id=COMPARTMENT_OCID,
        serving_mode=GenModels.OnDemandServingMode(model_id=GEN_MODEL_ID),
        inference_request=llm_request,
    )

    resp = genai_client.generate_text(details)
    answer = resp.data.inference_response.generated_texts[0].text.strip()
    return answer

