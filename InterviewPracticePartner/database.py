import sqlite3

def init_db():
    conn = sqlite3.connect("interview.db")
    c = conn.cursor()

    # Table for storing session metadata
    c.execute("""
    CREATE TABLE IF NOT EXISTS interview_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT,
        level TEXT,
        date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        start_time TEXT,
        end_time TEXT,
        duration TEXT,
        overall_score INTEGER,
        communication_score INTEGER,
        technical_score INTEGER,
        behavioral_score INTEGER,
        feedback_summary TEXT,
        areas_for_improvement TEXT
    )
    """)

    # Safe migration: add columns to existing databases that are missing them
    for col in ["start_time", "end_time", "duration"]:
        try:
            c.execute(f"ALTER TABLE interview_sessions ADD COLUMN {col} TEXT")
        except sqlite3.OperationalError:
            pass  # Column already exists

    # Table for storing question-by-question details
    c.execute("""
    CREATE TABLE IF NOT EXISTS interview_details (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER,
        question TEXT,
        answer TEXT,
        feedback TEXT,
        score INTEGER,
        FOREIGN KEY (session_id) REFERENCES interview_sessions (id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()


def save_interview_session(role, level, start_time, end_time, duration, overall_score, communication_score, technical_score, behavioral_score, feedback_summary, areas_for_improvement):
    conn = sqlite3.connect("interview.db")
    c = conn.cursor()

    c.execute("""
    INSERT INTO interview_sessions (
        role, level, start_time, end_time, duration, overall_score, communication_score, technical_score, behavioral_score, feedback_summary, areas_for_improvement
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (role, level, start_time, end_time, duration, overall_score, communication_score, technical_score, behavioral_score, feedback_summary, areas_for_improvement))
    
    session_id = c.lastrowid

    conn.commit()
    conn.close()
    return session_id


def save_interview_detail(session_id, question, answer, feedback, score):
    conn = sqlite3.connect("interview.db")
    c = conn.cursor()

    c.execute("""
    INSERT INTO interview_details (session_id, question, answer, feedback, score)
    VALUES (?, ?, ?, ?, ?)
    """, (session_id, question, answer, feedback, score))

    conn.commit()
    conn.close()


def get_all_sessions():
    conn = sqlite3.connect("interview.db")
    c = conn.cursor()

    c.execute("""
    SELECT id, role, level, date, start_time, end_time, duration, overall_score, communication_score, technical_score, behavioral_score, feedback_summary, areas_for_improvement 
    FROM interview_sessions 
    ORDER BY date DESC
    """)
    data = c.fetchall()

    conn.close()
    return data


def get_session_details(session_id):
    conn = sqlite3.connect("interview.db")
    c = conn.cursor()

    c.execute("""
    SELECT question, answer, feedback, score 
    FROM interview_details 
    WHERE session_id = ? 
    ORDER BY id ASC
    """, (session_id,))
    data = c.fetchall()

    conn.close()
    return data


def clear_all_history():
    conn = sqlite3.connect("interview.db")
    c = conn.cursor()
    c.execute("DROP TABLE IF EXISTS interview_details")
    c.execute("DROP TABLE IF EXISTS interview_sessions")
    conn.commit()
    conn.close()
    init_db()