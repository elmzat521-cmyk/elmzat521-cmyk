PRAGMA foreign_keys = ON;
CREATE TABLE service (
  name TEXT PRIMARY KEY, duration INTEGER NOT NULL CHECK(duration > 0)
);
CREATE TABLE resource (
  id TEXT PRIMARY KEY, site TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('Room','Staff','Kit')),
  UNIQUE(id,site,kind)
);
CREATE TABLE bundle (
  id TEXT PRIMARY KEY, site TEXT NOT NULL,
  service TEXT NOT NULL REFERENCES service(name),
  UNIQUE(site,service)
);
CREATE TABLE member (
  bundle TEXT NOT NULL REFERENCES bundle(id),
  kind TEXT NOT NULL, resource TEXT NOT NULL REFERENCES resource(id),
  PRIMARY KEY(bundle,kind)
);
CREATE TABLE booking (
  id TEXT PRIMARY KEY, client TEXT NOT NULL,
  bundle TEXT NOT NULL REFERENCES bundle(id),
  start INTEGER NOT NULL CHECK(start BETWEEN 540 AND 1050 AND start%30=0),
  revision INTEGER NOT NULL DEFAULT 1
);
-- External calendar entries for one resource on the simulated day.
CREATE TABLE busy (
  resource TEXT NOT NULL REFERENCES resource(id),
  start INTEGER NOT NULL, finish INTEGER NOT NULL CHECK(finish>start),
  PRIMARY KEY(resource,start)
);
CREATE TABLE change_log (
  request TEXT PRIMARY KEY, booking TEXT NOT NULL REFERENCES booking(id),
  old_bundle TEXT NOT NULL REFERENCES bundle(id), old_start INTEGER NOT NULL,
  new_bundle TEXT NOT NULL REFERENCES bundle(id), new_start INTEGER NOT NULL,
  revision INTEGER NOT NULL, actor TEXT NOT NULL,
  UNIQUE(booking,revision)
);
CREATE TABLE outbox (
  request TEXT NOT NULL REFERENCES change_log(request),
  recipient TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
  PRIMARY KEY(request,recipient)
);
CREATE VIEW calendar AS
SELECT resource,start,finish,NULL AS owner FROM busy
UNION ALL
SELECT m.resource,b.start,b.start+s.duration,b.id
FROM booking b JOIN bundle u ON b.bundle=u.id
JOIN service s ON s.name=u.service JOIN member m ON m.bundle=u.id;
