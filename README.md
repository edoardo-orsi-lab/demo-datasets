# demo-datasets

Public datasets used in demos and tutorials, organised by dataset. Every file can be fetched directly from its raw URL, with no login.

Raw URL form: `https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/<path>`

## NYC taxi (`nyc-taxi/`)

Yellow taxi trips for January 2024, plus small lookup and rule tables, a per-ride extras file with derived and simulated fields, ready-to-load dimension tables (25 files, including an `account` dimension with the P&L, the money collected for others and the trip statistics and a single-member `measures` dimension, `value`; the cube load unpivots the account columns with `UnpivotDatasetBuilder`), and a 9,883-row sample of the trips that shares the same lookups and dimensions. Details in [nyc-taxi/README.md](nyc-taxi/README.md).

- Source: [NYC Taxi & Limousine Commission (TLC) Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page).
- Terms: published by the City of New York as open data; use is subject to the [NYC Open Data terms of use](https://www.nyc.gov/home/terms-of-use.page). This repository adds a row id, renames the trip headers to snake_case, and adds derived lookup tables and simulated fields; it is not affiliated with or endorsed by the TLC.
- Simulated fields (drivers, ratings, weather, temperature) are synthetic, generated with a fixed seed by `nyc-taxi/scripts/build_extras.py`; they are not TLC data.

| File | Raw URL |
|---|---|
| `nyc-taxi/data/full/yellow_tripdata_2024_01_ride_id.parquet` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/data/full/yellow_tripdata_2024_01_ride_id.parquet |
| `nyc-taxi/lookups/zones.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/zones.csv |
| `nyc-taxi/lookups/zones_display.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/zones_display.csv |
| `nyc-taxi/lookups/payments.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/payments.csv |
| `nyc-taxi/lookups/payment_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/payment_rules.csv |
| `nyc-taxi/lookups/vendor_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/vendor_rules.csv |
| `nyc-taxi/lookups/rate_code_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/rate_code_rules.csv |
| `nyc-taxi/lookups/passengers_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/passengers_rules.csv |
| `nyc-taxi/lookups/store_and_fwd_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/store_and_fwd_rules.csv |
| `nyc-taxi/lookups/rating_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/rating_rules.csv |
| `nyc-taxi/lookups/vendors.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/vendors.csv |
| `nyc-taxi/lookups/time_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/time_rules.csv |
| `nyc-taxi/lookups/pickup_zone_map.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/pickup_zone_map.csv |
| `nyc-taxi/lookups/dropoff_zone_map.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/dropoff_zone_map.csv |
| `nyc-taxi/data/full/yellow_tripdata_2024_01_ride_extras.parquet` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/data/full/yellow_tripdata_2024_01_ride_extras.parquet |
| `nyc-taxi/data/sample/yellow_tripdata_2024_01_ride_id_sample.parquet` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/data/sample/yellow_tripdata_2024_01_ride_id_sample.parquet |
| `nyc-taxi/data/sample/yellow_tripdata_2024_01_ride_extras_sample.parquet` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/data/sample/yellow_tripdata_2024_01_ride_extras_sample.parquet |
| `nyc-taxi/lookups/rate_codes.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/rate_codes.csv |
| `nyc-taxi/lookups/drivers.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/drivers.csv |
| `nyc-taxi/lookups/calendar.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/calendar.csv |
| `nyc-taxi/scripts/build_extras.py` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/scripts/build_extras.py |
| `nyc-taxi/dimensions/time_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/time_members.csv |
| `nyc-taxi/dimensions/hour_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/hour_members.csv |
| `nyc-taxi/dimensions/pickup_zone_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/pickup_zone_members.csv |
| `nyc-taxi/dimensions/dropoff_zone_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/dropoff_zone_members.csv |
| `nyc-taxi/dimensions/vendor_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/vendor_members.csv |
| `nyc-taxi/dimensions/rate_code_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/rate_code_members.csv |
| `nyc-taxi/dimensions/payment_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/payment_members.csv |
| `nyc-taxi/dimensions/passengers_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/passengers_members.csv |
| `nyc-taxi/dimensions/store_and_fwd_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/store_and_fwd_members.csv |
| `nyc-taxi/dimensions/driver_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/driver_members.csv |
| `nyc-taxi/dimensions/depot_prev_year_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/depot_prev_year_members.csv |
| `nyc-taxi/dimensions/experience_band_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/experience_band_members.csv |
| `nyc-taxi/dimensions/car_type_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/car_type_members.csv |
| `nyc-taxi/dimensions/shift_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/shift_members.csv |
| `nyc-taxi/dimensions/rating_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/rating_members.csv |
| `nyc-taxi/dimensions/weather_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/weather_members.csv |
| `nyc-taxi/dimensions/day_type_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/day_type_members.csv |
| `nyc-taxi/dimensions/weekday_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/weekday_members.csv |
| `nyc-taxi/dimensions/distance_band_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/distance_band_members.csv |
| `nyc-taxi/dimensions/duration_band_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/duration_band_members.csv |
| `nyc-taxi/dimensions/tip_band_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/tip_band_members.csv |
| `nyc-taxi/dimensions/airport_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/airport_members.csv |
| `nyc-taxi/dimensions/congestion_zone_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/congestion_zone_members.csv |
| `nyc-taxi/dimensions/account_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/account_members.csv |
| `nyc-taxi/dimensions/measures_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/dimensions/measures_members.csv |

## NYC property sales (`nyc-property-sales/`)

Every recorded property sale in New York City from 2016 to 2025, plus lookup and rule tables and ready-to-load dimension tables. Details in [nyc-property-sales/README.md](nyc-property-sales/README.md).

- Source: [NYC Department of Finance, Citywide Annualized Calendar Sales Update](https://data.cityofnewyork.us/City-Government/NYC-Citywide-Annualized-Calendar-Sales-Update/w2pb-icbu) on NYC Open Data.
- Terms: published by the City of New York as open data; use is subject to the [NYC Open Data terms of use](https://www.nyc.gov/home/terms-of-use.page). This repository splits the file by sale year and adds derived lookup tables; it is not affiliated with or endorsed by the Department of Finance.

| File | Raw URL |
|---|---|
| `nyc-property-sales/sales/nyc_property_sales_2016.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2016.csv |
| `nyc-property-sales/sales/nyc_property_sales_2017.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2017.csv |
| `nyc-property-sales/sales/nyc_property_sales_2018.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2018.csv |
| `nyc-property-sales/sales/nyc_property_sales_2019.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2019.csv |
| `nyc-property-sales/sales/nyc_property_sales_2020.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2020.csv |
| `nyc-property-sales/sales/nyc_property_sales_2021.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2021.csv |
| `nyc-property-sales/sales/nyc_property_sales_2022.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2022.csv |
| `nyc-property-sales/sales/nyc_property_sales_2023.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2023.csv |
| `nyc-property-sales/sales/nyc_property_sales_2024.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2024.csv |
| `nyc-property-sales/sales/nyc_property_sales_2025.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/sales/nyc_property_sales_2025.csv |
| `nyc-property-sales/lookups/boroughs.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/lookups/boroughs.csv |
| `nyc-property-sales/lookups/neighborhoods.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/lookups/neighborhoods.csv |
| `nyc-property-sales/lookups/building_classes.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/lookups/building_classes.csv |
| `nyc-property-sales/lookups/tax_classes.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/lookups/tax_classes.csv |
| `nyc-property-sales/lookups/sale_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/lookups/sale_rules.csv |
| `nyc-property-sales/dimensions/property_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/dimensions/property_members.csv |
| `nyc-property-sales/dimensions/building_class_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/dimensions/building_class_members.csv |
| `nyc-property-sales/dimensions/time_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/dimensions/time_members.csv |
| `nyc-property-sales/dimensions/sale_year_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/dimensions/sale_year_members.csv |
| `nyc-property-sales/dimensions/sale_type_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/dimensions/sale_type_members.csv |
| `nyc-property-sales/dimensions/tax_class_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/dimensions/tax_class_members.csv |
| `nyc-property-sales/dimensions/measures_members.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-property-sales/dimensions/measures_members.csv |
