-- migrate:up
CREATE FUNCTION notify_queued_job() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_notify('jobs', '');
    RETURN NULL;
END;
$$;
COMMENT ON FUNCTION notify_queued_job() IS 'Trigger function that sends NOTIFY on the jobs channel so idle workers wake up.';

CREATE TRIGGER jobs_notify_queued
AFTER INSERT OR UPDATE ON jobs
FOR EACH ROW WHEN (NEW.status = 'queued')
EXECUTE FUNCTION notify_queued_job();

-- migrate:down
DROP TRIGGER jobs_notify_queued ON jobs;
DROP FUNCTION notify_queued_job();
