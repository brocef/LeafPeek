"""The made-up year with what it lacks: prices for the spot, own shops of four characters, in two worlds and without one, sellers in both worlds, own rows that were not seen again, a shop being stocked. `python3 plus.py YEAR NEW`"""
import os,shutil,random,sqlite3,sys
shutil.copy(sys.argv[1],sys.argv[2]); c=sqlite3.connect(sys.argv[2]); random.seed(20270101)
SPOT=dict((n,float(p)) for n,p in (l.rstrip('\n').split('\t') for l in open(os.path.dirname(os.path.abspath(__file__))+'/spots.tsv'))); q=lambda s,*a:c.execute(s,a).fetchall()
own=[r[0] for r in q('select id from visits where own=1 order by id')]; n={}
for k,v in enumerate(own):
    if k%4==1: c.execute("update visits set seller='Second own',server='Made-up world B' where id=?",(v,))
    elif k%4==2: c.execute("update visits set seller='Third own',server=? where id=?",(None if k%8==2 else ('Made-up world A','Made-up world B')[k%3%2],v))
    elif k%12==3: c.execute("update visits set server=null where id=?",(v,))
    elif k%16==7: c.execute("update visits set seller='Fourth own',server=null where id=?",(v,))
sellers=[r[0] for r in q("select distinct seller from visits where own=0 order by seller")]
for s in random.sample(sellers,len(sellers)//12):
    for (v,) in q('select id from visits where seller=?',s):
        if random.random()<.4: c.execute('update visits set server=? where id=?',(random.choice(['Made-up world A','Made-up world B',None]),v))
def spots(table,col,share):
    for r,name,b,v in q(f"select rowid,name,{'per_bundle' if table!='sales' else '1'},{col} from {table}"):
        if name in SPOT and random.random()<(share if table!='listings' or v not in OWN else .25):
            p=SPOT[name]*random.choice([1,1,2,9])
            if table=='sales': c.execute('update sales set each=? where rowid=?',(p,r))
            else: c.execute(f'update {table} set price=?,per_bundle=1 where rowid=?',(int(p),r))
            n[table]=n.get(table,0)+1
OWN=set(own); spots('listings','visit',.03); spots('sales','visit',.02); spots('unnamed_rows','unnamed',.05)
for v in own[::5]: c.execute('update listings set rows=0 where rowid=(select min(rowid) from listings where visit=?)',(v,))
for (u,) in q('select id from unnamed where id%3=0'): # the same shop with its seller seen on another day
    a=q('select started from unnamed where id=?',u)[0][0]; r=q('select title from visits where own=0 and abs(started-?)<5*86400 and title is not null order by abs(started-?) limit 1 offset ?',a,a,random.randint(0,30))
    if r: c.execute('update unnamed set title=? where id=?',(r[0][0],u))
c.execute("insert into stocked values('Maker','Made-up world A')"); c.commit(); print(n,q('select seller,server,count(*) from visits where own=1 group by 1,2'))
