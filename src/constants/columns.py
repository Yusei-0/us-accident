"""Nombres de columnas del dataset US Accidents y sus agrupaciones."""

# Esquema completo del dataset crudo (orden de aparición en el Parquet).
EXPECTED_COLUMNS: list[str] = [
    "ID",
    "Source",
    "Severity",
    "Start_Time",
    "End_Time",
    "Start_Lat",
    "Start_Lng",
    "End_Lat",
    "End_Lng",
    "Distance(mi)",
    "Description",
    "Street",
    "City",
    "County",
    "State",
    "Zipcode",
    "Country",
    "Timezone",
    "Airport_Code",
    "Weather_Timestamp",
    "Temperature(F)",
    "Wind_Chill(F)",
    "Humidity(%)",
    "Pressure(in)",
    "Visibility(mi)",
    "Wind_Direction",
    "Wind_Speed(mph)",
    "Precipitation(in)",
    "Weather_Condition",
    "Amenity",
    "Bump",
    "Crossing",
    "Give_Way",
    "Junction",
    "No_Exit",
    "Railway",
    "Roundabout",
    "Station",
    "Stop",
    "Traffic_Calming",
    "Traffic_Signal",
    "Turning_Loop",
    "Sunrise_Sunset",
    "Civil_Twilight",
    "Nautical_Twilight",
    "Astronomical_Twilight",
]

# Columnas eliminadas en la limpieza (ver src/clean_data.py).
DROPPED_COLUMNS: list[str] = [
    "ID",
    "Source",
    "End_Time",
    "End_Lat",
    "End_Lng",
    "Description",
    "Street",
    "City",
    "County",
    "State",
    "Zipcode",
    "Country",
    "Timezone",
    "Airport_Code",
    "Weather_Timestamp",
    "Wind_Chill(F)",
    "Turning_Loop",
]

# Booleanas de infraestructura vial (se conservan tras la limpieza).
BOOLEAN_INFRASTRUCTURE_COLUMNS: list[str] = [
    "Amenity",
    "Bump",
    "Crossing",
    "Give_Way",
    "Junction",
    "No_Exit",
    "Railway",
    "Roundabout",
    "Station",
    "Stop",
    "Traffic_Calming",
    "Traffic_Signal",
]

# Fases solares (se conservan tras la limpieza).
SOLAR_PHASE_COLUMNS: list[str] = [
    "Sunrise_Sunset",
    "Civil_Twilight",
    "Nautical_Twilight",
    "Astronomical_Twilight",
]

# Dataset limpio: las 29 columnas conservadas, en este orden.
CLEAN_COLUMNS: list[str] = [
    "Severity",
    "Start_Time",
    "Start_Lat",
    "Start_Lng",
    "Distance(mi)",
    "Temperature(F)",
    "Humidity(%)",
    "Pressure(in)",
    "Visibility(mi)",
    "Wind_Direction",
    "Wind_Speed(mph)",
    "Precipitation(in)",
    "Weather_Condition",
    *BOOLEAN_INFRASTRUCTURE_COLUMNS,
    *SOLAR_PHASE_COLUMNS,
]

# Numéricas que sobreviven a la limpieza (sin Wind_Chill(F) ni End_*).
CLEAN_NUMERIC_COLUMNS: list[str] = [
    "Distance(mi)",
    "Temperature(F)",
    "Humidity(%)",
    "Pressure(in)",
    "Visibility(mi)",
    "Wind_Speed(mph)",
    "Precipitation(in)",
    "Start_Lat",
    "Start_Lng",
]

TARGET_COLUMN: str = "Severity"
VALID_SEVERITY_VALUES: set[int] = {1, 2, 3, 4}
ID_COLUMN: str = "ID"

START_TIME_COLUMN: str = "Start_Time"
END_TIME_COLUMN: str = "End_Time"

NUMERIC_COLUMNS: list[str] = [
    "Temperature(F)",
    "Wind_Chill(F)",
    "Humidity(%)",
    "Pressure(in)",
    "Visibility(mi)",
    "Wind_Speed(mph)",
    "Precipitation(in)",
    "Distance(mi)",
    "Start_Lat",
    "Start_Lng",
    "End_Lat",
    "End_Lng",
]

# Rangos razonables (checks de cordura). `None` = sin cota en ese extremo.
REASONABLE_RANGES: dict[str, tuple[float | None, float | None]] = {
    "Temperature(F)": (-80.0, 140.0),
    "Wind_Chill(F)": (-120.0, 100.0),
    "Humidity(%)": (0.0, 100.0),
    "Pressure(in)": (25.0, 35.0),
    "Visibility(mi)": (0.0, 100.0),
    "Wind_Speed(mph)": (0.0, 250.0),
    "Precipitation(in)": (0.0, 50.0),
    "Distance(mi)": (0.0, None),
    "Start_Lat": (-90.0, 90.0),
    "Start_Lng": (-180.0, 180.0),
    "End_Lat": (-90.0, 90.0),
    "End_Lng": (-180.0, 180.0),
}

COORD_COLUMNS: dict[str, tuple[float, float]] = {
    "Start_Lat": (-90.0, 90.0),
    "End_Lat": (-90.0, 90.0),
    "Start_Lng": (-180.0, 180.0),
    "End_Lng": (-180.0, 180.0),
}

CATEGORICAL_COLUMNS: list[str] = [
    "City",
    "Street",
    "State",
    "Source",
    "Weather_Condition",
    "Wind_Direction",
    "Airport_Code",
    "Zipcode",
]
