# b_db.py
import json
import uuid
import oracledb

from a_config import get_db_conn


def create_session(industry, scenario, title, language_code):
    """
    Create a new session row and return SESSION_ID (UUID string).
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
    Each seg dict must have:
      segment_index, speaker_role, start_sec, end_sec, text,
      sentiment, sentiment_score, key_phrases, embedding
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
                    seg.get("embedding")
                ])
        conn.commit()


def fetch_sessions(industry_filter=None):
    """
    List sessions for UI.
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
    Convert LOBs to strings inside open connection to avoid DPY-1001.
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

            def lob_to_str(val):
                if isinstance(val, oracledb.LOB):
                    return val.read()
                return val

            session_id_val   = row[0]
            industry         = row[1]
            scenario         = row[2]
            title            = row[3]
            language_code    = row[4]
            audio_uri        = lob_to_str(row[5])
            upload_time      = row[6]
            duration_sec     = row[7]
            overall_sent     = row[8]
            overall_score    = row[9]
            summary_short    = lob_to_str(row[10])
            summary_detailed = lob_to_str(row[11])
            keywords_raw     = lob_to_str(row[12])
            status           = row[13]

            try:
                keywords = json.loads(keywords_raw) if keywords_raw else []
            except Exception:
                keywords = []

            session = {
                "session_id": session_id_val,
                "industry": industry,
                "scenario": scenario,
                "title": title,
                "language_code": language_code,
                "audio_uri": audio_uri,
                "upload_time": upload_time,
                "duration_sec": duration_sec,
                "overall_sentiment": overall_sent,
                "overall_score": overall_score,
                "summary_short": summary_short,
                "summary_detailed": summary_detailed,
                "keywords": keywords,
                "status": status,
            }

    return session


def fetch_segments_for_session(session_id):
    """
    Get all transcript segments for a session.
    Convert TEXT LOB to string to avoid DPY-1001.
    """
    sql = """
        SELECT SEGMENT_INDEX, SPEAKER_ROLE,
               START_TIME_SEC, END_TIME_SEC,
               TEXT, SENTIMENT, SENTIMENT_SCORE
        FROM CALL_SEGMENTS
        WHERE SESSION_ID = :1
        ORDER BY SEGMENT_INDEX
    """
    segments = []
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, [session_id])
            for r in cur:
                text_val = r[4]
                if isinstance(text_val, oracledb.LOB):
                    text_val = text_val.read()

                segments.append({
                    "segment_index": r[0],
                    "speaker_role": r[1],
                    "start_sec": r[2],
                    "end_sec": r[3],
                    "text": text_val,
                    "sentiment": r[5],
                    "sentiment_score": r[6],
                })
    return segments

