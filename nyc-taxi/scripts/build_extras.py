"""Build the simulated and derived extras for the NYC taxi dataset.

Reads  data/full/yellow_tripdata_2024_01_ride_id.parquet and lookups/{zones,vendors,payments}.csv.
Writes lookups/{rate_codes,drivers,calendar}.csv,
       lookups/<dimension>_rules.csv (regex rules from a fact code column to the member name, see CODE_RULES),
       lookups/{pickup,dropoff}_zone_map.csv (location id to the zone member name),
       data/full/yellow_tripdata_2024_01_ride_extras.parquet,
       data/sample/yellow_tripdata_2024_01_ride_id_sample.parquet and yellow_tripdata_2024_01_ride_extras_sample.parquet (every 300th ride),
       dimensions/<dimension>_members.csv,
then checks that every value the facts carry has a dimension member.

Member names are lowercase snake_case (a-z, 0-9 and _ only, see snake()); the readable form goes in the
description. Every lookup, rules replacement and extras label that carries a member name uses the snake_case name.

Fields marked SIMULATED are synthetic (random with a fixed seed); they are not TLC data.
Run from anywhere:  python -I nyc-taxi/scripts/build_extras.py
Needs pyarrow, numpy and pandas. Output is byte-identical on every run (seed 42).
"""

from __future__ import annotations

import csv
import datetime as dt
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
TRIPS = ROOT / "data" / "full" / "yellow_tripdata_2024_01_ride_id.parquet"
EXTRAS = ROOT / "data" / "full" / "yellow_tripdata_2024_01_ride_extras.parquet"
SAMPLE_DIR = ROOT / "data" / "sample"
TRIPS_SAMPLE = SAMPLE_DIR / "yellow_tripdata_2024_01_ride_id_sample.parquet"
EXTRAS_SAMPLE = SAMPLE_DIR / "yellow_tripdata_2024_01_ride_extras_sample.parquet"
SAMPLE_EVERY = 300  # keep ride_id % 300 == 1
LOOKUPS = ROOT / "lookups"
DIMS = ROOT / "dimensions"

# One independent random stream per simulated table, so changing one never shifts another.
# Spawned children depend only on their index, so appending a stream leaves the earlier ones unchanged.
_streams = np.random.SeedSequence(SEED).spawn(5)
RNG_DRIVERS, RNG_CALENDAR, RNG_ASSIGN, RNG_RATING, RNG_ORG_PREV_YEAR = (np.random.default_rng(s) for s in _streams)

# ---------------------------------------------------------------- code lists

RATECODES = [  # TLC yellow trip data dictionary
    (1, "Standard rate"),
    (2, "JFK"),
    (3, "Newark"),
    (4, "Nassau or Westchester"),
    (5, "Negotiated fare"),
    (6, "Group ride"),
    (99, "Unknown rate code"),
]
VENDORS = [  # readable names of lookups/vendors.csv (which holds the snake_case member names)
    (1, "Creative Mobile Technologies"),
    (2, "Curb Mobility"),
    (6, "Myle Technologies"),
    (7, "Helix"),
]
NOT_RECORDED = "Not recorded"  # the member for an empty source value, in every dimension
RATECODE_NULL = NOT_RECORDED

DEPOTS = [
    "Long Island City depot",
    "Maspeth depot",
    "Hunts Point depot",
    "Red Hook depot",
    "Woodside depot",
    "Jamaica depot",
]
DEPOT_WEIGHTS = [0.24, 0.18, 0.14, 0.12, 0.18, 0.14]

# Previous year's structure (SIMULATED): Region -> Depot. Jamaica depot did not exist yet; its drivers
# sat at Woodside or Long Island City, and about MOVED_PREV_YEAR of the other drivers were at another depot.
REGIONS_PREV_YEAR = [  # (region, depots)
    ("Queens", ["Long Island City depot", "Maspeth depot", "Woodside depot"]),
    ("Brooklyn", ["Red Hook depot"]),
    ("Bronx", ["Hunts Point depot"]),
]
DEPOTS_PREV_YEAR = [d for _, ds in REGIONS_PREV_YEAR for d in ds]
REGION_OF_PREV_YEAR = {d: r for r, ds in REGIONS_PREV_YEAR for d in ds}
JAMAICA_TO_PREV_YEAR = {"Woodside depot": 0.55, "Long Island City depot": 0.45}
MOVED_PREV_YEAR = 0.15

EXPERIENCE = ["Under 1 year", "1-3 years", "3-10 years", "Over 10 years"]
EXPERIENCE_WEIGHTS = [0.15, 0.25, 0.35, 0.25]
EXPERIENCE_TRIP_WEIGHT = [0.80, 0.95, 1.10, 1.25]  # more experienced drivers get more trips
EXPERIENCE_RATING_BONUS = [-0.25, -0.05, 0.05, 0.15]

CAR_TYPES = [  # (type, group, share)
    ("Sedan", "Standard", 0.22),
    ("Hybrid sedan", "Low emission", 0.40),
    ("Electric sedan", "Low emission", 0.10),
    ("SUV", "Large", 0.15),
    ("Minivan", "Large", 0.07),
    ("Wheelchair accessible", "Accessible", 0.06),
]
CAR_GROUPS = ["Standard", "Low emission", "Large", "Accessible"]

PAYMENT_GROUPS = [  # (group, description, payment names from lookups/payments.csv)
    ("Collected", "Fare collected from the rider", ["Credit card", "Cash", "Missing fields"]),
    ("Not collected", "No fare collected from the rider", ["No charge", "Dispute", "Unknown payment", "Voided trip"]),
]
PAYMENT_DESCRIPTIONS = {"Missing fields": "Missing fields (code 0)"}  # where the description is more than the readable name

SHIFTS = [("Day", "05:00-16:59"), ("Night", "17:00-04:59")]
SHIFT_WEIGHTS = [0.55, 0.45]
N_DRIVERS = 8000

