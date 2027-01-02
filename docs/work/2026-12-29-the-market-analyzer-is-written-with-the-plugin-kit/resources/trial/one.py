"""One day of the comparison: the old store as it was then, and the new one made of it. `python3 one.py STORE DAY KEEP COMPARE NAMES [a planted fault in SQL]`, where COMPARE is the built compare.rs."""
import subprocess,sys,tempfile
from change import *
T={60:1772374286.337766,120:1777558286.337766,180:1782742286.337766,240:1787926286.337766,300:1793110286.337766,364:1798639886.337766}
def cut(store,path,until):
    """The store as it was at that moment: visits and shops without a seller that were seen later go, with all that belongs to them."""
    c=sqlite3.connect(path); c.execute('pragma journal_mode=off'); c.execute('attach ? as o',(store,))
    made=lambda kind:[s for (s,) in c.execute("select sql from o.sqlite_master where type=? and sql is not null and name not like 'sqlite_%'",(kind,)).fetchall()]
    for s in made('table'): c.execute(s)
    for t in ('visits','unnamed'): c.execute(f'insert into {t} select * from o.{t} where seen<=?',(until,))
    for t in ('listings','sales','checks','slots','counted','places'): c.execute(f'insert into {t} select * from o.{t} where visit in (select id from visits) order by rowid')
    c.execute('insert into unnamed_rows select * from o.unnamed_rows where unnamed in (select id from unnamed) order by rowid')
    for s in made('index'): c.execute(s)
    c.commit(); c.close()
store,d,keep,compare,names=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),*sys.argv[4:6]
with tempfile.TemporaryDirectory() as folder:
    old,new=folder+'/old.sqlite3',folder+'/new.sqlite3'
    cut(store,old,T[d]); o=sqlite3.connect(old); q=lambda s:o.execute(s).fetchone()[0]
    c=come_over(old,new,keep=keep); sum_up(c,keep)
    if len(sys.argv)>6: [c.execute(s) for s in sys.argv[6].split(';')]
    n=lambda w,t:c.execute(f"select (select many from total where what='{w}')+(select {t})").fetchone()[0]
    both=[(q('select count(*) from visits'),n('visits','count(*) from visit')),(q('select count(*) from listings'),n('offers','count(*) from offer')),(q('select sum(rows) from listings'),n('rows','sum(rows) from offer')),(q('select count(*) from sales'),n('sales','count(*) from sale'))]
    print('visits, offers, rows, sales:',both,'same' if all(a==b for a,b in both) else 'DIFFER',flush=True); o.close()
    c.executescript(open(HERE+'/views.sql').read()); c.close()
    subprocess.run([compare,str(T[d]),names,old,new],check=True)
