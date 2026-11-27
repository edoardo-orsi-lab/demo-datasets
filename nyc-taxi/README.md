# NYC taxi, January 2024

## Source

NYC Taxi & Limousine Commission (TLC) [Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), yellow taxi trips for January 2024 (`yellow_tripdata_2024-01.parquet`), and the TLC [taxi zone lookup](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv). Code meanings follow the TLC [yellow trip data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf). Published as open data by the City of New York; see the [NYC Open Data terms of use](https://www.nyc.gov/home/terms-of-use.page).

## Trips

`data/full/yellow_tripdata_2024-01_ride_id.parquet`: 2,964,624 rows, about 62 MB.

What we changed: added a `ride_id` column (int64), numbered 1..N in the original file order. Every other column and row is unchanged.

| Column | Type |
|---|---|
| ride_id | int64 |
| VendorID | int32 |
| tpep_pickup_datetime | timestamp[ns] |
| tpep_dropoff_datetime | timestamp[ns] |
| passenger_count | int64 |
| trip_distance | double |
| RatecodeID | int64 |
| store_and_fwd_flag | string |
| PULocationID | int32 |
| DOLocationID | int32 |
| payment_type | int64 |
| fare_amount | double |
| extra | double |
| mta_tax | double |
| tip_amount | double |
| tolls_amount | double |
| improvement_surcharge | double |
| total_amount | double |
| congestion_surcharge | double |
| Airport_fee | double |

18 rows have a pickup outside January 2024: 2002-12-31 (2), 2009-01-01 (3), 2023-12-31 (10) and 2024-02-01 (3). They stay in; the calendar and the `time` dimension include those days so every row loads.

Dirty rows in the source, left as they are: 60,371 trips with `trip_distance` 0 and 59 over 100 miles; 56 with the dropoff before the pickup, 814 with zero duration and 1,772 over 6 hours; 38,341 with `fare_amount` 0 or less (refunds and reversals carry negative amounts); 140,162 rows with no `passenger_count`, `RatecodeID`, `store_and_fwd_flag`, `congestion_surcharge` or `Airport_fee` (all with `payment_type` 0, Flex fare). The bands in the extras file put these rows in an explicit Invalid or Not recorded member; every dimension names its member for an empty source value Not recorded.

## Ride extras

`data/full/yellow_tripdata_2024-01_ride_extras.parquet`: 2,964,624 rows, about 18 MB. One row per ride, in the same order as the trips file; join on `ride_id`. Built by `scripts/build_extras.py` (see Rebuilding).

Simulated fields are synthetic: drawn at random with a fixed seed to make the demo richer. They are not TLC data and say nothing about real drivers, ratings or weather.

| Column | Type | Kind | Meaning |
|---|---|---|---|
| ride_id | int64 | source | Key to the trips file |
| driver_id | dictionary string | simulated | A driver from `lookups/drivers.csv` whose shift covers the pickup hour; more experienced drivers get more trips |
| rating | int8, null | simulated | Passenger rating 1-5, null (not rated) on about 30% of rides; skewed high, slightly better for experienced drivers and for tips over 20%, lower for card trips with no tip |
| pickup_day | dictionary string | derived | `tpep_pickup_datetime` as YYYY-MM-DD |
| pickup_hour | int8 | derived | Hour of `tpep_pickup_datetime`, 0-23 |
| duration_min | float32 | derived | `tpep_dropoff_datetime` minus `tpep_pickup_datetime` in minutes, 2 decimals; negative when the dropoff is before the pickup |
| distance_band | dictionary string | derived | From `trip_distance`: Under 1 mile, 1-2 miles, 2-5 miles, 5-10 miles, 10-20 miles, Over 20 miles; Invalid for 0 or less or over 100 miles; Not recorded for null |
| duration_band | dictionary string | derived | From `duration_min`: Under 5 min, 5-10 min, 10-20 min, 20-30 min, 30-60 min, Over 60 min; Invalid when the dropoff is not after the pickup or the trip lasts over 6 hours |
| tip_band | dictionary string | derived | `tip_amount` as a share of `fare_amount`: No tip, Under 10%, 10-20%, Over 20%; n/a for cash (`payment_type` 2, cash tips are not recorded); Invalid for a negative tip or a tip on a fare of 0 or less |
| airport | dictionary string | derived | JFK, LaGuardia, Newark or None: the pickup zone if it is an airport (132 JFK, 138 LaGuardia, 1 Newark), else the dropoff zone, else `RatecodeID` 2 (JFK) or 3 (Newark); an `Airport_fee` on an East Elmhurst pickup (zone 70, next to LaGuardia) counts as LaGuardia |
| congestion_zone | dictionary string | derived | Yes when `congestion_surcharge` is not 0 (negative values are reversals of a charge), No when 0, Not recorded when null |

Airport: 9,961 East Elmhurst pickups with an airport fee are set to LaGuardia; 471 other rides charged an airport fee with no airport zone or rate code (spread over many zones, pickup zone 264 Unknown the most common) stay None. Congestion zone: 28,825 rows have a negative surcharge and count as Yes.

## Sample

`data/sample/` holds a small cut of both trip files for quick tests: every 300th ride (`ride_id % 300 == 1`), 9,883 rows.

- `data/sample/yellow_tripdata_2024-01_ride_id_sample.parquet`: about 270 KB.
- `data/sample/yellow_tripdata_2024-01_ride_extras_sample.parquet`: about 100 KB.

Both files have the same schema and values as the full files and the same `ride_id`s in the same order. The sample shares the lookups and dimension tables with the full data, so it loads against the same dimensions. It covers 31 days (all of January 2024, none of the 4 out-of-period days), 160 pickup zones, 210 dropoff zones and 5,650 drivers.

## Lookups

All CSV, UTF-8, with a header row.

- `lookups/zones.csv`: TLC taxi zone lookup, unchanged apart from LF line endings. Columns `LocationID, Borough, Zone, service_zone`; 265 rows. Joins to `PULocationID` / `DOLocationID`.
- `lookups/payments.csv`: payment type codes. Columns `payment_type, payment`; 7 rows. Joins to `payment_type`.
- `lookups/payment_rules.csv`: the same mapping as regex rules, one row per code, writing the payment name from `payment_type` into a new `payment` column. Columns `description, execution_order, source_cols, pattern, replacement, target_col, overwrite_if_populated`; 7 rows. For a regex find-and-replace step instead of a join.
- `lookups/hour_rules.csv`, `vendor_rules.csv`, `rate_code_rules.csv`, `passengers_rules.csv`, `store_and_fwd_rules.csv`, `rating_rules.csv`: the same kind of regex rules for the other code columns, one anchored rule per code (`^1$`) writing the member name of the matching dimension into a new column named after the dimension (`hour`, `vendor`, `rate_code`, `passengers`, `store_and_fwd`, `rating`), with `overwrite_if_populated` false. Source columns `pickup_hour` (extras file), `VendorID`, `RatecodeID`, `passenger_count`, `store_and_fwd_flag` and `rating` (extras file). Rows: 24, 4, 8, 11, 3 and 6. A column that can be null ends with a `^$` rule to Not recorded. Generated by `scripts/build_extras.py` from the dimension tables.
- `lookups/vendors.csv`: technology vendor codes. Columns `vendor_id, vendor`; 4 rows. `vendor_id` joins to `VendorID`.
- `lookups/ratecodes.csv`: rate codes from the TLC data dictionary. Columns `rate_code_id, ratecode`; 8 rows, the last with an empty `rate_code_id` labelled Not recorded for the 140,162 null rows. `rate_code_id` joins to `RatecodeID`.
- `lookups/drivers.csv` (simulated): 8,000 drivers. Columns `driver_id` (D00001 to D08000), `depot` (6 depots named after NYC areas), `experience_band` (Under 1 year, 1-3 years, 3-10 years, Over 10 years), `car_type` (Sedan, Hybrid sedan, Electric sedan, SUV, Minivan, Wheelchair accessible), `car_group` (Standard, Low emission, Large, Accessible), `shift` (Day 05:00-16:59, Night 17:00-04:59), then the previous year's structure: `region_prev_year` (Queens, Brooklyn, Bronx) and `depot_prev_year` (5 depots: Jamaica depot did not exist yet, so its drivers sat at Woodside or Long Island City depot, and about 15% of the other drivers were at a different depot than today). Joins to `driver_id` in the extras file.
- `lookups/calendar.csv`: one row per pickup day in the trips file (35 days). Columns `day, weekday, day_type` (Weekday, Weekend or Holiday), `holiday` (US federal holiday on its actual date: New Year's Day 2024-01-01 and 2009-01-01, Martin Luther King Jr. Day 2024-01-15), and simulated `weather` (Clear, Cloudy, Rain, Snow) and `temp_c`. Joins to `pickup_day` in the extras file.
- `lookups/time_rules.csv`: regex rules that cut `tpep_pickup_datetime` into a `day` (YYYY-MM-DD) and an `hour` (HH:00).
- `lookups/zone_rules.csv`: regex rules that give every zone a unique, readable name (the two Corona zones and the three island zones share a name in the source, so their id is appended; `N/A` values get a label).

Rule tables share the columns `description, execution_order, source_cols, pattern, replacement, target_col, overwrite_if_populated`. Rules run in `execution_order`; `source_cols` lists the input columns (comma-separated, concatenated before matching); `replacement` uses `${n}` for capture groups.

## Dimensions

Ready-to-load dimension tables in `dimensions/`, one CSV per dimension, `<dimension>_members.csv` (UTF-8, header row): `member_id, parent_id, member_name, description`, then any member properties. Ids are unique within the dimension and start at 1. `parent_id` is the member's parent; top-level members have parent `0`, the implicit root. Parents always come before their children.

| Dimension | Levels | Members | Extra member columns |
|---|---|---|---|
| `time` | Month → Day, every pickup day | 40 (5 + 35) | |
| `hour` | Daypart → Hour: Night 00-05, Morning rush 06-09, Midday 10-15, Evening rush 16-19, Evening 20-23 | 29 (5 + 24) | `pickup_hour` (hours only) |
| `pickup_zone` | Borough → Zone | 273 (8 + 265) | `location_id, service_zone` (zones only) |
| `dropoff_zone` | Borough → Zone | 273 (8 + 265) | `location_id, service_zone` (zones only) |
| `vendor` | flat | 4 | `vendor_id` |
| `rate_code` | flat | 8: the 7 TLC codes and Not recorded | `rate_code_id` (empty for Not recorded) |
| `payment` | Group → Payment type: Collected (Credit card, Cash, Flex fare), Not collected (No charge, Dispute, Unknown payment, Voided trip) | 9 (2 + 7) | `payment_type` (payment types only) |
| `passengers` | flat | 11: 0 passengers to 9 passengers, Not recorded | `passenger_count` (empty for Not recorded) |
| `store_and_fwd` | flat | 3: Stored and forwarded, Sent live, Not recorded | `store_and_fwd_flag` (Y, N, empty) |
| `driver` | Depot → Driver (simulated) | 8,006 (6 + 8,000) | `experience_band, car_type, shift` (drivers only) |
| `depot_prev_year` | Region → Depot → Driver, the previous year's structure (simulated): Queens (Long Island City, Maspeth, Woodside), Brooklyn (Red Hook), Bronx (Hunts Point) | 8,008 (3 + 5 + 8,000) | `experience_band, car_type, shift` (drivers only) |
| `experience_band` | flat (simulated) | 4 | |
| `car_type` | Group → Type (simulated) | 10 (4 + 6) | |
| `shift` | flat (simulated) | 2: Day, Night | |
| `rating` | flat (simulated) | 6: 1 star to 5 stars, Not recorded (trip not rated) | `rating` (empty for Not recorded) |
| `weather` | flat (simulated) | 4: Clear, Cloudy, Rain, Snow | |
| `day_type` | flat | 3: Weekday, Weekend, Holiday | |
| `weekday` | flat | 7: Monday to Sunday | |
| `distance_band` | flat | 8 | |
| `duration_band` | flat | 7 | |
| `tip_band` | flat | 6 | |
| `airport` | flat | 4: JFK, LaGuardia, Newark, None | |
| `congestion_zone` | flat | 3: Yes, No, Not recorded | |
| `measures` | flat | 13: Trips, Passengers, Distance, Duration minutes, Fare, Extra, MTA tax, Tip, Tolls, Improvement surcharge, Congestion surcharge, Airport fee, Total | `data_type` (Integer or Decimal); the description names the source column |

Rides are not a dimension: each fact row is one ride, counted by the Trips measure.

How facts join to each dimension (trips file joined to the extras file on `ride_id`):

- `time`: `pickup_day` = Day member name. `hour`: `pickup_hour` = the `pickup_hour` property.
- `pickup_zone`, `dropoff_zone`: `PULocationID` / `DOLocationID` = the `location_id` property. Zone names are made unique as `lookups/zone_rules.csv` defines.
- `vendor`, `rate_code`: `VendorID` = the `vendor_id` property, `RatecodeID` = the `rate_code_id` property. `payment`, `passengers`, `store_and_fwd`, `rating`: the source column = the property of the same name. A null value maps to the member whose property is empty. `payment_type` is never null; its property is empty only on the two group members.
- `driver`, `depot_prev_year`: `driver_id` = Driver member name (the same 8,000 names in both). `experience_band`, `car_type`, `shift`: through `lookups/drivers.csv` on `driver_id`, its column = member name.
- `weather`, `day_type`, `weekday`: through `lookups/calendar.csv` on `pickup_day` = `day`, its column = member name.
- `distance_band`, `duration_band`, `tip_band`, `airport`, `congestion_zone`: the extras column = member name.
- `measures`: Trips is 1 per row; Duration minutes is `duration_min` from the extras file; every other measure is the trips column its description names.

## Rebuilding

`scripts/build_extras.py` writes `lookups/ratecodes.csv`, `lookups/drivers.csv`, `lookups/calendar.csv`, the six code-column `lookups/*_rules.csv` files (not `payment_rules.csv`, `time_rules.csv` or `zone_rules.csv`), the extras file, the two sample files and every `dimensions/*_members.csv` from the trips file and the lookups, then checks that every value the facts carry has a dimension member. It needs Python 3 with pyarrow, numpy and pandas; run `python -I nyc-taxi/scripts/build_extras.py` from the repository root. The seed is fixed (42), so every run gives byte-identical files.