DAYPARTS = [  # (name, first hour, last hour)
    ("Night", 0, 5),
    ("Morning rush", 6, 9),
    ("Midday", 10, 15),
    ("Evening rush", 16, 19),
    ("Evening", 20, 23),
]

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_TYPES = ["Weekday", "Weekend", "Holiday"]
WEATHER = ["Clear", "Cloudy", "Rain", "Snow"]
# Rough NYC monthly mean temperature in deg C, for the simulated weather.
MONTH_MEAN_C = {1: 0.5, 2: 1.5, 3: 5.5, 4: 11.5, 5: 17.0, 6: 22.0, 7: 25.0, 8: 24.5, 9: 20.5, 10: 14.5, 11: 8.5, 12: 3.0}

DISTANCE_BANDS = ["Under 1 mile", "1-2 miles", "2-5 miles", "5-10 miles", "10-20 miles", "Over 20 miles", "Invalid", NOT_RECORDED]
DISTANCE_EDGES = [1, 2, 5, 10, 20]
MAX_DISTANCE = 100.0  # miles; longer trips are recording errors
DURATION_BANDS = ["Under 5 min", "5-10 min", "10-20 min", "20-30 min", "30-60 min", "Over 60 min", "Invalid"]
DURATION_EDGES = [5, 10, 20, 30, 60]
MAX_DURATION = 360.0  # minutes; longer trips are meters left running
TIP_BANDS = ["No tip", "Under 10 pct", "10-20 pct", "Over 20 pct", "n/a for cash", "Invalid"]
AIRPORTS = ["JFK", "LaGuardia", "Newark", "None"]
AIRPORT_ZONES = {132: "JFK", 138: "LaGuardia", 1: "Newark"}
EAST_ELMHURST = 70
YES_NO = ["Yes", "No", NOT_RECORDED]
RATING_NAMES = ["1 star", "2 stars", "3 stars", "4 stars", "5 stars", NOT_RECORDED]

MEASURES = [  # (name, description, data_type); the amounts are members of the account dimension
    ("value", "Amount for the account member", "Decimal"),
]

CALCULATED = "calculated"  # source_column of an account computed later in Vortex, not loaded from a column
ACCOUNTS = [  # (member name, parent name or None, description, source_column: a trips/extras column, CALCULATED, or None for a rollup)
    ("contribution_margin", None, "Contribution margin in US dollars: gross margin plus operating costs (rollup)", None),
    ("gross_margin", "contribution_margin", "Gross margin in US dollars: net revenue plus driver commission (rollup)", None),
    ("net_revenue", "gross_margin", "Net revenue in US dollars: fare revenue plus extras revenue (rollup)", None),
    ("fare_revenue", "net_revenue", "Fare revenue in US dollars: fare_amount times (1 + fare change), calculated in Vortex", CALCULATED),
    ("extras_revenue", "net_revenue", "Rush hour and overnight extras in US dollars, from extra", "extra"),
    ("driver_commission", "gross_margin", "Driver commission in US dollars, 50% of net revenue, stored as a negative amount, calculated in Vortex", CALCULATED),
    ("operating_costs", "contribution_margin", "Operating costs in US dollars: fuel, maintenance and card fee (rollup)", None),
    ("fuel", "operating_costs", "Fuel cost in US dollars, stored as a negative amount, calculated in Vortex", CALCULATED),
    ("maintenance", "operating_costs", "Maintenance cost in US dollars, 0.25 per mile of distance, stored as a negative amount, calculated in Vortex", CALCULATED),
    ("card_fee", "operating_costs", "Card processing fee in US dollars, 3% of the amount charged to the card on credit-card rides "
     "(fare revenue, extra, MTA tax, improvement, congestion and airport charges, tolls and tip), stored as a negative amount, calculated in Vortex", CALCULATED),
    ("collected_for_others", None, "Money collected for the city, toll authorities and drivers in US dollars, not part of the margin (memo rollup)", None),
    ("city_taxes_and_surcharges", "collected_for_others", "City taxes and surcharges in US dollars: MTA tax, improvement surcharge, congestion surcharge and airport fee (rollup)", None),
    ("mta_tax", "city_taxes_and_surcharges", "MTA tax in US dollars, from mta_tax", "mta_tax"),
    ("improvement_surcharge", "city_taxes_and_surcharges", "Improvement surcharge in US dollars, from improvement_surcharge", "improvement_surcharge"),
    ("congestion_surcharge", "city_taxes_and_surcharges", "Congestion surcharge in US dollars, from congestion_surcharge", "congestion_surcharge"),
    ("airport_fee", "city_taxes_and_surcharges", "LaGuardia and JFK pickup fee in US dollars, from airport_fee", "airport_fee"),
    ("tolls", "collected_for_others", "Tolls in US dollars, from tolls", "tolls"),
    ("driver_tips", "collected_for_others", "Tips in US dollars, passed on to the driver (card tips only), from driver_tips", "driver_tips"),
    ("trips", None, "Number of trips, 1 per row (no source column; set at load)", CALCULATED),
    ("passenger_count", None, "Passengers, from passenger_count", "passenger_count"),
    ("distance", None, "Trip distance in miles, from distance", "distance"),
    ("duration_minutes", None, "Trip duration in minutes, from duration_minutes (extras file)", "duration_minutes"),
]
N_ACCOUNTS = 22
ACCOUNT_TREE = {  # rollup -> its children, in order; every other member is a top-level leaf
    None: ["contribution_margin", "collected_for_others", "trips", "passenger_count", "distance", "duration_minutes"],
    "contribution_margin": ["gross_margin", "operating_costs"],
    "gross_margin": ["net_revenue", "driver_commission"],
    "net_revenue": ["fare_revenue", "extras_revenue"],
    "operating_costs": ["fuel", "maintenance", "card_fee"],
    "collected_for_others": ["city_taxes_and_surcharges", "tolls", "driver_tips"],
    "city_taxes_and_surcharges": ["mta_tax", "improvement_surcharge", "congestion_surcharge", "airport_fee"],
}


# ---------------------------------------------------------------- helpers

MEMBER_NAME = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")


