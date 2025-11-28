import psycopg2
import random
import uuid
from faker import Faker
import json

fake = Faker()
Faker.seed(123)


# -----------------------------------
# POSTGRES CONNECTION
# -----------------------------------
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    dbname="lmsdb",
    user="lmsuser",
    password="lmspass"
)
cur = conn.cursor()

def new_id():
    return str(uuid.uuid4())


# =====================================================================
# 1) INSTRUCTORS
# =====================================================================

NUM_INSTRUCTORS = 10
instructors = []

print("\nInserting instructors:", NUM_INSTRUCTORS)

for _ in range(NUM_INSTRUCTORS):
    iid = new_id()
    instructors.append(iid)
    cur.execute(
        """
        INSERT INTO lms.instructors (id, first_name, last_name, email)
        VALUES (%s,%s,%s,%s)
        ON CONFLICT (id) DO NOTHING;
        """,
        (iid, fake.first_name(), fake.last_name(), fake.unique.email())
    )

conn.commit()


# =====================================================================
# 2) STUDENTS
# =====================================================================

NUM_STUDENTS = 300
students = []

print("\nInserting students:", NUM_STUDENTS)

for _ in range(NUM_STUDENTS):
    sid = new_id()
    students.append(sid)

    cur.execute(
        """
        INSERT INTO lms.students
        (id, first_name, last_name, email, phone, birth_date, city, country)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (id) DO NOTHING;
        """,
        (
            sid,
            fake.first_name(),
            fake.last_name(),
            fake.unique.email(),
            fake.phone_number(),
            fake.date_of_birth(minimum_age=16, maximum_age=50),
            fake.city(),
            fake.country()
        )
    )

conn.commit()


# =====================================================================
# 3) COURSES
# =====================================================================

NUM_COURSES = 40
courses = []

print("\nInserting courses:", NUM_COURSES)

for _ in range(NUM_COURSES):
    cid = new_id()
    courses.append(cid)

    cur.execute(
        """
        INSERT INTO lms.courses
        (id, instructor_id, title, slug, short_description,
         full_description, price, language, published)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (id) DO NOTHING;
        """,
        (
            cid,
            random.choice(instructors),
            fake.sentence(nb_words=4),
            fake.unique.slug(),
            fake.text(60),
            fake.text(200),
            round(random.uniform(10,200),2),
            random.choice(["en","fa"]),
            True
        )
    )

conn.commit()


# =====================================================================
# 4) LESSONS
# =====================================================================

lessons = []
lesson_count = 0

print("\nInserting lessons...")

for course_id in courses:
    num_lessons = random.randint(5, 15)
    for _ in range(num_lessons):
        lid = new_id()
        lessons.append(lid)

        cur.execute(
            """
            INSERT INTO lms.lessons
            (id, course_id, title, description, position, video_url, duration_seconds)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO NOTHING;
            """,
            (
                lid,
                course_id,
                fake.sentence(5),
                fake.text(120),
                random.randint(1,50),
                f"https://videos.fake/{lid}.mp4",
                random.randint(60,1800)
            )
        )
        lesson_count += 1

conn.commit()
print("Inserted lessons:", lesson_count)


# =====================================================================
# 5) ENROLLMENTS  (NO DUPLICATES)
# =====================================================================

NUM_ENROLLMENTS = 250
enrollments = []
existing_pairs = set()

print("\nInserting enrollments:", NUM_ENROLLMENTS)

for _ in range(NUM_ENROLLMENTS):

    sid = random.choice(students)
    cid = random.choice(courses)

    # جلوگیری از student+course تکراری
    if (sid, cid) in existing_pairs:
        continue

    existing_pairs.add((sid, cid))

    eid = new_id()
    enrollments.append(eid)

    cur.execute(
        """
        INSERT INTO lms.enrollments
        (id, student_id, course_id, status, progress_percent, enrolled_at)
        VALUES (%s,%s,%s,%s,%s,%s)
        ON CONFLICT (id) DO NOTHING;
        """,
        (
            eid,
            sid,
            cid,
            random.choice(["active", "completed", "cancelled"]),
            round(random.uniform(0,100),2),
            fake.date_time_this_year()
        )
    )

