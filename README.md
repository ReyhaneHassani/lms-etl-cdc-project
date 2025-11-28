LMS ETL & CDC Project
This project implements an end-to-end data engineering pipeline for an LMS (Learning Management System).
 The system uses PostgreSQL, Debezium, Kafka, ClickHouse, and Superset, all deployed via Docker Compose.
The pipeline loads LMS data into PostgreSQL, streams CDC events through Kafka using Debezium, stores them in ClickHouse for analytics, and visualizes insights using Superset.
Project Architecture


Components included in the pipeline:
PostgreSQL (operational LMS database)


Debezium (captures CDC events)


Kafka (streaming transport layer)


Python Kafka Consumer (transforms CDC data)


ClickHouse (analytical warehouse)


Superset (dashboarding and BI)


Docker Compose (orchestration)


Pipeline Flow
A. Initial Data Load
 Fake student and course data is generated using Python and inserted into PostgreSQL using a loader script.
B. Change Data Capture (CDC)
 Debezium captures row-level database changes from PostgreSQL using logical decoding.
 Inserted rows are sent as CDC messages to Kafka topics.
C. Kafka → ClickHouse Loader
 A Python consumer reads messages from Kafka and loads them into a ClickHouse MergeTree table for analytics.
D. BI and Dashboards
 Superset connects to ClickHouse and visualizes LMS metrics such as enrollments, student trends, and geographic distribution.
How CDC Works in This System
The Debezium connector is defined with:
connector.class=PostgresConnector


plugin.name=pgoutput


slot.name=debezium_slot_lms


topic.prefix=lms


table.include.list=lms.students


A sample CDC message (simplified):
{
 "op": "c",
 "after": {
 "id": "...",
 "first_name": "...",
 "email": "...",
 "created_at": "...",
 "updated_at": "..."
 }
 }
ClickHouse Schema
A Kafka engine table receives raw Kafka messages:
CREATE TABLE kafka_lms (...) ENGINE = Kafka;
A materialized view transforms them:
CREATE MATERIALIZED VIEW mv_lms_students TO students_final AS SELECT ...
The final analytics table:
students_final (MergeTree)
Dashboards Implemented in Superset
Example dashboards created:
Student registrations over time


Enrollment count per course


Daily/weekly growth trends


Student demographics by city and country


How to Run the Pipeline
Start all services:
docker compose -f docker-compose.big.yml up -d
Initialize Superset:
docker exec -it superset superset fab create-admin
 docker exec -it superset superset db upgrade
 docker exec -it superset superset init
Access services:
Superset: http://localhost:8088


PostgreSQL: localhost:5432


ClickHouse: localhost:9000


Kafka Connect: http://localhost:8083


Repository Structure
docker-compose.big.yml
 Dockerfile.superset
 Dockerfile.kafka_consumer
 connector_lms.json
 kafka_clickhouse_consumer.py
 populate_fake_data.py
 schema.sql
 dags/
 data/
 logs/
 plugins/
Notes


The CDC pipeline has been validated by inserting rows into PostgreSQL and observing them in Kafka and ClickHouse.


The materialized view ensures real-time ingestion into the analytics table.


Superset provides a complete BI layer for visualizing LMS insights.


Airflow integration is optional and can be introduced for scheduled ingestion.
