-- Enable extension for UUID generation
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Schema (optional)
CREATE SCHEMA IF NOT EXISTS lms;

-- STUDENTS
CREATE TABLE lms.students (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  first_name text NOT NULL,
  last_name text NOT NULL,
  email text NOT NULL UNIQUE,
  phone text,
  birth_date date,
  city text,
  country text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- INSTRUCTORS
CREATE TABLE lms.instructors (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  first_name text NOT NULL,
  last_name text NOT NULL,
  email text NOT NULL UNIQUE,
  bio text,
  active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- COURSES
CREATE TABLE lms.courses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  instructor_id uuid NOT NULL REFERENCES lms.instructors(id) ON DELETE SET NULL,
  title text NOT NULL,
  slug text NOT NULL UNIQUE,
  short_description text,
  full_description text,
  price numeric(10,2) NOT NULL DEFAULT 0,
  language text DEFAULT 'fa',
  published boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- LESSONS
CREATE TABLE lms.lessons (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES lms.courses(id) ON DELETE CASCADE,
  title text NOT NULL,
  description text,
  position int NOT NULL DEFAULT 0, -- ordering inside course
  video_url text,
  duration_seconds int,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- ENROLLMENTS
CREATE TABLE lms.enrollments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id uuid NOT NULL REFERENCES lms.students(id) ON DELETE CASCADE,
  course_id uuid NOT NULL REFERENCES lms.courses(id) ON DELETE CASCADE,
  status text NOT NULL DEFAULT 'active', -- active, cancelled, completed
  enrolled_at timestamptz NOT NULL DEFAULT now(),
  progress_percent numeric(5,2) NOT NULL DEFAULT 0,
  last_activity_at timestamptz,
  UNIQUE (student_id, course_id)
);

-- PAYMENTS
CREATE TABLE lms.payments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid REFERENCES lms.enrollments(id) ON DELETE SET NULL,
  student_id uuid REFERENCES lms.students(id) ON DELETE SET NULL,
  course_id uuid REFERENCES lms.courses(id) ON DELETE SET NULL,
  amount numeric(12,2) NOT NULL,
  currency varchar(3) NOT NULL DEFAULT 'USD',
  status text NOT NULL DEFAULT 'pending', -- pending, succeeded, failed, refunded
  payment_provider text,
  provider_ref text,
  paid_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- QUIZZES
CREATE TABLE lms.quizzes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES lms.courses(id) ON DELETE CASCADE,
  title text NOT NULL,
  max_score int NOT NULL DEFAULT 100,
  passing_score int NOT NULL DEFAULT 50,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- QUIZ_ATTEMPTS
CREATE TABLE lms.quiz_attempts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  quiz_id uuid NOT NULL REFERENCES lms.quizzes(id) ON DELETE CASCADE,
  student_id uuid NOT NULL REFERENCES lms.students(id) ON DELETE CASCADE,
  score numeric(7,2),
  attempted_at timestamptz NOT NULL DEFAULT now(),
  duration_seconds int
);

-- REVIEWS
CREATE TABLE lms.reviews (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES lms.courses(id) ON DELETE CASCADE,
  student_id uuid REFERENCES lms.students(id) ON DELETE SET NULL,
  rating smallint NOT NULL CHECK (rating >= 1 AND rating <= 5),
  title text,
  body text,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- CERTIFICATES
CREATE TABLE lms.certificates (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL REFERENCES lms.enrollments(id) ON DELETE CASCADE,
  issued_at timestamptz NOT NULL DEFAULT now(),
  certificate_url text,
  serial_number text UNIQUE
);

-- LOGS
CREATE TABLE lms.logs (
  id bigserial PRIMARY KEY,
  user_type text, -- 'student','instructor','system',...
  user_id uuid,
  action text NOT NULL,
  metadata jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- Indexes: performance
CREATE INDEX idx_students_email ON lms.students(email);
CREATE INDEX idx_courses_instructor ON lms.courses(instructor_id);
CREATE INDEX idx_enrollments_student ON lms.enrollments(student_id);
CREATE INDEX idx_enrollments_course ON lms.enrollments(course_id);
CREATE INDEX idx_quiz_attempts_student ON lms.quiz_attempts(student_id);
CREATE INDEX idx_payments_status ON lms.payments(status);
CREATE INDEX idx_logs_user ON lms.logs(user_id);

-- Full text index for reviews.body (example)
ALTER TABLE lms.reviews ADD COLUMN searchable tsvector;
UPDATE lms.reviews SET searchable = to_tsvector('pg_catalog.simple', coalesce(title,'') || ' ' || coalesce(body,''));
CREATE INDEX idx_reviews_search ON lms.reviews USING GIN(searchable);

-- Trigger to maintain searchable tsvector
CREATE FUNCTION lms.reviews_tsv_trigger() RETURNS trigger AS $$
begin
  new.searchable := to_tsvector('pg_catalog.simple', coalesce(new.title,'') || ' ' || coalesce(new.body,''));
  return new;
end
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_reviews_tsv BEFORE INSERT OR UPDATE
  ON lms.reviews FOR EACH ROW EXECUTE FUNCTION lms.reviews_tsv_trigger();

-- Update updated_at automatically
CREATE OR REPLACE FUNCTION lms.set_updated_at()
RETURNS trigger AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to a few tables
CREATE TRIGGER trg_set_updated_students BEFORE UPDATE ON lms.students FOR EACH ROW EXECUTE FUNCTION lms.set_updated_at();
CREATE TRIGGER trg_set_updated_instructors BEFORE UPDATE ON lms.instructors FOR EACH ROW EXECUTE FUNCTION lms.set_updated_at();
CREATE TRIGGER trg_set_updated_courses BEFORE UPDATE ON lms.courses FOR EACH ROW EXECUTE FUNCTION lms.set_updated_at();
CREATE TRIGGER trg_set_updated_lessons BEFORE UPDATE ON lms.lessons FOR EACH ROW EXECUTE FUNCTION lms.set_updated_at();
