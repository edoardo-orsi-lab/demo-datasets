# NYC taxi, January 2024

## Source

NYC Taxi & Limousine Commission (TLC) [Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), yellow taxi trips for January 2024 (`yellow_tripdata_2024-01.parquet`), and the TLC [taxi zone lookup](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv). Code meanings follow the TLC [yellow trip data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf). Published as open data by the City of New York; see the [NYC Open Data terms of use](https://www.nyc.gov/home/terms-of-use.page).

## Trips

`data/full/yellow_tripdata_2024_01_ride_id.parquet`: 2,964,624 rows, about 62 MB.

What we changed: added a `ride_id` column (int64), numbered 1..N in the original file order, and renamed the TLC headers to snake_case: `VendorID` is `vendor_id`, `tpep_pickup_datetime` and `tpep_dropoff_datetime` are `pickup_datetime` and `dropoff_datetime`, `trip_distance` is `distance`, `RatecodeID` is `rate_code_id`, `PULocationID` and `DOLocationID` are `pickup_location_id` and `dropoff_location_id`, `tip_amount` is `driver_tips`, `tolls_amount` is `tolls` and `Airport_fee` is `airport_fee`; the other columns keep their TLC names. Every value, type and row is unchanged.

| Column | Type |
|---|---|
| ride_id | int64 |
| vendor_id | int32 |
| pickup_datetime | timestamp[ns] |
| dropoff_datetime | timestamp[ns] |
| passenger_count | int64 |
| distance | double |
| rate_code_id | int64 |
| store_and_fwd_flag | string |
| pickup_location_id | int32 |
| dropoff_location_id | int32 |
| payment_type | int64 |
| fare_amount | double |
| extra | double |
| mta_tax | double |
| driver_tips | double |
| tolls | double |
| improvement_surcharge | double |
| total_amount | double |
| congestion_surcharge | double |
| airport_fee | double |

18 rows have a pickup outside January 2024: 2002-12-31 (2), 2009-01-01 (3), 2023-12-31 (10) and 2024-02-01 (3). They stay in; the calendar and the `time` dimension include those days so every row loads.

Dirty rows in the source, left as they are: 60,371 trips with `distance` 0 and 59 over 100 miles; 56 with the dropoff before the pickup, 814 with zero duration and 1,772 over 6 hours; 38,341 with `fare_amount` 0 or less (refunds and reversals carry negative amounts); 140,162 rows with no `passenger_count`, `rate_code_id`, `store_and_fwd_flag`, `congestion_surcharge` or `airport_fee` (all with `payment_type` 0, `missing_fields`). The bands in the extras file put these rows in an explicit `invalid` or `not_recorded` member; every dimension names its member for an empty source value `not_recorded`.

## Ride extras

`data/full/yellow_tripdata_2024_01_ride_extras.parquet`: 2,964,624 rows, about 18 MB. One row per ride, in the same order as the trips file; join on `ride_id`. Built by `scripts/build_extras.py` (see Rebuilding).

Simulated fields are synthetic: drawn at random with a fixed seed to make the demo richer. They are not TLC data and say nothing about real drivers, ratings or weather.

| Column | Type | Kind | Meaning |
|---|---|---|---|
| ride_id | int64 | source | Key to the trips file |
| driver_id | string | simulated | A driver (`d00001` to `d08000`) from `lookups/drivers.csv` whose shift covers the pickup hour; more experienced drivers get more trips |
| rating | int8, null | simulated | Passenger rating 1-5, null (not rated) on about 30% of rides; skewed high, slightly better for experienced drivers and for tips over 20%, lower for card trips with no tip |
| pickup_day | string | derived | The day of `pickup_datetime` as YYYY_MM_DD (`2024_01_01`) |
| pickup_hour | int8 | derived | Hour of `pickup_datetime`, 0-23 |
| duration_minutes | float32 | derived | `dropoff_datetime` minus `pickup_datetime` in minutes, 2 decimals; negative when the dropoff is before the pickup |
| distance_band | string | derived | From `distance`: `under_1_mile`, `1_2_miles`, `2_5_miles`, `5_10_miles`, `10_20_miles`, `over_20_miles`; `invalid` for 0 or less or over 100 miles; `not_recorded` for null |
| duration_band | string | derived | From `duration_minutes`: `under_5_min`, `5_10_min`, `10_20_min`, `20_30_min`, `30_60_min`, `over_60_min`; `invalid` when the dropoff is not after the pickup or the trip lasts over 6 hours |
| tip_band | string | derived | `driver_tips` as a share of `fare_amount`: `no_tip`, `under_10_pct` (under 10%), `10_20_pct` (10% to 20%), `over_20_pct` (over 20%); `n_a_for_cash` (`payment_type` 2, cash tips are not recorded); `invalid` for a negative tip or a tip on a fare of 0 or less |
| airport | string | derived | `jfk`, `laguardia`, `newark` or `none`: the pickup zone if it is an airport (132 JFK, 138 LaGuardia, 1 Newark), else the dropoff zone, else `rate_code_id` 2 (JFK) or 3 (Newark); an `airport_fee` on an East Elmhurst pickup (zone 70, next to LaGuardia) counts as `laguardia` |
| congestion_zone | string | derived | `yes` when `congestion_surcharge` is not 0 (negative values are reversals of a charge), `no` when 0, `not_recorded` when null |

Airport: 9,961 East Elmhurst pickups with an airport fee are set to `laguardia`; 471 other rides charged an airport fee with no airport zone or rate code (spread over many zones, pickup zone 264 Unknown the most common) stay `none`. Congestion zone: 28,825 rows have a negative surcharge and count as `yes`.

## Sample

`data/sample/` holds a small cut of both trip files for quick tests: every 300th ride (`ride_id % 300 == 1`), 9,883 rows.

- `data/sample/yellow_tripdata_2024_01_ride_id_sample.parquet`: about 270 KB.
- `data/sample/yellow_tripdata_2024_01_ride_extras_sample.parquet`: about 100 KB.

Both files have the same schema and values as the full files and the same `ride_id`s in the same order. The sample shares the lookups and dimension tables with the full data, so it loads against the same dimensions. It covers 31 days (all of January 2024, none of the 4 out-of-period days), 160 pickup zones, 210 dropoff zones and 5,650 drivers.

## Lookups

All CSV, UTF-8, with a header row. Every lookup value and rule replacement that names a dimension member is the member name, in snake_case (see Dimensions).

- `lookups/zones.csv`: TLC taxi zone lookup, unchanged apart from LF line endings and snake_case headers (`LocationID`, `Borough`, `Zone` renamed). Columns `location_id, borough, zone, service_zone`; 265 rows. Joins to `pickup_location_id` / `dropoff_location_id`.
- `lookups/zones_display.csv`: display copy of `zones.csv` for pages, written by `scripts/build_extras.py`. Same columns and 265 rows; zone names made unique (shared names get their id appended, `N/A` is `Unknown zone`) and boroughs `Unknown` -> `Not recorded`, `EWR` -> `Newark Airport`, `N/A` -> `Outside NYC`. `service_zone` unchanged.
- `lookups/payments.csv`: payment type codes. Columns `payment_type, payment` (the member name, e.g. `credit_card`); 7 rows. Joins to `payment_type`.
- `lookups/payment_rules.csv`: the same mapping as regex rules, one row per code, writing the payment member name from `payment_type` into a new `payment` column (`^1$` to `credit_card`). Columns `description, execution_order, source_cols, pattern, replacement, target_col, overwrite_if_populated`; 7 rows. For a regex find-and-replace step instead of a join.
- `lookups/vendor_rules.csv`, `rate_code_rules.csv`, `passengers_rules.csv`, `store_and_fwd_rules.csv`, `rating_rules.csv`: the same kind of regex rules for the other code columns, one anchored rule per code (`^1$`) writing the member name of the matching dimension (`^2$` to `jfk` in `rate_code_rules.csv`) into a new column named after the dimension (`vendor`, `rate_code`, `passengers`, `store_and_fwd`; `rating_name` for rating, so the rule does not overwrite its `rating` source column), with `overwrite_if_populated` false. Source columns `vendor_id`, `rate_code_id`, `passenger_count`, `store_and_fwd_flag` and `rating` (extras file). Rows: 4, 7, 10, 2 and 5. The regex leaves "" for a missing code, and a formula action after the mapping fills `not_recorded`. Generated by `scripts/build_extras.py` from the dimension tables.
- `lookups/vendors.csv`: technology vendor codes. Columns `vendor_id, vendor` (the member name, e.g. `curb_mobility`); 4 rows. `vendor_id` joins to `vendor_id` in the trips file.
- `lookups/rate_codes.csv`: rate codes from the TLC data dictionary. Columns `rate_code_id, rate_code`; 8 rows, the last with an empty `rate_code_id` labelled `not_recorded` for the 140,162 null rows. `rate_code` is the member name (`standard_rate`). `rate_code_id` joins to `rate_code_id` in the trips file.
- `lookups/drivers.csv` (simulated): 8,000 drivers. Every value is a member name. Columns `driver_id` (`d00001` to `d08000`), `depot` (6 depots named after NYC areas, e.g. `long_island_city_depot`), `experience_band` (`under_1_year`, `1_3_years`, `3_10_years`, `over_10_years`), `car_type` (`sedan`, `hybrid_sedan`, `electric_sedan`, `suv`, `minivan`, `wheelchair_accessible`), `car_group` (`standard`, `low_emission`, `large`, `accessible`), `shift` (`day` 05:00-16:59, `night` 17:00-04:59), then the previous year's structure: `region_prev_year` (`queens`, `brooklyn`, `bronx`) and `depot_prev_year` (5 depots: Jamaica depot did not exist yet, so its drivers sat at Woodside or Long Island City depot, and about 15% of the other drivers were at a different depot than today). Joins to `driver_id` in the extras file.
- `lookups/calendar.csv`: one row per pickup day in the trips file (35 days). Columns `day` (`2024_01_01`), `weekday` (`monday` to `sunday`), `day_type` (`weekday`, `weekend` or `holiday`), `holiday` (US federal holiday on its actual date, readable text: New Year's Day 2024-01-01 and 2009-01-01, Martin Luther King Jr. Day 2024-01-15), and simulated `weather` (`clear`, `cloudy`, `rain`, `snow`) and `temp_c`. `day`, `weekday`, `day_type` and `weather` are member names. Joins to `pickup_day` in the extras file.
- `lookups/time_rules.csv`: regex rules that cut `pickup_datetime` into a `day` (YYYY_MM_DD, `2024_01_01`) and an `hour` (HH_00, `07_00`), the member names of the `time` and `hour` dimensions.
- `lookups/pickup_zone_map.csv` and `lookups/dropoff_zone_map.csv`: the zone member name for every location id. Columns `pickup_location_id, pickup_zone` and `dropoff_location_id, dropoff_zone`; 265 rows each, covering every location id in the trips (264 maps to `unknown_zone`, 265 to `outside_of_nyc`). Joins to `pickup_location_id` / `dropoff_location_id`. Generated by `scripts/build_extras.py` from the dimension tables.

Rule tables share the columns `description, execution_order, source_cols, pattern, replacement, target_col, overwrite_if_populated`. Rules run in `execution_order`; `source_cols` lists the input columns (comma-separated, concatenated before matching); `replacement` uses `${n}` for capture groups.

## Dimensions

Ready-to-load dimension tables in `dimensions/`, one CSV per dimension (25 files), `<dimension>_members.csv` (UTF-8, header row): `member_id, parent_id, member_name, description`, then any member properties. Ids are unique within the dimension and start at 1. `parent_id` is the member's parent; top-level members have parent `0`, the implicit root. Parents always come before their children.

Member names are lowercase snake_case: only `a-z`, `0-9` and `_`. They come from the readable name with accents transliterated, apostrophes dropped, every run of other characters turned into one `_`, and no leading or trailing `_` (`Credit card` is `credit_card`, `00:00` is `00_00`, `2024-01-01` is `2024_01_01`). The readable form is in `description`, which says more where it can (`Fare collected from the rider` for `collected`, `Trip not rated` for the rating `not_recorded`). Member names are unique within each dimension. The levels below give the readable names.

| Dimension | Levels | Members | Extra member columns |
|---|---|---|---|
| `time` | Month → Day, every pickup day | 40 (5 + 35) | |
| `hour` | Daypart → Hour: Night 00-05, Morning rush 06-09, Midday 10-15, Evening rush 16-19, Evening 20-23 | 29 (5 + 24) | `pickup_hour` (hours only) |
| `pickup_zone` | Borough → Zone | 273 (8 + 265) | `location_id, service_zone` (zones only) |
| `dropoff_zone` | Borough → Zone | 273 (8 + 265) | `location_id, service_zone` (zones only) |
| `vendor` | flat | 5: the 4 vendors and Not recorded | `vendor_id` (empty for Not recorded) |
| `rate_code` | flat | 8: the 7 TLC codes and Not recorded | `rate_code_id` (empty for Not recorded) |
| `payment` | Group → Payment type: Collected (Credit card, Cash, Missing fields), Not collected (No charge, Dispute, Unknown payment, Voided trip); Not recorded at top level | 10 (2 + 7 + 1) | `payment_type` (payment types only) |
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
| `account` | Contribution margin → Gross margin (Net revenue (Fare revenue, Extras revenue), Driver commission), Operating costs (Fuel, Maintenance, Card fee); Collected for others → City taxes and surcharges (MTA tax, Improvement surcharge, Congestion surcharge, Airport fee), Tolls, Driver tips; Trips, Passenger count, Distance, Duration minutes at top level | 22 (7 + 15) | `source_column`: the trips or extras column the amount comes from, `calculated` for Trips and the P&L lines computed in Vortex, empty for the rollups |
| `measures` | flat | 1: value (the amount for the account member) | `data_type` (Decimal) |

Rides are not a dimension: each fact row is one ride, counted by the Trips account.

The account dimension holds the P&L under Contribution margin, the money collected for others under Collected for others, and the trip statistics at top level. In the P&L, Extras revenue is loaded from `extra`; Fare revenue (`fare_amount` × (1 + fare change)), Driver commission (50% of net revenue), Fuel, Maintenance (0.25 per mile of `distance`) and Card fee (3% of the amount charged to the card on credit-card rides: fare revenue, `extra`, `mta_tax`, `improvement_surcharge`, `congestion_surcharge`, `airport_fee`, `tolls` and `driver_tips`) are calculated in Vortex; costs are stored as negative amounts, so each rollup is a plain sum. Collected for others is a memo rollup, not part of the margin: the city taxes and surcharges, tolls and driver tips the ride collects and passes on. The raw `total_amount` column is not loaded as an account: the source's itemised charges don't add up to it on about a quarter of rows.

How facts join to each dimension (trips file joined to the extras file on `ride_id`):

- `time`: `pickup_day` = Day member name (`2024_01_01`). `hour`: `pickup_hour` = the `pickup_hour` property.
- `pickup_zone`, `dropoff_zone`: `pickup_location_id` / `dropoff_location_id` = the `location_id` property, or through `lookups/pickup_zone_map.csv` / `dropoff_zone_map.csv`, whose second column is the member name. The build script makes zone names unique: the two Corona zones and the three island zones share a name in the source, so their id is appended (`Corona (56)` is `corona_56`), the `N/A` zone is Unknown zone and the `N/A` borough Outside NYC.
- `vendor`, `rate_code`: `vendor_id` = the `vendor_id` property, `rate_code_id` = the `rate_code_id` property. `payment`, `passengers`, `store_and_fwd`, `rating`: the source column = the property of the same name. A null value maps to the member whose property is empty. `vendor_id` and `payment_type` are never null in this file; their `not_recorded` members are there for a load where they are.
- `driver`, `depot_prev_year`: `driver_id` = Driver member name (the same 8,000 names, `d00001` to `d08000`, in both). `experience_band`, `car_type`, `shift`: through `lookups/drivers.csv` on `driver_id`, its column = member name.
- `weather`, `day_type`, `weekday`: through `lookups/calendar.csv` on `pickup_day` = `day`, its column = member name.
- `distance_band`, `duration_band`, `tip_band`, `airport`, `congestion_zone`: the extras column = member name.
- `account`, `measures`: the cube load unpivots the account columns with `UnpivotDatasetBuilder`: `value_columns` = the account amount columns (the `source_column` of every loaded account: `extra, mta_tax, improvement_surcharge, congestion_surcharge, airport_fee, tolls, driver_tips, passenger_count, distance`, and `duration_minutes` from the extras file), `name_columns = ["account"]`, `value_column = "value"`. Each fact row becomes one row per account, with the source column named after its account member (all already are, except `extra`, which is renamed to `extras_revenue` before or after the unpivot), and the amount in the `value` measure. Trips is 1 per row, added as a column before the unpivot.

## Rebuilding

`scripts/build_extras.py` writes `lookups/rate_codes.csv`, `lookups/drivers.csv`, `lookups/calendar.csv`, the five code-column `lookups/*_rules.csv` files (not `payment_rules.csv` or `time_rules.csv`), `lookups/pickup_zone_map.csv` and `lookups/dropoff_zone_map.csv`, the extras file, the two sample files and every `dimensions/*_members.csv` from the trips file and the lookups, then checks that every value the facts carry has a dimension member and that every member name is unique snake_case; the `account` dimension must have exactly 22 members in the tree above and no `total` member, `total_amount` must not be loaded, and every loaded `source_column` must be a column of the trips or extras file. The readable vendor and payment names (the descriptions) live in the script, which checks that their snake_case forms match `lookups/vendors.csv` and `lookups/payments.csv`. It needs Python 3 with pyarrow, numpy and pandas; run `python -I nyc-taxi/scripts/build_extras.py` from the repository root. The seed is fixed (42), so every run gives byte-identical files.
