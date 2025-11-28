import json
import psycopg2
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import os

DATA_FILE = "/opt/airflow/data/full_fake_data.json"

def insert_record():
    print("TASK STARTED - trying to insert…")

    if not os.path.exists(DATA_FILE):
        print("Data file not found:", DATA_FILE)
        return

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    records = data.get("students", [])

    if not records:
        print("NO STUDENTS LEFT")
        return

    student = records[0]
    remaining = records[1:]

    conn = psycopg2.connect(
        host="postgres",
        port=5432,
        dbname="lmsdb",
        user="lmsuser",
        password="lmspass"
    )

    cur = conn.cursor()

    query = """
        INSERT INTO lms.students
        (first_name, last_name, email, phone, birth_date, city, country)
        VALUES (%s, %s, %s, %s, %s, %s, %s);
    """

    cur.execute(query, (
        student["first_name"],
        student["last_name"],
        student["email"],
        student["phone"],
        student["birth_date"],
        student["city"],
        student["country"],
    ))

    conn.commit()
    cur.close()
    conn.close()

    data["students"] = remaining

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print("Inserted 1 student ✔")


default_args = {"owner": "airflow"}

with DAG(
    "ingest_lms_students_every_30s",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule_interval=timedelta(seconds=30),
    catchup=False,
    tags=["lms"],
) as dag:

    ingest_task = PythonOperator(
        task_id="insert_student",
        python_callable=insert_record,
    )

    ingest_task  # ⬅ همین خط باعث اجرا می‌شود!
