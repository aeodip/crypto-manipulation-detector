import os,sqlite3
from dotenv import load_dotenv
load_dotenv()
db=sqlite3.connect(os.getenv('DB_PATH','detector.db'))
print('Horizon(s) | observations | mean gross % | positive %')
for row in db.execute('SELECT horizon,count(*),round(avg(return_pct),3),round(100.0*avg(return_pct>0),1) FROM outcomes GROUP BY horizon'): print(*row,sep=' | ')
