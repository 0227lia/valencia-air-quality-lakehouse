CREATE TABLE mart_station_coverage AS
SELECT
    station_name,
    first_observation,
    last_observation,
    source_rows,
    distinct_hours,
    expected_hours,
    hourly_availability_pct
FROM dim_station
ORDER BY station_name;

CREATE TABLE mart_metric_completeness AS
SELECT
    station.station_name,
    metric.metric_code,
    metric.metric_name,
    metric.unit,
    metric.category,
    COUNT(hourly.source_row_id) AS expected_rows,
    COUNT(measurement.measurement_value) AS observed_values,
    ROUND(
        100.0 * COUNT(measurement.measurement_value) / NULLIF(COUNT(hourly.source_row_id), 0),
        2
    ) AS completeness_pct
FROM fact_station_hour AS hourly
JOIN dim_station AS station USING (station_key)
CROSS JOIN dim_metric AS metric
LEFT JOIN fact_measurement AS measurement
    ON measurement.source_row_id = hourly.source_row_id
    AND measurement.metric_code = metric.metric_code
GROUP BY
    station.station_name,
    metric.metric_code,
    metric.metric_name,
    metric.unit,
    metric.category
ORDER BY station.station_name, metric.metric_code;

CREATE TABLE mart_metric_completeness_city AS
SELECT
    metric_code,
    metric_name,
    unit,
    category,
    SUM(expected_rows) AS expected_rows,
    SUM(observed_values) AS observed_values,
    ROUND(100.0 * SUM(observed_values) / NULLIF(SUM(expected_rows), 0), 2) AS completeness_pct
FROM mart_metric_completeness
GROUP BY metric_code, metric_name, unit, category
ORDER BY category, metric_code;

CREATE TABLE mart_daily_trends AS
SELECT
    CAST(measurement.observed_at AS DATE) AS observation_date,
    station.station_name,
    metric.metric_code,
    metric.metric_name,
    metric.unit,
    AVG(measurement.measurement_value) AS daily_mean,
    MIN(measurement.measurement_value) AS daily_min,
    MAX(measurement.measurement_value) AS daily_max,
    COUNT(*) AS observed_hours
FROM fact_measurement AS measurement
JOIN dim_station AS station USING (station_key)
JOIN dim_metric AS metric USING (metric_code)
WHERE metric.category = 'pollutant'
GROUP BY
    CAST(measurement.observed_at AS DATE),
    station.station_name,
    metric.metric_code,
    metric.metric_name,
    metric.unit;

CREATE TABLE mart_station_daily_coverage AS
SELECT
    station.station_name,
    CAST(hourly.observed_at AS DATE) AS observation_date,
    COUNT(*) AS available_hours
FROM fact_station_hour AS hourly
JOIN dim_station AS station USING (station_key)
GROUP BY station.station_name, CAST(hourly.observed_at AS DATE);

CREATE TABLE mart_range_screen AS
SELECT
    metric.metric_code,
    metric.metric_name,
    metric.unit,
    metric.minimum_value,
    metric.maximum_value,
    COUNT(*) AS out_of_range_rows,
    MIN(measurement.measurement_value) AS observed_min,
    MAX(measurement.measurement_value) AS observed_max
FROM fact_measurement AS measurement
JOIN dim_metric AS metric USING (metric_code)
WHERE measurement.measurement_value < metric.minimum_value
   OR measurement.measurement_value > metric.maximum_value
GROUP BY
    metric.metric_code,
    metric.metric_name,
    metric.unit,
    metric.minimum_value,
    metric.maximum_value
ORDER BY out_of_range_rows DESC, metric.metric_code;

CREATE TABLE mart_monitoring_gaps AS
WITH full_station_days AS (
    SELECT
        station.station_name,
        CAST(day_series.observation_date AS DATE) AS observation_date
    FROM dim_station AS station,
    LATERAL GENERATE_SERIES(
        CAST(station.first_observation AS DATE) + INTERVAL 1 DAY,
        CAST(station.last_observation AS DATE) - INTERVAL 1 DAY,
        INTERVAL 1 DAY
    ) AS day_series(observation_date)
)
SELECT
    days.station_name,
    days.observation_date,
    COALESCE(coverage.available_hours, 0) AS available_hours,
    24 - COALESCE(coverage.available_hours, 0) AS missing_hours
FROM full_station_days AS days
LEFT JOIN mart_station_daily_coverage AS coverage USING (station_name, observation_date)
WHERE COALESCE(coverage.available_hours, 0) < 24
ORDER BY missing_hours DESC, station_name, observation_date;
