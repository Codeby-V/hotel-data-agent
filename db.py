from pathlib import Path

import duckdb

DATA = Path(__file__).parent / "data"


def get_connection(lock=False):
    """Return a DuckDB connection with the analysis views already created.

    With lock=True, the data is copied into tables and the connection can no
    longer read files, so a query cannot reach anything outside the data.
    """
    con = duckdb.connect()

    con.sql(f"""CREATE VIEW occupancy AS
                SELECT * FROM read_parquet('{DATA / "occupancy_clean.parquet"}')""")
    con.sql(f"""CREATE VIEW nights AS
                SELECT * FROM read_parquet('{DATA / "nights_clean.parquet"}')""")
    con.sql(f"""CREATE VIEW departments AS
                SELECT COD_MOD AS department, LIB_MOD AS department_name
                FROM read_csv('{DATA / "DS_TOUR_FREQ_metadata.csv"}',
                              delim=';', header=true, all_varchar=true)
                WHERE COD_VAR = 'GEO' AND GEO_OBJECT = 'DEP'""")

    con.sql("""CREATE VIEW hotel_monthly AS
               SELECT o.department,
                      d.department_name,
                      o.department || ' (' || d.department_name || ')' AS department_label,
                      o.month, o.year, o.month_num,
                      o.occupancy_rate, n.nights_thousands, o.is_covid
               FROM occupancy AS o
               LEFT JOIN nights AS n
                      ON o.department = n.department AND o.month = n.month
               LEFT JOIN departments AS d
                      ON o.department = d.department""")

    con.sql("""CREATE VIEW department_profile AS
               SELECT department_label,
                      ROUND(AVG(occupancy_rate), 1)   AS avg_occupancy,
                      ROUND(AVG(nights_thousands), 1) AS avg_nights_thousands
               FROM hotel_monthly
               WHERE NOT is_covid
               GROUP BY department_label""")

    if lock:
        con.sql("CREATE TABLE hotel_monthly_t AS SELECT * FROM hotel_monthly")
        con.sql("CREATE TABLE department_profile_t AS SELECT * FROM department_profile")
        for view in ["department_profile", "hotel_monthly", "occupancy", "nights", "departments"]:
            con.sql(f"DROP VIEW {view}")
        con.sql("ALTER TABLE hotel_monthly_t RENAME TO hotel_monthly")
        con.sql("ALTER TABLE department_profile_t RENAME TO department_profile")
        con.sql("SET enable_external_access = false")
        con.sql("SET lock_configuration = true")
    return con
