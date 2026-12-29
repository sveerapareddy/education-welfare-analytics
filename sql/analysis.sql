-- One source reference per indicator. Row numbers can change between rounds.
CREATE TABLE sources (
    survey TEXT NOT NULL CHECK (survey IN ('NFHS-5', 'NFHS-6')),
    measure TEXT NOT NULL CHECK (length(measure) > 0),
    state TEXT NOT NULL CHECK (state = 'Andhra Pradesh'),
    indicator_number INTEGER NOT NULL CHECK (indicator_number > 0),
    pdf_page INTEGER NOT NULL CHECK (pdf_page > 0),
    PRIMARY KEY (survey, measure),
    UNIQUE (survey, indicator_number)
) STRICT;

-- Keep each observation in tenths of a percent to preserve published precision.
CREATE TABLE estimates (
    survey TEXT NOT NULL,
    measure TEXT NOT NULL,
    area TEXT NOT NULL CHECK (area IN ('Urban', 'Rural', 'Total')),
    tenths INTEGER NOT NULL CHECK (tenths BETWEEN 0 AND 1000),
    PRIMARY KEY (survey, measure, area),
    FOREIGN KEY (survey, measure) REFERENCES sources (survey, measure)
) STRICT;

-- 1. Pair estimates by name. Read the published state total directly.
CREATE VIEW survey_gaps AS
SELECT s.survey, s.measure, u.tenths / 10.0 AS urban, r.tenths / 10.0 AS rural,
       t.tenths / 10.0 AS total, (u.tenths - r.tenths) / 10.0 AS gap,
       CASE WHEN u.tenths > r.tenths THEN 'Urban'
            WHEN u.tenths < r.tenths THEN 'Rural' ELSE 'Tie' END AS leader,
       s.indicator_number, s.pdf_page
FROM sources AS s
JOIN estimates AS u USING (survey, measure)
JOIN estimates AS r USING (survey, measure)
JOIN estimates AS t USING (survey, measure)
WHERE u.area = 'Urban' AND r.area = 'Rural' AND t.area = 'Total';

-- 2. Compare a given area's estimates over time. Positive means an increase.
CREATE VIEW area_changes AS
SELECT a.measure, a.area, a.tenths / 10.0 AS from_pct, b.tenths / 10.0 AS to_pct,
       (b.tenths - a.tenths) / 10.0 AS change_pp
FROM estimates AS a
JOIN estimates AS b USING (measure, area)
WHERE a.survey = 'NFHS-5' AND b.survey = 'NFHS-6';

-- 3. A change in the leading area can make a signed change look deceptively large.
-- Compare distances from zero to determine whether a disparity widened.
CREATE VIEW gap_changes AS
SELECT a.measure, a.gap AS gap_5, b.gap AS gap_6,
       a.leader AS leader_5, b.leader AS leader_6,
       ROUND(b.gap - a.gap, 1) AS signed_change_pp,
       ROUND(ABS(b.gap) - ABS(a.gap), 1) AS absolute_change_pp,
       CASE WHEN ABS(b.gap) > ABS(a.gap) THEN 'Widened'
            WHEN ABS(b.gap) < ABS(a.gap) THEN 'Narrowed'
            ELSE 'Unchanged' END AS trend
FROM survey_gaps AS a
JOIN survey_gaps AS b USING (measure)
WHERE a.survey = 'NFHS-5' AND b.survey = 'NFHS-6';
