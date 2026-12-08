-- Analytics schema and the one place the analysis window is defined.
--
-- Olist's data runs from September 2016 to October 2018, but the first three
-- months and the last two are almost empty (a launch period and a cut-off
-- snapshot). Cohorts therefore start in January 2017 and activity stops at the
-- end of August 2018. Orders still count towards a customer's history before
-- the window, so nobody who bought in 2016 is mistaken for a new customer.

DROP SCHEMA IF EXISTS analytics CASCADE;
CREATE SCHEMA analytics;

CREATE TABLE analytics.analysis_window (
    first_cohort_month     date    NOT NULL,
    last_month             date    NOT NULL,  -- last complete month with activity
    repurchase_window_days integer NOT NULL,  -- "came back" means within this many days
    CHECK (first_cohort_month <= last_month)
);

INSERT INTO analytics.analysis_window VALUES ('2017-01-01', '2018-08-01', 90);
