-- A sidecar flight transition and its notification commit together.
CREATE TRIGGER fleet_event_fanout AFTER INSERT ON fleet_events BEGIN
  INSERT INTO outbox (seq) VALUES (NEW.change_seq);
END;
