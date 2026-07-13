DROP TABLE IF EXISTS mart_monitoring_gaps;
DROP TABLE IF EXISTS mart_range_screen;
DROP TABLE IF EXISTS mart_station_daily_coverage;
DROP TABLE IF EXISTS mart_daily_trends;
DROP TABLE IF EXISTS mart_metric_completeness_city;
DROP TABLE IF EXISTS mart_metric_completeness;
DROP TABLE IF EXISTS mart_station_coverage;
DROP TABLE IF EXISTS quality_checks;
DROP TABLE IF EXISTS fact_measurement;
DROP TABLE IF EXISTS fact_station_hour;
DROP TABLE IF EXISTS dim_calendar;
DROP TABLE IF EXISTS dim_station;
DROP TABLE IF EXISTS dim_metric;
DROP TABLE IF EXISTS stg_air_quality;

CREATE TABLE dim_metric (
    metric_code VARCHAR PRIMARY KEY,
    source_column VARCHAR NOT NULL UNIQUE,
    metric_name VARCHAR NOT NULL,
    unit VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    minimum_value DOUBLE NOT NULL,
    maximum_value DOUBLE NOT NULL
);

CREATE TABLE quality_checks (
    check_name VARCHAR NOT NULL,
    layer VARCHAR NOT NULL,
    severity VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    affected_rows BIGINT NOT NULL,
    details VARCHAR NOT NULL,
    checked_at TIMESTAMP NOT NULL
);
