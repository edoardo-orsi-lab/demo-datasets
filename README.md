# demo-datasets

Public datasets used in demos and tutorials, organised by dataset. Every file can be fetched directly from its raw URL, with no login.

Raw URL form: `https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/<path>`

## NYC taxi (`nyc-taxi/`)

Yellow taxi trips for January 2024, plus small lookup and rule tables. Details in [nyc-taxi/README.md](nyc-taxi/README.md).

- Source: [NYC Taxi & Limousine Commission (TLC) Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page).
- Terms: published by the City of New York as open data; use is subject to the [NYC Open Data terms of use](https://www.nyc.gov/home/terms-of-use.page). This repository adds a row id and derived lookup tables; it is not affiliated with or endorsed by the TLC.

| File | Raw URL |
|---|---|
| `nyc-taxi/trips/yellow_tripdata_2024-01_ride_id.parquet` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/trips/yellow_tripdata_2024-01_ride_id.parquet |
| `nyc-taxi/lookups/zones.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/zones.csv |
| `nyc-taxi/lookups/payments.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/payments.csv |
| `nyc-taxi/lookups/vendors.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/vendors.csv |
| `nyc-taxi/lookups/time_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/time_rules.csv |
| `nyc-taxi/lookups/zone_rules.csv` | https://raw.githubusercontent.com/edoardo-orsi-lab/demo-datasets/main/nyc-taxi/lookups/zone_rules.csv |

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
