# Data Card

## Origin

The pipeline downloads a public CSV distributed by the Valencia Open Data portal under the dataset labelled "Hourly air quality data since 2016." The pipeline records the exact URL, HTTP headers available at retrieval time, byte count and SHA-256 hash in `data/raw/source_manifest.json`.

## Unit of observation

The published file contains station-hour rows with pollutants and meteorological/environmental variables. The warehouse converts the wide source into a long measurement fact without imputation.

## Scope and caveats

- The dataset title, historical coverage and actual rows can diverge when the publisher revises a distribution. The generated report therefore shows the observed minimum and maximum timestamps rather than assuming its name is exact.
- Blank cells remain missing values. They are excluded from metric aggregates and counted in completeness denominators.
- Station names are publisher-provided labels. This repository does not infer coordinates or join external demographic data.
- The pipeline does not evaluate health risk, legal compliance, sensor calibration or causal effects.
- The source contains only public environmental observations; no personal data is collected or stored.

## Reuse

Use of the raw dataset is governed by the publisher's terms. The code here is MIT-licensed, but that license does not replace the source license.