def snake(label: str) -> str:
    """Member name for a readable label: accents transliterated, apostrophes dropped, lowercase,
    every run of other characters one _, no leading or trailing _.  "JFK Airport" -> jfk_airport, "00:00" -> 00_00."""
    s = unicodedata.normalize("NFKD", str(label)).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", "_", s.replace("'", "").lower()).strip("_")
    assert s, f"no member name for {label!r}"
    return s


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow(["" if v is None else v for v in r])


class Members:
    """Rows of one <dimension>_members.csv: ids from 1, parents before children."""

    def __init__(self, props: list[str] | None = None):
        self.props = props or []
        self.rows: list[list] = []

    def add(self, label: str, description: str | None = None, parent: int = 0, **props) -> int:
        """Member named snake(label); the description defaults to the readable label."""
        mid = len(self.rows) + 1
        self.rows.append([mid, parent, snake(label), label if description is None else description] + [props.get(p) for p in self.props])
        return mid

    def names(self) -> set[str]:
        return {r[2] for r in self.rows}

    def prop(self, p: str) -> set:
        i = 4 + self.props.index(p)
        return {r[i] for r in self.rows if r[i] is not None}

    def write(self, dimension: str) -> None:
        names = [r[2] for r in self.rows]
        assert len(names) == len(set(names)), f"{dimension}: duplicate member names"
        bad = [x for x in names if not MEMBER_NAME.match(x)]
        assert not bad, f"{dimension}: member names not snake_case: {bad[:10]}"
        write_csv(DIMS / f"{dimension}_members.csv", ["member_id", "parent_id", "member_name", "description"] + self.props, self.rows)


RULES_HEADER = ["description", "execution_order", "source_cols", "pattern", "replacement", "target_col", "overwrite_if_populated"]
CODE_RULES = [  # (dimension, rules file, fact code column as landed, member property holding the code, label in the rule description)
    ("vendor", "vendor_rules.csv", "vendor_id", "vendor_id", "Vendor code"),
    ("rate_code", "rate_code_rules.csv", "rate_code_id", "rate_code_id", "Rate code"),
    ("passengers", "passengers_rules.csv", "passenger_count", "passenger_count", "Passenger count"),
    ("store_and_fwd", "store_and_fwd_rules.csv", "store_and_fwd_flag", "store_and_fwd_flag", "Store and forward flag"),
    ("rating", "rating_rules.csv", "rating", "rating", "Rating"),
]


def write_code_rules(dimension: str, members: Members, column: str, prop: str, label: str, file: str) -> int:
    """One anchored rule per code (the member's property). The regex leaves "" for a missing code (it never
    matches a null); a formula action after the mapping fills the not_recorded member.
    `column` is the fact column the rule reads; `prop` is the member property that holds its code.
    The rule writes a new column named after the dimension, or `<dimension>_name` when that name is the
    source column itself (rating), so the rule never overwrites the code it reads."""
    i = 4 + members.props.index(prop)
    target = f"{dimension}_name" if dimension == column else dimension
    rows = []
    for r in members.rows:
        if r[i] is not None:
            rows.append([f"{label} {r[i]} to {r[2]}", len(rows) + 1, column, f"^{re.escape(str(r[i]))}$", r[2], target, "false"])
    write_csv(LOOKUPS / file, RULES_HEADER, rows)
    return len(rows)


def flat(names: list[str], descriptions: list[str] | None = None, **props) -> Members:
    m = Members(list(props))
    for i, n in enumerate(names):
        m.add(n, descriptions[i] if descriptions else n, **{k: v[i] for k, v in props.items()})
    return m


def python_replacement(replacement: str) -> str:
    """A rules-file replacement with ${n} backreferences in Python's \\g<n> form, so a digit after ${n} stays a digit."""
    return re.sub(r"\$\{(\d+)\}", r"\\g<\1>", replacement)


def apply_time_rules(pickup: pa.ChunkedArray) -> dict[str, set[str]]:
    """Distinct values lookups/time_rules.csv writes from pickup_datetime, per target column.
    The rules read only the date and hour, so the distinct pickup hours give the same values as every row."""
    rules = pd.read_csv(LOOKUPS / "time_rules.csv", dtype=str, keep_default_na=False)
    hours = pd.Series(pd.unique(pd.Series(pickup.to_numpy()).dt.floor("h"))).dt.strftime("%Y-%m-%d %H:%M:%S")
    out: dict[str, set[str]] = {}
    for _, r in rules.sort_values("execution_order", key=lambda s: s.astype(int)).iterrows():
        assert r["source_cols"].strip() == "pickup_datetime", f"time_rules.csv: unexpected source {r['source_cols']!r}"
        pattern = re.compile(r["pattern"])
        repl = python_replacement(r["replacement"])
        out.setdefault(r["target_col"], set()).update(pattern.sub(repl, s) if pattern.search(s) else "" for s in hours)
    return out


ZONE_SHARED_NAME_IDS = {56, 57, 103, 104, 105}  # the two Corona zones and the three island zones share a name in the source


def unique_zone_names(zones: pd.DataFrame) -> pd.DataFrame:
    """Readable, unique zone and borough names: the zones that share a name get their id appended
    ("Corona (56)"), the N/A zone is "Unknown zone" and the N/A borough "Outside NYC"."""
    out = zones.copy()
    out["borough"] = out["borough"].replace("N/A", "Outside NYC")
    out["zone"] = [f"{z} ({i})" if i in ZONE_SHARED_NAME_IDS else ("Unknown zone" if z == "N/A" else z)
                   for i, z in zip(out["location_id"], out["zone"])]
    assert out["zone"].is_unique, "zone names must be unique"
    return out


ZONE_DISPLAY_BOROUGHS = {"Unknown": "Not recorded", "EWR": "Newark Airport"}


def zones_display(unique_zones: pd.DataFrame) -> pd.DataFrame:
    """The output of unique_zone_names with display borough names, for zones_display.csv only."""
    out = unique_zones.copy()
    out["borough"] = out["borough"].replace(ZONE_DISPLAY_BOROUGHS)
    out = out.sort_values("location_id").reset_index(drop=True)
    assert out["location_id"].is_unique, "location_id must be unique"
    return out


