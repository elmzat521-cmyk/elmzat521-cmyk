-- Half-open local intervals [lo, hi) in minutes from midnight.
CREATE TABLE shifts (
    id INTEGER PRIMARY KEY,
    site TEXT NOT NULL, day TEXT NOT NULL, provider TEXT NOT NULL,
    lo INTEGER NOT NULL, hi INTEGER NOT NULL,
    CHECK (typeof(lo)='integer' AND typeof(hi)='integer' AND 0<=lo AND lo<hi AND hi<=1440),
    UNIQUE(day, provider)
);
CREATE TABLE events (
    shift_id INTEGER NOT NULL REFERENCES shifts(id),
    kind TEXT NOT NULL CHECK (kind IN ('confirmed','break','cancelled')),
    lo INTEGER NOT NULL, hi INTEGER NOT NULL,
    CHECK (typeof(lo)='integer' AND typeof(hi)='integer' AND lo<hi)
);
CREATE TRIGGER check_bounds BEFORE INSERT ON events
WHEN NOT EXISTS (
    SELECT 1 FROM shifts WHERE id=NEW.shift_id AND lo<=NEW.lo AND hi>=NEW.hi
)
BEGIN
    SELECT RAISE(ABORT, 'Unknown shift or event outside shift');
END;

CREATE VIEW gaps AS
WITH blocks AS (
    SELECT shift_id, lo, hi FROM events WHERE kind IN ('confirmed','break')
    UNION ALL SELECT id, lo, lo FROM shifts  -- opening boundary
    UNION ALL SELECT id, hi, hi FROM shifts  -- closing boundary
), edges AS (
    -- A nested booking may end earlier than a previous booking. Carry the
    -- furthest end forward, so a nested end cannot manufacture a free slot.
    SELECT shift_id, lo,
           MAX(hi) OVER (PARTITION BY shift_id ORDER BY lo, hi
                         ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_end
    FROM blocks
)
SELECT shift_id, prev_end AS lo, lo AS hi, lo-prev_end AS minutes
FROM edges WHERE lo>prev_end;
