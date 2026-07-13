CREATE TABLE fact_station_hour AS
SELECT
    source.source_row_id,
    source.observed_at,
    station.station_key
FROM stg_air_quality AS source
JOIN dim_station AS station USING (station_name);

CREATE TABLE fact_measurement AS
SELECT source.source_row_id, source.observed_at, station.station_key, 'pm1' AS metric_code, source.pm1 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.pm1 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'pm25' AS metric_code, source.pm25 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.pm25 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'pm10' AS metric_code, source.pm10 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.pm10 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'no' AS metric_code, source.no AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.no IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'no2' AS metric_code, source.no2 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.no2 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'nox' AS metric_code, source.nox AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.nox IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'o3' AS metric_code, source.o3 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.o3 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'so2' AS metric_code, source.so2 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.so2 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'co' AS metric_code, source.co AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.co IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'wind_speed' AS metric_code, source.wind_speed AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.wind_speed IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'wind_direction' AS metric_code, source.wind_direction AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.wind_direction IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'nh3' AS metric_code, source.nh3 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.nh3 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'c7h8' AS metric_code, source.c7h8 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.c7h8 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'c6h6' AS metric_code, source.c6h6 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.c6h6 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'noise' AS metric_code, source.noise AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.noise IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'c8h10' AS metric_code, source.c8h10 AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.c8h10 IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'temperature' AS metric_code, source.temperature AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.temperature IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'humidity' AS metric_code, source.humidity AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.humidity IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'pressure' AS metric_code, source.pressure AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.pressure IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'radiation' AS metric_code, source.radiation AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.radiation IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'precipitation' AS metric_code, source.precipitation AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.precipitation IS NOT NULL
UNION ALL
SELECT source.source_row_id, source.observed_at, station.station_key, 'max_wind_speed' AS metric_code, source.max_wind_speed AS measurement_value
FROM stg_air_quality AS source JOIN dim_station AS station USING (station_name) WHERE source.max_wind_speed IS NOT NULL;
