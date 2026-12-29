from db import get_connection

con = get_connection()
con.sql("""SELECT COUNT(*) AS nb_rows,
                  COUNT(DISTINCT department) AS nb_departments
           FROM hotel_monthly""").show()
con.sql("SELECT * FROM department_profile ORDER BY avg_occupancy LIMIT 3").show()