def nth_weekday(year: int, month: int, weekday: int, n: int) -> dt.date:
    d = dt.date(year, month, 1)
    d += dt.timedelta(days=(weekday - d.weekday()) % 7)
    if n > 0:
        return d + dt.timedelta(weeks=n - 1)
    last = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    return last - dt.timedelta(days=(last.weekday() - weekday) % 7)


def us_federal_holidays(year: int) -> dict[dt.date, str]:
    """US federal holidays on their actual dates (no observed-day shifts)."""
    h = {
        dt.date(year, 1, 1): "New Year's Day",
        nth_weekday(year, 2, 0, 3): "Washington's Birthday",
        nth_weekday(year, 5, 0, -1): "Memorial Day",
        dt.date(year, 7, 4): "Independence Day",
        nth_weekday(year, 9, 0, 1): "Labor Day",
        nth_weekday(year, 10, 0, 2): "Columbus Day",
        dt.date(year, 11, 11): "Veterans Day",
        nth_weekday(year, 11, 3, 4): "Thanksgiving Day",
        dt.date(year, 12, 25): "Christmas Day",
    }
    if year >= 1986:
        h[nth_weekday(year, 1, 0, 3)] = "Martin Luther King Jr. Day"
    if year >= 2021:
        h[dt.date(year, 6, 19)] = "Juneteenth"
    return h


def band(values: np.ndarray, edges: list[float], labels: list[str]) -> np.ndarray:
    """Index into labels for each value (values assumed valid)."""
    return np.searchsorted(np.asarray(edges, dtype=float), values, side="right")


def text_array(codes: np.ndarray, labels: list[str]) -> pa.StringArray:
    """labels[code] for each row as a plain string column, never an Arrow dictionary:
    the Vortex mapping can't read dictionary columns ("... is a DataWrapperColumn, which is not supported")."""
    return pa.array(labels, pa.string()).take(pa.array(codes))


# ---------------------------------------------------------------- build

