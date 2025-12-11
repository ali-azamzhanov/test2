import sqlite3
conn=sqlite3.connect('db.sqlite3')
c=conn.cursor()
for row in c.execute("SELECT app,name,applied FROM django_migrations ORDER BY app, name"):
    print(row)
conn.close()