conn.commit()


# =====================================================================
# 6) PAYMENTS
# =====================================================================

NUM_PAYMENTS = 200
payments = []

print("\nInserting payments:", NUM_PAYMENTS)

for _ in range(NUM_PAYMENTS):
    pid = new_id()
    payments.append(pid)

    enr = random.choice(enrollments)

    cur.execute(
        """
        INSERT INTO lms.payments
        (id, enrollment_id, student_id, course_id, amount, currency, status,
         payment_provider, provider_ref, paid_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (id) DO NOTHING;
        """,
        (
            pid,
            enr,
            None,   # optional
            None,   # optional
            round(random.uniform(10,200),2),
            "USD",
            random.choice(["succeeded","failed","refunded"]),
            random.choice(["stripe","paypal","zarinpal"]),
            fake.uuid4(),
            fake.date_time_this_year()
        )
    )

conn.commit()


# =====================================================================
# 7) QUIZZES
# =====================================================================

quizzes = []
print("\nInserting quizzes...")

for c in courses:
    qid = new_id()
    quizzes.append(qid)

    cur.execute(
        """
        INSERT INTO lms.quizzes
        (id, course_id, title, max_score, passing_score)
        VALUES (%s,%s,%s,%s,%s)
        ON CONFLICT (id) DO NOTHING;
        """,
        (
            qid, c, fake.sentence(), 100, 50
        )
    )

conn.commit()


# =====================================================================
# 8) QUIZ ATTEMPTS
# =====================================================================

print("\nInserting quiz_attempts...")

attempts = []
for _ in range(200):
    aid = new_id()
    attempts.append(aid)

    cur.execute(
        """
        INSERT INTO lms.quiz_attempts
        (id, quiz_id, student_id, score, attempted_at, duration_seconds)
        VALUES (%s,%s,%s,%s,%s,%s)
        ON CONFLICT (id) DO NOTHING;
        """,
        (
            aid,
            random.choice(quizzes),
            random.choice(students),
            round(random.uniform(0,100),2),
            fake.date_time_this_year(),
            random.randint(30,600)
        )
    )

conn.commit()


# =====================================================================
# 9) REVIEWS
# =====================================================================

print("\nInserting reviews...")

reviews = []
for _ in range(100):
    rid = new_id()
    reviews.append(rid)

    cur.execute(
        """
        INSERT INTO lms.reviews
        (id, course_id, student_id, rating, title, body)
        VALUES (%s,%s,%s,%s,%s,%s)
        ON CONFLICT (id) DO NOTHING;
        """,
        (
            rid,
            random.choice(courses),
            random.choice(students),
            random.randint(1,5),
            fake.sentence(),
            fake.text(150)
        )
    )

conn.commit()


# =====================================================================
# 10) CERTIFICATES
# =====================================================================

print("\nInserting certificates...")

certificates = []
for e in enrollments:
    if random.random() < 0.25:  # 25% get certificates
        cid = new_id()
        certificates.append(cid)

        cur.execute(
            """
            INSERT INTO lms.certificates
            (id, enrollment_id, certificate_url, serial_number)
            VALUES (%s,%s,%s,%s)
            ON CONFLICT (id) DO NOTHING;
            """,
            (
                cid, e,
                f"https://cert.fake/{cid}.pdf",
                fake.unique.bothify("CERT-#######")
            )
        )

conn.commit()


# =====================================================================
# 11) LOGS
# =====================================================================

print("\nInserting logs: 200")

for _ in range(200):
    cur.execute(
        """
        INSERT INTO lms.logs
        (user_type, user_id, action, metadata)
        VALUES (%s,%s,%s,%s)
        ON CONFLICT DO NOTHING;
        """,
        (
            random.choice(["student","instructor","system"]),
            random.choice(students),
            fake.word(),
            json.dumps({"ip": fake.ipv4()})
        )
    )

conn.commit()


# =====================================================================
# DONE
# =====================================================================

cur.close()
conn.close()

print("\n✔ ALL DATA GENERATED & INSERTED SUCCESSFULLY — NO ERRORS ✔")
