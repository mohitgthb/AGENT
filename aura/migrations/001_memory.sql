BEGIN;
CREATE TABLE IF NOT EXISTS aura_memory (
 task_id text NOT NULL,
 version bigint NOT NULL CHECK(version > 0),
 event text NOT NULL CHECK(event IN ('started','reserved','verified','review','completed')),
 snapshot jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(task_id,version)
);
CREATE UNIQUE INDEX IF NOT EXISTS aura_unique_action
 ON aura_memory(task_id,(snapshot->>'action_id')) WHERE event='reserved';
COMMIT;
