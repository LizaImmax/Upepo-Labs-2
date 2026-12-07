-- Afya Pamoja Clinics: appointments database (Upepo Labs GCP Lab 7).
-- All names and data are fictional. Run inside psql with:  \i afya-pamoja.sql

DROP TABLE IF EXISTS appointments;
DROP TABLE IF EXISTS clinics;

CREATE TABLE clinics (
  id        SERIAL PRIMARY KEY,
  name      TEXT NOT NULL,
  town      TEXT NOT NULL
);

CREATE TABLE appointments (
  id          SERIAL PRIMARY KEY,
  clinic_id   INT  NOT NULL REFERENCES clinics(id),
  patient     TEXT NOT NULL,
  service     TEXT NOT NULL,
  starts_at   TIMESTAMP NOT NULL,
  status      TEXT NOT NULL DEFAULT 'booked'
);

INSERT INTO clinics (name, town) VALUES
  ('Afya Pamoja Kisumu Central', 'Kisumu'),
  ('Afya Pamoja Kakamega',       'Kakamega'),
  ('Afya Pamoja Bungoma',        'Bungoma'),
  ('Afya Pamoja Busia',          'Busia');

-- 120 appointments spread across the four clinics over the next five days.
INSERT INTO appointments (clinic_id, patient, service, starts_at)
SELECT
  (n % 4) + 1,
  (ARRAY['Achieng','Wafula','Nekesa','Otieno','Makokha','Atieno','Barasa','Nafula','Omondi','Wanjala'])[(n % 10) + 1]
    || ' ' ||
  (ARRAY['A.','B.','C.','D.','E.','F.','G.','H.','J.','K.','L.','M.'])[(n % 12) + 1],
  (ARRAY['Antenatal check','Child immunisation','Malaria test','Dental check','Blood pressure review','HIV counselling'])[(n % 6) + 1],
  date_trunc('day', now()) + interval '1 day' * (n % 5) + interval '8 hours' + interval '20 minutes' * (n % 24)
FROM generate_series(1, 120) AS n;

SELECT c.town, count(*) AS appointments
FROM appointments a JOIN clinics c ON c.id = a.clinic_id
GROUP BY c.town ORDER BY c.town;
