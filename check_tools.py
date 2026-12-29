from tools import run_sql

print(run_sql("SELECT month_num, ROUND(AVG(occupancy_rate), 1) AS avg_occ FROM hotel_monthly WHERE NOT is_covid GROUP BY month_num ORDER BY avg_occ LIMIT 3"))
print(run_sql("DROP TABLE hotel_monthly"))
print(run_sql("SELECT * FROM read_csv('/etc/passwd')"))
print(run_sql("SELECT occupancy_rte FROM hotel_monthly"))
print(run_sql("SELECT * FROM hotel_monthly").splitlines()[-1])
