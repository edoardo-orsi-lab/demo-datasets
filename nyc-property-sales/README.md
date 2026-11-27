# NYC property sales, 2016-2025

## Source

NYC Department of Finance [Citywide Annualized Calendar Sales Update](https://data.cityofnewyork.us/City-Government/NYC-Citywide-Annualized-Calendar-Sales-Update/w2pb-icbu) (NYC Open Data dataset `w2pb-icbu`), every recorded sale from 2016-01-01 to 2025-12-31, downloaded 2026-11-04 as CSV from `https://data.cityofnewyork.us/resource/w2pb-icbu.csv?$limit=1000000&$order=:id`. Published as open data by the City of New York; see the [NYC Open Data terms of use](https://www.nyc.gov/home/terms-of-use.page).

## Sales

The source CSV (208 MB, 845,607 rows) split into one file per sale year:

| File | Rows | Size |
|---|---|---|
| `sales/nyc_property_sales_2016.csv` | 89,806 | 22 MB |
| `sales/nyc_property_sales_2017.csv` | 88,660 | 22 MB |
| `sales/nyc_property_sales_2018.csv` | 83,782 | 21 MB |
| `sales/nyc_property_sales_2019.csv` | 82,811 | 20 MB |
| `sales/nyc_property_sales_2020.csv` | 68,684 | 17 MB |
| `sales/nyc_property_sales_2021.csv` | 99,090 | 23 MB |
| `sales/nyc_property_sales_2022.csv` | 93,427 | 22 MB |
| `sales/nyc_property_sales_2023.csv` | 76,411 | 18 MB |
| `sales/nyc_property_sales_2024.csv` | 78,243 | 19 MB |
| `sales/nyc_property_sales_2025.csv` | 84,693 | 20 MB |

What we changed: nothing but the split. Every file repeats the source header, and every data line is byte-for-byte the source line (all values quoted, UTF-8, LF), in source order. The raw text quirks stay in; the lookups and rules below clean them up (double spaces in `building_class_category`, thousands commas in the square-feet columns). Appending the ten files gives back the full dataset.

Types below are as inferred from the CSV.

About 32% of rows have a `sale_price` of $0 to $100: deed transfers between related parties, not market sales.

| Column | Type |
|---|---|
| borough | int64 |
| neighborhood | string |
| building_class_category | string |
| tax_class_as_of_final_roll | string |
| block | int64 |
| lot | int64 |
| ease_ment | string |
| building_class_as_of_final | string |
| address | string |
| apartment_number | string |
| zip_code | int64 |
| residential_units | int64 |
| commercial_units | int64 |
| total_units | int64 |
| land_square_feet | string |
| gross_square_feet | string |
| year_built | int64 |
| tax_class_at_time_of_sale | int64 |
| building_class_at_time_of | string |
| sale_price | int64 |
| sale_date | string |
| latitude | double |
| longitude | double |
| community_board | int64 |
| council_district | int64 |
| bin | int64 |
| bbl | int64 |
| census_tract_2020 | int64 |
| nta | string |

`sale_date` is text such as `2019-06-21T00:00:00.000`. `bbl` (borough, block, lot) identifies a property; it is empty on 26,479 rows, so `borough`, `block` and `lot` together are the safer key.

## Lookups

All CSV, UTF-8, with a header row.

- `lookups/boroughs.csv`: borough codes. Columns `borough, borough_name`; 5 rows. Joins to `borough`.
- `lookups/neighborhoods.csv`: a unique, readable name per neighborhood. Columns `borough, neighborhood, neighborhood_name`; 264 rows. Joins to `borough` + `neighborhood`. JAMAICA BAY and SUNNYSIDE exist in two boroughs, so their names carry the borough.
- `lookups/building_classes.csv`: every raw spelling of the building class category (91) mapped to a clean category (47) and a group (9). Columns `building_class_category, building_class, class_group`. Joins to `building_class_category`.
- `lookups/tax_classes.csv`: tax class codes. Columns `tax_class_at_time_of_sale, tax_class`; 4 rows. Joins to `tax_class_at_time_of_sale`.
- `lookups/sale_rules.csv`: regex rules that cut `sale_date` into `day` (YYYY-MM-DD), `month` (YYYY-MM) and `year`; strip the thousands commas from `gross_square_feet` and `land_square_feet` into `gross_sqft` and `land_sqft`; and name a block from `borough_name` + `block` (e.g. `Brooklyn block 931`).

## Dimensions

Ready-to-load dimension tables in `dimensions/`, one CSV per dimension, `<dimension>_members.csv` (UTF-8, header row): `member_id, parent_id, member_name, description`, then any member properties. Ids are unique within the dimension and start at 1. `parent_id` is the member's parent; top-level members have parent `0`, the implicit root. Parents always come before their children.

| Dimension | Levels | Members | Extra member columns |
|---|---|---|---|
| `property` | Borough → Neighborhood → Block → Property | 390,931 (5 + 260 + 26,099 + 364,567) | `zip_code, year_built, building_class, latitude, longitude` (properties only) |
| `building_class` | Group → Category | 56 (9 + 47) | |
| `time` | Month → Day, 2016-01-01 to 2025-12-31 | 3,773 (120 + 3,653) | |
| `sale_year` | flat | 10: 2016 to 2025 | |
| `sale_type` | flat | 2: Market sale (price above $100), Transfer ($0 to $100) | |
| `tax_class` | flat | 4 | `tax_class_at_time_of_sale` (the source code) |
| `measures` | flat | 6: Sales, Sale price, Gross square feet, Land square feet, Residential units, Commercial units | `data_type` (Integer or Decimal) |

`sale_year` is a flat year dimension meant for partitioning a cube; `time` holds months and days only, so the year lives in one dimension. Facts carry both the `year` and the `day` of each sale.

Property details:

- A property's member name is its key: `bbl`, or `borough × 1,000,000,000 + block × 10,000 + lot` when `bbl` is empty (26,479 rows) or disagrees with the row's borough or block (2,005 rows, mostly `bbl` = 0). In SQL: `CASE WHEN bbl IS NOT NULL AND bbl / 1000000000 = borough AND (bbl / 10000) % 100000 = block THEN bbl ELSE borough * 1000000000 + block * 10000 + lot END`.
- The description and properties come from the property's most recent sale; the description is the address without the apartment part, in title case.
- Blocks are named `<Borough> block <n>`, neighborhoods use `neighborhood_name` from the lookup. A block sits under the neighborhood most of its sales name; 156 blocks are labelled with more than one neighborhood in the source, and 4 small neighborhoods own no block this way, so 260 of 264 appear.
- Facts join on the property key only; borough, neighborhood and block follow from the hierarchy.

Rule tables share the columns `description, execution_order, source_cols, pattern, replacement, target_col, overwrite_if_populated`. Rules run in `execution_order`; `source_cols` lists the input columns (comma-separated, concatenated before matching); `replacement` uses `${n}` for capture groups.
