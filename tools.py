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


def get_schema():
    """Return a short description of the tables the agent can query."""
    return SCHEMA