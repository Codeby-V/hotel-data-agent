import duckdb

from db import get_connection

MAX_ROWS = 20

SCHEMA = """\
hotel_monthly: one row per department and month (2011-01 to 2026-10).
  department VARCHAR: department code, e.g. '75', '2A', '976'
  department_name VARCHAR: e.g. 'Paris'
  department_label VARCHAR: code and name, e.g. '75 (Paris)'
  month VARCHAR: 'YYYY-MM'
  year BIGINT
  month_num BIGINT: calendar month, 1 to 12
  occupancy_rate DOUBLE: percentage of rooms occupied, 0 to 100
  nights_thousands DOUBLE: nights spent, in thousands (can be NULL)
  is_covid BOOLEAN: true for 2020 and 2021 (patchy data), usually filtered with NOT is_covid

department_profile: one row per department, averages over the months where NOT is_covid.
  department_label VARCHAR
  avg_occupancy DOUBLE: average occupancy rate in %
  avg_nights_thousands DOUBLE: average monthly nights, in thousands
"""

con = get_connection(lock=True)


def get_schema():
    """Return a short description of the tables the agent can query."""
    return SCHEMA


def run_sql(query):
    """Run one read-only SELECT query and return a compact text result."""
    try:
        statements = con.extract_statements(query)
        if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
            return "Error: only a single SELECT query is allowed."
        cursor = con.execute(query)
        rows = cursor.fetchmany(MAX_ROWS + 1)
        columns = [column[0] for column in cursor.description]
    except duckdb.Error as error:
        return "Error: " + str(error).splitlines()[0]

    lines = [" | ".join(columns)]
    for row in rows[:MAX_ROWS]:
        lines.append(" | ".join("NULL" if value is None else str(value) for value in row))
    if len(rows) > MAX_ROWS:
        lines.append(f"(truncated: only the first {MAX_ROWS} rows are shown)")
    return "\n".join(lines)

METRICS = {
    "occupancy_rate": "Percentage of rooms occupied in a department during a month (0 to 100). "
                      "Averages count each department-month equally, whatever the size of the department.",
    "nights": "nights_thousands: nights spent in a department during a month, in thousands. "
              "Used as the size of the hotel market.",
    "quiet_months": "Months with the lowest average occupancy_rate: January (42.2%), "
                    "December (44.0%), February (46.6%). November to March is treated as the quiet period.",
    "low_occupancy": "Average occupancy below the median across departments: "
                     "53.9% over the whole period, 44.9% in November-March.",
    "many_nights": "Average monthly nights above the median across departments: "
                   "100.0 thousand over the whole period, 67.3 thousand in November-March.",
    "is_covid": "True for 2020 and 2021, years with many missing values. "
                "Usually excluded with NOT is_covid.",
    "data_coverage": "2011-01 to 2026-10, 101 departments. 2026 is partial (to October). "
                     "2020-2021 are patchy (is_covid).",
}


def lookup_metric(name):
    """Return the definition of a term used in the data, or the list of known terms."""
    key = name.strip().lower().replace(" ", "_").replace("-", "_")
    if key in METRICS:
        return METRICS[key]
    matches = [term for term in METRICS if key in term or term in key]
    if len(matches) == 1:
        return METRICS[matches[0]]
    return "Unknown term. Known terms: " + ", ".join(METRICS)

from tools import lookup_metric

print(lookup_metric("Low occupancy"))
print(lookup_metric("covid"))
print(lookup_metric("revenue"))
