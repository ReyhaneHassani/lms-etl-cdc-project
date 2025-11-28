# kafka_clickhouse_consumer.py
import os, json, time
from kafka import KafkaConsumer
from clickhouse_driver import Client

KAFKA = os.getenv('KAFKA_BOOTSTRAP','kafka:9092')
CLICK_HOST = os.getenv('CLICKHOUSE_HOST','clickhouse')
CLICK_PORT = int(os.getenv('CLICKHOUSE_PORT',9000))

consumer = KafkaConsumer(
    bootstrap_servers=[KAFKA],
    auto_offset_reset='earliest',
    enable_auto_commit=True,
    group_id='ch-writer',
    value_deserializer=lambda m: json.loads(m.decode('utf-8'))
)

# subscribe to all debezium topics prefix (postgres_server.*)
consumer.subscribe(pattern='postgres_server.*')

ch = Client(host=CLICK_HOST, port=CLICK_PORT)

# create a simple raw table to store changes (schema-on-write can be improved)
ch.execute("""
CREATE TABLE IF NOT EXISTS lms_changes_raw (
  server_name String,
  table_name String,
  op_type String,
  payload String,
  ts DateTime DEFAULT now()
) ENGINE = MergeTree() ORDER BY ts
""")

print("Kafka->ClickHouse consumer started")
for msg in consumer:
    try:
        topic = msg.topic
        val = msg.value
        # Debezium payload structure: val['payload'] has 'after','before','op'
        payload = val.get('payload')
        op = payload.get('op') if payload else None
        source = payload.get('source') if payload else {}
        table = source.get('table') if source else topic
        server = source.get('db','postgres')
        ch.execute("INSERT INTO lms_changes_raw (server_name, table_name, op_type, payload) VALUES",
                   [(server, table, op, json.dumps(payload))])
    except Exception as e:
        print("error processing message:", e)
        time.sleep(1)
