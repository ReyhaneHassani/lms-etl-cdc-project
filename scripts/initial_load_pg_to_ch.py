import psycopg2
from clickhouse_driver import Client
import json

# ---------- Postgres config ----------
PG_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "lmsdb",
    "user": "lmsuser",
    "password": "lmspass",
}

# ---------- ClickHouse config ----------
CH_CONFIG = {
    "host": "localhost",
    "port": 9000,
    "database": "lms",
}


def main():
    # Connect to Postgres
    print("Connecting to Postgres...")
    pg_conn = psycopg2.connect(**PG_CONFIG)
    pg_cur = pg_conn.cursor()

    # Connect to ClickHouse
    print("Connecting to ClickHouse...")
    ch_client = Client(**CH_CONFIG)

    # -----------------------------
    # 0) TRUNCATE ClickHouse tables
    # -----------------------------
    # فقط جداول تحلیلی (نه kafka و نه MV)
    base_tables = [
        "instructors",
        "students",
        "courses",
        "lessons",
        "enrollments",
        "payments",
        "quizzes",
        "quiz_attempts",
        "reviews",
        "certificates",
        "logs",
    ]

    print("\nTruncating ClickHouse tables...")
    for tbl in base_tables:
        print(f"  TRUNCATE TABLE lms.{tbl}")
        ch_client.execute(f"TRUNCATE TABLE lms.{tbl}")

    # -----------------------------
    # 1) INSTRUCTORS
    # -----------------------------
    print("\nLoading instructors from Postgres -> ClickHouse...")
    pg_cur.execute("""
        SELECT id, first_name, last_name, email, created_at
        FROM lms.instructors;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.instructors
            (id, first_name, last_name, email, created_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} instructors")

    # -----------------------------
    # 2) STUDENTS
    # -----------------------------
    print("\nLoading students...")
    pg_cur.execute("""
        SELECT id, first_name, last_name, email, phone, city, country, birth_date, created_at
        FROM lms.students;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.students
            (id, first_name, last_name, email, phone, city, country, birth_date, created_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} students")

    # -----------------------------
    # 3) COURSES
    # -----------------------------
    print("\nLoading courses...")
    pg_cur.execute("""
        SELECT id, instructor_id, title, slug,
               COALESCE(short_description, '') AS short_description,
               COALESCE(full_description, '') AS full_description,
               price::float8 AS price,
               COALESCE(language, 'fa') AS language,
               (CASE WHEN published THEN 1 ELSE 0 END) AS published,
               created_at
        FROM lms.courses;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.courses
            (id, instructor_id, title, slug, short_description,
             full_description, price, language, published, created_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} courses")

    # -----------------------------
    # 4) LESSONS
    # -----------------------------
    print("\nLoading lessons...")
    pg_cur.execute("""
        SELECT id, course_id, title,
               COALESCE(description, '') AS description,
               COALESCE(position, 0) AS position,
               COALESCE(video_url, '') AS video_url,
               COALESCE(duration_seconds, 0) AS duration_seconds,
               created_at
        FROM lms.lessons;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.lessons
            (id, course_id, title, description, position, video_url,
             duration_seconds, created_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} lessons")

    # -----------------------------
    # 5) ENROLLMENTS
    # -----------------------------
    print("\nLoading enrollments...")
    pg_cur.execute("""
        SELECT id, student_id, course_id, status,
               progress_percent::float8 AS progress_percent,
               enrolled_at
        FROM lms.enrollments;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.enrollments
            (id, student_id, course_id, status, progress_percent, enrolled_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} enrollments")

    # -----------------------------
    # 6) PAYMENTS
    # -----------------------------
    print("\nLoading payments...")
    pg_cur.execute("""
        SELECT id, enrollment_id,
               amount::float8 AS amount,
               currency, status,
               COALESCE(payment_provider, '') AS payment_provider,
               COALESCE(provider_ref, '') AS provider_ref,
               paid_at
        FROM lms.payments;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.payments
            (id, enrollment_id, amount, currency, status,
             payment_provider, provider_ref, paid_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} payments")

    # -----------------------------
    # 7) QUIZZES
    # -----------------------------
    print("\nLoading quizzes...")
    pg_cur.execute("""
        SELECT id, course_id, title,
               COALESCE(max_score, 100) AS max_score,
               COALESCE(passing_score, 50) AS passing_score,
               created_at
        FROM lms.quizzes;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.quizzes
            (id, course_id, title, max_score, passing_score, created_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} quizzes")

    # -----------------------------
    # 8) QUIZ ATTEMPTS
    # -----------------------------
    print("\nLoading quiz_attempts...")
    pg_cur.execute("""
        SELECT id, quiz_id, student_id,
               COALESCE(score, 0)::float8 AS score,
               attempted_at,
               COALESCE(duration_seconds, 0) AS duration_seconds
        FROM lms.quiz_attempts;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.quiz_attempts
            (id, quiz_id, student_id, score, attempted_at, duration_seconds)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} quiz_attempts")

    # -----------------------------
    # 9) REVIEWS
    # -----------------------------
    print("\nLoading reviews...")
    pg_cur.execute("""
        SELECT id, course_id, student_id,
               rating,
               COALESCE(title, '') AS title,
               COALESCE(body, '') AS body,
               created_at
        FROM lms.reviews;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.reviews
            (id, course_id, student_id, rating, title, body, created_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} reviews")

    # -----------------------------
    # 10) CERTIFICATES
    # -----------------------------
    print("\nLoading certificates...")
    pg_cur.execute("""
        SELECT id, enrollment_id,
               COALESCE(certificate_url, '') AS certificate_url,
               COALESCE(serial_number, '') AS serial_number,
               issued_at
        FROM lms.certificates;
    """)
    rows = pg_cur.fetchall()
    if rows:
        ch_client.execute(
            """
            INSERT INTO lms.certificates
            (id, enrollment_id, certificate_url, serial_number, issued_at)
            VALUES
            """,
            rows,
        )
    print(f"  Inserted {len(rows)} certificates")

    # -----------------------------
    # 11) LOGS
    # -----------------------------
    print("\nLoading logs...")
    pg_cur.execute("""
        SELECT id, user_type, user_id, action, metadata::text, created_at
        FROM lms.logs;
    """)
    rows = pg_cur.fetchall()

    # تبدیل metadata json به string plain
    rows_transformed = []
    for r in rows:
        rid, user_type, user_id, action, metadata_text, created_at = r
        if metadata_text is None:
            metadata_str = ""
        else:
            metadata_str = metadata_text
        rows_transformed.append((rid, user_type or "", user_id, action or "", metadata_str, created_at))

    if rows_transformed:
        ch_client.execute(
            """
            INSERT INTO lms.logs
            (id, user_type, user_id, action, metadata, created_at)
            VALUES
            """,
            rows_transformed,
        )
    print(f"  Inserted {len(rows_transformed)} logs")

    # -----------------------------
    # Done
    # -----------------------------
    pg_cur.close()
    pg_conn.close()
    print("\n✔ Initial load from Postgres to ClickHouse completed successfully.")


if __name__ == "__main__":
    main()