def main() -> int:
    # --- source
    trips = pq.read_table(TRIPS)
    n = trips.num_rows
    col = lambda c: trips.column(c).to_numpy(zero_copy_only=False)  # noqa: E731
    ride_id = col("ride_id")
    pickup = trips.column("pickup_datetime").to_numpy().astype("datetime64[ns]")
    dropoff = trips.column("dropoff_datetime").to_numpy().astype("datetime64[ns]")
    distance = trips.column("distance").to_pandas().to_numpy(dtype=float, na_value=np.nan)
    fare = trips.column("fare_amount").to_pandas().to_numpy(dtype=float, na_value=np.nan)
    tip = trips.column("driver_tips").to_pandas().to_numpy(dtype=float, na_value=np.nan)
    congestion = trips.column("congestion_surcharge").to_pandas().to_numpy(dtype=float, na_value=np.nan)
    airport_fee = trips.column("airport_fee").to_pandas().to_numpy(dtype=float, na_value=np.nan)
    payment = trips.column("payment_type").to_pandas().to_numpy(dtype=float, na_value=np.nan)
    ratecode = trips.column("rate_code_id").to_pandas().to_numpy(dtype=float, na_value=np.nan)
    pu = col("pickup_location_id").astype(np.int32)
    do = col("dropoff_location_id").astype(np.int32)

    zones = pd.read_csv(LOOKUPS / "zones.csv", dtype={"location_id": int}, keep_default_na=False)
    zones = unique_zone_names(zones)
    vendors = pd.read_csv(LOOKUPS / "vendors.csv")
    payments = pd.read_csv(LOOKUPS / "payments.csv")

    report: list[str] = []

    # --- zones_display.csv: zones.csv with display names for pages (the dimensions keep `zones` as is)
    write_csv(LOOKUPS / "zones_display.csv", ["location_id", "borough", "zone", "service_zone"],
              zones_display(zones)[["location_id", "borough", "zone", "service_zone"]].values.tolist())

    # --- rate_codes.csv
    write_csv(LOOKUPS / "rate_codes.csv", ["rate_code_id", "rate_code"], [[c, snake(l)] for c, l in RATECODES] + [[None, snake(RATECODE_NULL)]])

    # --- drivers.csv (SIMULATED)
    d_depot = RNG_DRIVERS.choice(len(DEPOTS), N_DRIVERS, p=DEPOT_WEIGHTS)
    d_exp = RNG_DRIVERS.choice(len(EXPERIENCE), N_DRIVERS, p=EXPERIENCE_WEIGHTS)
    d_car = RNG_DRIVERS.choice(len(CAR_TYPES), N_DRIVERS, p=[c[2] for c in CAR_TYPES])
    d_shift = RNG_DRIVERS.choice(len(SHIFTS), N_DRIVERS, p=SHIFT_WEIGHTS)
    driver_ids = [f"d{i:05d}" for i in range(1, N_DRIVERS + 1)]

    # previous year's depot (SIMULATED), from its own stream so the columns above never shift
    weight_prev_year = {d: DEPOT_WEIGHTS[DEPOTS.index(d)] for d in DEPOTS_PREV_YEAR}
    jamaica_pick = RNG_ORG_PREV_YEAR.choice(list(JAMAICA_TO_PREV_YEAR), N_DRIVERS, p=list(JAMAICA_TO_PREV_YEAR.values()))
    moved_draw = RNG_ORG_PREV_YEAR.random(N_DRIVERS)
    other_draw = RNG_ORG_PREV_YEAR.random(N_DRIVERS)
    d_depot_prev_year = []
    for i in range(N_DRIVERS):
        now = DEPOTS[d_depot[i]]
        if now not in weight_prev_year:  # Jamaica depot
            d_depot_prev_year.append(str(jamaica_pick[i]))
        elif moved_draw[i] < MOVED_PREV_YEAR:
            others = [d for d in DEPOTS_PREV_YEAR if d != now]
            cum = np.cumsum([weight_prev_year[d] for d in others])
            d_depot_prev_year.append(others[min(int(np.searchsorted(cum / cum[-1], other_draw[i], side="right")), len(others) - 1)])
        else:
            d_depot_prev_year.append(now)

    write_csv(
        LOOKUPS / "drivers.csv",
        ["driver_id", "depot", "experience_band", "car_type", "car_group", "shift", "region_prev_year", "depot_prev_year"],
        [[driver_ids[i]] + [snake(x) for x in (DEPOTS[d_depot[i]], EXPERIENCE[d_exp[i]], CAR_TYPES[d_car[i]][0], CAR_TYPES[d_car[i]][1],
                                               SHIFTS[d_shift[i]][0], REGION_OF_PREV_YEAR[d_depot_prev_year[i]], d_depot_prev_year[i])]
         for i in range(N_DRIVERS)],
    )

    # --- derived time fields
    day_ns = pickup.astype("datetime64[D]")
    pickup_hour = ((pickup - day_ns).astype("timedelta64[h]").astype(np.int64)).astype(np.int8)
    days, day_code = np.unique(day_ns, return_inverse=True)
    day_strings = [str(d) for d in days]
    duration = (dropoff - pickup).astype("timedelta64[ms]").astype(np.int64) / 60000.0
    duration_min = np.round(duration, 2).astype(np.float32)
    out_of_period = (day_ns < np.datetime64("2024-01-01")) | (day_ns >= np.datetime64("2024-02-01"))
    report.append(f"rows outside January 2024: {int(out_of_period.sum())} on {len(set(day_ns[out_of_period].tolist()))} days: "
                  + ", ".join(f"{d} ({int((day_ns == np.datetime64(d)).sum())})" for d in sorted({str(x) for x in day_ns[out_of_period]})))

    # --- calendar.csv (weather and temp_c SIMULATED)
    cal_rows = []
    holidays: dict[dt.date, str] = {}
    for y in sorted({int(s[:4]) for s in day_strings}):
        holidays.update(us_federal_holidays(y))
    prev_anom = 0.0
    for s in day_strings:
        d = dt.date.fromisoformat(s)
        hol = holidays.get(d)
        dtype = "Holiday" if hol else ("Weekend" if d.weekday() >= 5 else "Weekday")
        prev_anom = 0.6 * prev_anom + RNG_CALENDAR.normal(0, 3.0)
        temp = round(MONTH_MEAN_C[d.month] + prev_anom, 1)
        u = RNG_CALENDAR.random()
        if u < 0.28:
            weather = "Snow" if temp <= 1.0 else "Rain"
        elif u < 0.60:
            weather = "Cloudy"
        else:
            weather = "Clear"
        cal_rows.append([snake(s), snake(WEEKDAYS[d.weekday()]), snake(dtype), hol, snake(weather), f"{temp:.1f}"])
    write_csv(LOOKUPS / "calendar.csv", ["day", "weekday", "day_type", "holiday", "weather", "temp_c"], cal_rows)

    # --- driver assignment (SIMULATED): a driver whose shift covers the pickup hour
    ride_shift = np.where((pickup_hour >= 5) & (pickup_hour <= 16), 0, 1)
    driver_code = np.empty(n, dtype=np.int32)
    trip_weight = np.asarray(EXPERIENCE_TRIP_WEIGHT)[d_exp]
    for s in range(len(SHIFTS)):
        pool = np.flatnonzero(d_shift == s)
        cum = np.cumsum(trip_weight[pool])
        cum /= cum[-1]
        rows = np.flatnonzero(ride_shift == s)
        pick = np.minimum(np.searchsorted(cum, RNG_ASSIGN.random(rows.size), side="right"), pool.size - 1)
        driver_code[rows] = pool[pick]

    # --- tip band (DERIVED)
    tip_code = np.full(n, TIP_BANDS.index("Invalid"), dtype=np.int8)
    with np.errstate(divide="ignore", invalid="ignore"):
        pct = tip / fare
    cash = payment == 2
    valid_tip = ~cash & ~np.isnan(tip) & (tip >= 0)
    tip_code[valid_tip & (tip == 0)] = TIP_BANDS.index("No tip")
    pos = valid_tip & (tip > 0) & (fare > 0)
    tip_code[pos & (pct < 0.10)] = TIP_BANDS.index("Under 10 pct")
    tip_code[pos & (pct >= 0.10) & (pct <= 0.20)] = TIP_BANDS.index("10-20 pct")
    tip_code[pos & (pct > 0.20)] = TIP_BANDS.index("Over 20 pct")
    tip_code[cash] = TIP_BANDS.index("n/a for cash")

    # --- rating (SIMULATED): about 30% not rated, skewed high
    rated = RNG_RATING.random(n) >= 0.30
    latent = 4.35 + np.asarray(EXPERIENCE_RATING_BONUS)[d_exp[driver_code]] + RNG_RATING.normal(0, 0.9, n)
    latent += np.where(tip_code == TIP_BANDS.index("Over 20 pct"), 0.30, 0.0)
    latent += np.where(tip_code == TIP_BANDS.index("No tip"), -0.35, 0.0)
    latent -= np.where(RNG_RATING.random(n) < 0.03, 2.5, 0.0)  # the occasional bad trip
    rating_val = np.clip(np.rint(latent), 1, 5).astype(np.int8)
    rating = pa.array(rating_val, mask=~rated)

    # --- distance and duration bands (DERIVED)
    dist_code = band(np.nan_to_num(distance), DISTANCE_EDGES, DISTANCE_BANDS).astype(np.int8)
    dist_code[(distance <= 0) | (distance > MAX_DISTANCE)] = DISTANCE_BANDS.index("Invalid")
    dist_code[np.isnan(distance)] = DISTANCE_BANDS.index(NOT_RECORDED)
    dur_code = band(duration, DURATION_EDGES, DURATION_BANDS).astype(np.int8)
    dur_code[(duration <= 0) | (duration > MAX_DURATION)] = DURATION_BANDS.index("Invalid")

    # --- airport (DERIVED): pickup zone, else dropoff zone, else rate code
    airport_code = np.full(n, AIRPORTS.index("None"), dtype=np.int8)
    rc_airport = {2: "JFK", 3: "Newark"}
    for rc, name in rc_airport.items():
        airport_code[ratecode == rc] = AIRPORTS.index(name)
    for loc, name in AIRPORT_ZONES.items():
        airport_code[do == loc] = AIRPORTS.index(name)
    for loc, name in AIRPORT_ZONES.items():
        airport_code[pu == loc] = AIRPORTS.index(name)
    # The airport fee applies to LaGuardia and JFK pickups; East Elmhurst (zone 70) borders LaGuardia,
    # and most fee-charged pickups with no airport zone are recorded there.
    has_fee = ~np.isnan(airport_fee) & (airport_fee != 0)
    lga_by_fee = has_fee & (airport_code == AIRPORTS.index("None")) & (pu == EAST_ELMHURST)
    airport_code[lga_by_fee] = AIRPORTS.index("LaGuardia")
    fee_no_zone = has_fee & (airport_code == AIRPORTS.index("None"))
    report.append(f"airport_fee charged on an East Elmhurst pickup (set to LaGuardia): {int(lga_by_fee.sum())}")
    report.append(f"airport_fee charged with no airport zone or rate code (left as None): {int(fee_no_zone.sum())}")

    # --- congestion zone (DERIVED): a surcharge was charged or reversed
    cong_code = np.where(np.isnan(congestion), 2, np.where(congestion != 0, 0, 1)).astype(np.int8)
    report.append(f"congestion_surcharge < 0 (reversals, counted as Yes): {int((congestion < 0).sum())}")

    # --- extras parquet (text columns are plain strings: the Vortex mapping can't read dictionary columns)
    extras = pa.table({
        "ride_id": pa.array(ride_id, pa.int64()),
        "driver_id": text_array(driver_code, driver_ids),
        "rating": rating,
        "pickup_day": text_array(day_code, [snake(d) for d in day_strings]),
        "pickup_hour": pa.array(pickup_hour, pa.int8()),
        "duration_minutes": pa.array(duration_min, pa.float32()),
        "distance_band": text_array(dist_code, [snake(x) for x in DISTANCE_BANDS]),
        "duration_band": text_array(dur_code, [snake(x) for x in DURATION_BANDS]),
        "tip_band": text_array(tip_code, [snake(x) for x in TIP_BANDS]),
        "airport": text_array(airport_code, [snake(x) for x in AIRPORTS]),
        "congestion_zone": text_array(cong_code, [snake(x) for x in YES_NO]),
    })
    pq.write_table(extras, EXTRAS, compression="zstd", compression_level=9, use_dictionary=True, write_statistics=True)

    # --- dirty-row counts (reported, never fixed)
    report.append(f"distance null {int(np.isnan(distance).sum())}, zero {int((distance == 0).sum())}, negative {int((distance < 0).sum())}, over {MAX_DISTANCE:.0f} miles {int((distance > MAX_DISTANCE).sum())}")
    report.append(f"duration negative (dropoff before pickup) {int((duration < 0).sum())}, zero {int((duration == 0).sum())}, over {MAX_DURATION:.0f} min {int((duration > MAX_DURATION).sum())}")
    report.append(f"tip band Invalid (negative tip, or tip with fare <= 0) {int((tip_code == TIP_BANDS.index('Invalid')).sum())}; fare_amount <= 0 {int((fare <= 0).sum())}")
    report.append(f"rated {int(rated.sum())} ({rated.mean():.1%}), not rated {int((~rated).sum())}")

    # --- dimensions
    dims: dict[str, Members] = {}

    m = Members()
    months = {}
    for s in day_strings:
        mon = s[:7]
        if mon not in months:
            months[mon] = m.add(mon, dt.date.fromisoformat(s).strftime("%b %Y"))
        d = dt.date.fromisoformat(s)
        m.add(s, f"{d.day} {d.strftime('%b %Y')}", months[mon])
    dims["time"] = m

    m = Members(["pickup_hour"])
    for name, a, b in DAYPARTS:
        p = m.add(name, f"{name}, {a:02d}:00-{b:02d}:59")
        for h in range(a, b + 1):
            m.add(f"{h:02d}:00", f"{h:02d}:00-{h:02d}:59", p, pickup_hour=h)
    dims["hour"] = m

    for dim in ("pickup_zone", "dropoff_zone"):
        m = Members(["location_id", "service_zone"])
        boroughs = {}
        for b in zones["borough"].drop_duplicates():
            boroughs[b] = m.add(b, b)
        for _, z in zones.iterrows():
            m.add(z["zone"], f"{z['zone']}, {z['borough']}", boroughs[z["borough"]], location_id=int(z["location_id"]), service_zone=z["service_zone"])
        dims[dim] = m
        # the zone map: one row per location id, the leaf member that carries it
        write_csv(LOOKUPS / f"{dim}_map.csv", [f"{dim.split('_')[0]}_location_id", dim],
                  [[r[4], r[2]] for r in m.rows if r[4] is not None])

    assert dict(zip(vendors["vendor_id"], vendors["vendor"])) == {c: snake(v) for c, v in VENDORS}, "VENDORS must match lookups/vendors.csv"
    dims["vendor"] = flat([v for _, v in VENDORS] + [NOT_RECORDED], vendor_id=[c for c, _ in VENDORS] + [None])
    dims["rate_code"] = flat([l for _, l in RATECODES] + [RATECODE_NULL], rate_code_id=[c for c, _ in RATECODES] + [None])
    code = dict(zip(payments["payment"], payments["payment_type"]))
    assert sorted(code) == sorted(snake(x) for _, _, xs in PAYMENT_GROUPS for x in xs), "payment groups must cover lookups/payments.csv exactly"
    m = Members(["payment_type"])
    for g, gdesc, leaves in PAYMENT_GROUPS:
        p = m.add(g, gdesc)
        for leaf in leaves:
            m.add(leaf, PAYMENT_DESCRIPTIONS.get(leaf), parent=p, payment_type=int(code[snake(leaf)]))
    m.add(NOT_RECORDED)
    dims["payment"] = m
    pnames = ["0 passengers", "1 passenger"] + [f"{i} passengers" for i in range(2, 10)] + [NOT_RECORDED]
    dims["passengers"] = flat(pnames, pnames[:-1] + ["Passenger count not recorded"], passenger_count=list(range(10)) + [None])
    dims["store_and_fwd"] = flat(["Stored and forwarded", "Sent live", NOT_RECORDED],
                                 ["Trip held in vehicle memory, sent later (Y)", "Trip sent live (N)", "Flag not recorded"],
                                 store_and_fwd_flag=["Y", "N", None])

    m = Members(["experience_band", "car_type", "shift"])
    depot_ids = {dname: m.add(dname, f"{dname} (simulated)") for dname in DEPOTS}
    for i in range(N_DRIVERS):
        car, shift = CAR_TYPES[d_car[i]][0], SHIFTS[d_shift[i]][0]
        m.add(driver_ids[i], f"{car}, {shift.lower()} shift, {EXPERIENCE[d_exp[i]].lower()}", depot_ids[DEPOTS[d_depot[i]]],
              experience_band=snake(EXPERIENCE[d_exp[i]]), car_type=snake(car), shift=snake(shift))
    dims["driver"] = m

    m = Members(["experience_band", "car_type", "shift"])
    depot_ids_prev_year = {}
    for region, depots in REGIONS_PREV_YEAR:
        rid = m.add(region, f"{region} region, previous year's structure (simulated)")
        for dname in depots:
            depot_ids_prev_year[dname] = m.add(dname, f"{dname}, previous year's structure (simulated)", rid)
    for i in range(N_DRIVERS):
        car, shift = CAR_TYPES[d_car[i]][0], SHIFTS[d_shift[i]][0]
        m.add(driver_ids[i], f"{car}, {shift.lower()} shift, {EXPERIENCE[d_exp[i]].lower()}", depot_ids_prev_year[d_depot_prev_year[i]],
              experience_band=snake(EXPERIENCE[d_exp[i]]), car_type=snake(car), shift=snake(shift))
    dims["depot_prev_year"] = m

    dims["experience_band"] = flat(EXPERIENCE, [f"{e} driving a taxi" for e in EXPERIENCE])
    m = Members()
    for g in CAR_GROUPS:
        p = m.add(g, g)
        for t, grp, _ in CAR_TYPES:
            if grp == g:
                m.add(t, parent=p)
    dims["car_type"] = m
    dims["shift"] = flat([s for s, _ in SHIFTS], [f"{s} shift, {h}" for s, h in SHIFTS])
    dims["rating"] = flat(RATING_NAMES, RATING_NAMES[:-1] + ["Trip not rated"], rating=[1, 2, 3, 4, 5, None])
    dims["weather"] = flat(WEATHER)
    dims["day_type"] = flat(DAY_TYPES, ["Monday to Friday, not a holiday", "Saturday or Sunday, not a holiday", "US federal holiday"])
    dims["weekday"] = flat(WEEKDAYS)
    dims["distance_band"] = flat(DISTANCE_BANDS, DISTANCE_BANDS[:-2] + [f"Zero, negative or over {MAX_DISTANCE:.0f} miles", "Distance not recorded"])
    dims["duration_band"] = flat(DURATION_BANDS, DURATION_BANDS[:-1] + [f"Dropoff not after pickup, or over {MAX_DURATION:.0f} minutes"])
    dims["tip_band"] = flat(TIP_BANDS, ["Card trip, no tip", "Tip under 10% of fare", "Tip 10% to 20% of fare", "Tip over 20% of fare",
                                        "Cash trip, tip not recorded", "Negative tip, or a tip on a zero or negative fare"])
    dims["airport"] = flat(AIRPORTS, ["JFK Airport pickup or dropoff, or JFK rate", "LaGuardia Airport pickup or dropoff, or airport fee on an East Elmhurst pickup",
                                      "Newark Airport pickup or dropoff, or Newark rate", "No airport"])
    dims["congestion_zone"] = flat(YES_NO, ["Congestion surcharge charged (or reversed)", "No congestion surcharge", "Surcharge not recorded"])
    m = Members(["source_column"])
    account_ids: dict[str, int] = {}
    for name, parent, desc, source in ACCOUNTS:
        assert snake(name) == name, f"account: {name!r} is not its own snake_case name"
        assert parent is None or parent in account_ids, f"account: parent {parent!r} must come before {name!r}"
        account_ids[name] = m.add(name, desc, account_ids[parent] if parent else 0, source_column=source)
    assert len(m.rows) == N_ACCOUNTS and len(m.names()) == N_ACCOUNTS, f"account: expected {N_ACCOUNTS} unique members, got {len(m.rows)}"
    tree: dict[str | None, list[str]] = {}
    for name, parent, _, _ in ACCOUNTS:
        tree.setdefault(parent, []).append(name)
    assert tree == ACCOUNT_TREE, f"account: tree differs from ACCOUNT_TREE: {tree}"
    parents = {p for _, p, _, _ in ACCOUNTS if p}
    assert all((s is None) == (n in parents) for n, _, _, s in ACCOUNTS), "account: source_column must be empty on rollups only"
    loaded = [s for _, _, _, s in ACCOUNTS if s not in (None, CALCULATED)]
    assert "total" not in account_ids, "account: no total member (the itemised charges do not add up to total_amount)"
    assert "total_amount" not in loaded, "account: total_amount is not loaded"
    missing_cols = [s for s in loaded if s not in trips.column_names and s not in extras.column_names]
    assert not missing_cols, f"account: source columns not in the trips or extras file: {missing_cols}"
    dims["account"] = m
    dims["measures"] = flat([x[0] for x in MEASURES], [x[1] for x in MEASURES], data_type=[x[2] for x in MEASURES])

    DIMS.mkdir(parents=True, exist_ok=True)
    for name, members in dims.items():
        members.write(name)
    report.append("rules: " + ", ".join(f"{f} {write_code_rules(d, dims[d], c, p, lbl, f)}" for d, f, c, p, lbl in CODE_RULES))

    # --- coverage check: every value the facts carry has a member
    problems = []

    def check(dim: str, values, prop: str | None = None, allow_null: bool = True):
        vals = pd.unique(pd.Series(values))
        have = dims[dim].prop(prop) if prop else dims[dim].names()
        nulls = pd.isna(vals)
        missing = [v for v in vals[~nulls] if (int(v) if prop and isinstance(v, (float, np.floating)) else v) not in have]
        if nulls.any() and prop and None not in [r[4 + dims[dim].props.index(prop)] for r in dims[dim].rows]:
            missing.append(None)
        if missing:
            problems.append(f"{dim}: no member for {missing[:10]}")

    def check_facts(tag: str, t: pa.Table, e: pa.Table) -> None:
        """Every value one trips table and its extras carry has a member."""
        before = len(problems)
        tcol = lambda c: t.column(c).to_pandas().unique()  # noqa: E731
        ecol = lambda c: pc.unique(e.column(c).combine_chunks().cast(e.schema.field(c).type.value_type)  # noqa: E731
                                   if pa.types.is_dictionary(e.schema.field(c).type) else e.column(c).combine_chunks()).to_pylist()
        check("time", ecol("pickup_day"))
        check("hour", ecol("pickup_hour"), "pickup_hour")
        by_rules = apply_time_rules(t.column("pickup_datetime"))  # the hour and day columns time_rules.csv fills
        check("hour", list(by_rules["hour"]))  # an unmatched row gives "", which is no member
        check("time", list(by_rules["day"]))
        check("pickup_zone", tcol("pickup_location_id"), "location_id")
        check("dropoff_zone", tcol("dropoff_location_id"), "location_id")
        for dim in ("pickup_zone", "dropoff_zone"):  # every location id the trips carry has a map row naming a member
            zmap = pd.read_csv(LOOKUPS / f"{dim}_map.csv", keep_default_na=False)
            id_col = f"{dim.split('_')[0]}_location_id"
            unmapped = sorted(set(tcol(id_col).tolist()) - set(zmap[id_col]))
            if unmapped or not set(zmap[dim]) <= dims[dim].names() or not zmap[id_col].is_unique:
                problems.append(f"{dim}_map.csv: unmapped ids {unmapped[:10]}, or a value that is no member, or a repeated id")
        check("vendor", tcol("vendor_id"), "vendor_id")
        check("rate_code", tcol("rate_code_id"), "rate_code_id")
        check("payment", tcol("payment_type"), "payment_type")
        check("passengers", tcol("passenger_count"), "passenger_count")
        check("store_and_fwd", tcol("store_and_fwd_flag"), "store_and_fwd_flag")
        check("driver", ecol("driver_id"))
        check("depot_prev_year", ecol("driver_id"))
        check("rating", ecol("rating"), "rating")
        for c in ("distance_band", "duration_band", "tip_band", "airport", "congestion_zone"):
            check(c, ecol(c))
        for i in range(before, len(problems)):
            problems[i] = f"{tag}: {problems[i]}"

    check_facts("full", trips, extras)

    # --- sample: every SAMPLE_EVERY-th ride, same schema and values as the full files
    keep = pa.chunked_array([pa.array((ride_id % SAMPLE_EVERY) == 1)])
    trips_sample = trips.filter(keep)
    extras_sample = extras.filter(keep)
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    pq.write_table(trips_sample, TRIPS_SAMPLE, compression="zstd", compression_level=9, write_statistics=True)
    pq.write_table(extras_sample, EXTRAS_SAMPLE, compression="zstd", compression_level=9, use_dictionary=True, write_statistics=True)
    if trips_sample.num_rows != extras_sample.num_rows or not trips_sample.column("ride_id").equals(extras_sample.column("ride_id")):
        problems.append("sample: trips and extras rows do not line up")
    check_facts("sample", pq.read_table(TRIPS_SAMPLE), pq.read_table(EXTRAS_SAMPLE))
    report.append(f"sample: {trips_sample.num_rows} rows, trips {TRIPS_SAMPLE.stat().st_size:,} bytes, extras {EXTRAS_SAMPLE.stat().st_size:,} bytes")

    lk = pd.read_csv(LOOKUPS / "drivers.csv", dtype=str, keep_default_na=False)
    check("experience_band", lk["experience_band"].unique())
    check("car_type", lk["car_type"].unique())
    check("shift", lk["shift"].unique())
    check("depot_prev_year", lk["depot_prev_year"].unique())
    check("depot_prev_year", lk["region_prev_year"].unique())
    stayed = lk["depot"] != snake("Jamaica depot")
    report.append(f"depot_prev_year: {(lk['depot_prev_year'] != lk['depot'])[stayed].mean():.1%} of non-Jamaica drivers at another depot; "
                  + ", ".join(f"{r} {int((lk['region_prev_year'] == snake(r)).sum())}" for r, _ in REGIONS_PREV_YEAR) + "; "
                  + ", ".join(f"{d} {int((lk['depot_prev_year'] == snake(d)).sum())}" for d in DEPOTS_PREV_YEAR))
    cal = pd.read_csv(LOOKUPS / "calendar.csv", dtype=str, keep_default_na=False)
    check("weather", cal["weather"].unique())
    check("day_type", cal["day_type"].unique())
    check("weekday", cal["weekday"].unique())
    if set(cal["day"]) != dims["time"].names() - {snake(x) for x in months}:
        problems.append("time: calendar days and Day members differ")

    for line in report:
        print(line)
    print("members: " + ", ".join(f"{k} {len(v.rows)}" for k, v in dims.items()))
    print(f"extras: {extras.num_rows} rows, {EXTRAS.stat().st_size:,} bytes")
    if extras.num_rows != n or not pc.all(pc.equal(extras.column("ride_id"), trips.column("ride_id"))).as_py():
        problems.append("extras rows do not line up with trips")
    if problems:
        print("COVERAGE CHECK FAILED:\n  " + "\n  ".join(problems))
        return 1
    print("coverage check passed: every fact value has a member")
    return 0


if __name__ == "__main__":
    sys.exit(main())
