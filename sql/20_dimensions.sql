CREATE TABLE dim_station AS
SELECT
    ROW_NUMBER() OVER (ORDER BY station_name)::INTEGER AS station_key,
    station_name,
    MIN(observed_at) AS first_observation,
    MAX(observed_at) AS last_observation,
    COUNT(*) AS source_rows,
    COUNT(DISTINCT observed_at) AS distinct_hours,
    DATE_DIFF('hour', MIN(observed_at), MAX(observed_at)) + 1 AS expected_hours,
    ROUND(
        100.0 * COUNT(DISTINCT observed_at)
        / NULLIF(DATE_DIFF('hour', MIN(observed_at), MAX(observed_at)) + 1, 0),
        2
    ) AS hourly_availability_pct
FROM stg_air_quality
WHERE station_name IS NOT NULL AND observed_at IS NOT NULL
GROUP BY station_name;

CREATE TABLE dim_calendar AS
SELECT DISTINCT
    CAST(observed_at AS DATE) AS observation_date,
    EXTRACT(year FROM observed_at)::INTEGER AS year,
    EXTRACT(month FROM observed_at)::INTEGER AS month,
    EXTRACT(quarter FROM observed_at)::INTEGER AS quarter,
    EXTRACT(dow FROM observed_at)::INTEGER AS day_of_week,
    EXTRACT(hour FROM observed_at)::INTEGER AS hour
FROM stg_air_quality
WHERE observed_at IS NOT NULL;
