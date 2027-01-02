"""The change-over of an old store, a hundred visits at a time, and then the days that are due, by tables.sql and one-day.sql as they stand."""
import sqlite3, os, json, time, statistics
HERE=os.path.dirname(os.path.abspath(__file__)); DAY=86400.0
TABLES=open(HERE+'/../market-records.sql').read()
STATEMENTS=[s for s in open(HERE+'/../one-day.sql').read().split(';\n') if s.strip()]
SPOT=dict((n,float(p)) for n,p in (l.rstrip('\n').split('\t') for l in (open(HERE+'/spots.tsv') if os.path.exists(HERE+'/spots.tsv') else ())))
def opened(path, secure=True):
    c=sqlite3.connect(path,isolation_level=None); c.execute('pragma journal_mode=memory'); c.execute('pragma synchronous=off'); c.execute('pragma secure_delete='+os.environ.get('SECURE','on')); return c
def come_over(old,new,hundred=100,keep=None):
    """keep: the places of visits older than so many days stay behind, since those visits are summed up next."""
    if os.path.exists(new): os.remove(new)
    c=opened(new); c.executescript(TABLES); o=sqlite3.connect(f'file:{old}?mode=ro',uri=True)
    q=lambda s,*a:o.execute(s,a).fetchall()
    items={}; pairs={}; worlds={}; sellers={}; stats={}; totals={}
    def item(n,i,k,known=True):
        if not known:
            if (n,i) in pairs: return pairs[(n,i)]
            k=None
        if (n,i,k) not in items:
            items[(n,i,k)]=c.execute('insert into item(name,number,category,spot) values(?,?,?,?)',(n,i,k,SPOT.get(n))).lastrowid; pairs.setdefault((n,i),items[(n,i,k)])
        return items[(n,i,k)]
    def world(w):
        if w is not None and w not in worlds: worlds[w]=c.execute('insert into world(name) values(?)',(w,)).lastrowid
        return worlds.get(w)
    def seller(s):
        if s not in sellers: sellers[s]=c.execute('insert into seller(name) values(?)',(s,)).lastrowid
        return sellers[s]
    def stat(t):
        if t not in stats:
            k=json.dumps(sorted([x,y] for x,y,_ in json.loads(t)))
            if k not in totals: totals[k]=c.execute('insert into totals(text) values(?)',(k,)).lastrowid
            stats[t]=c.execute('insert into stats(text,totals) values(?,?)',(t,totals[k])).lastrowid
        return stats[t]
    c.executemany('insert into stocked values(?,?)',q('select seller,server from stocked'))
    cut=-1 if keep is None else int((q('select max(seen) from visits')[0][0]-keep*DAY)//DAY)*DAY
    c.execute('insert into came values(?,?,?,?,?,0,0,0)',('scans.sqlite3',*(q(f'select count(*) from {t}')[0][0] for t in ('visits','listings','sales')),cut))
    last=0
    while True:
        visits=q('select id,seller,server,channel,map,title,started,seen,own,pages from visits where id>? order by id limit ?',last,hundred)
        if not visits: break
        a,b=visits[0][0],visits[-1][0]; c.execute('begin')
        sights={r[0]:r[1:] for r in q('select visit,max(slot),count(name),min(certain) from slots where visit between ? and ? group by 1',a,b)}
        for r in visits: c.execute('insert into visit values(?,?,?,?,?,?,?,?,1,?,?,?,?,?)',(r[0],seller(r[1]),world(r[2]),*r[3:],*sights.get(r[0],(0,0,1))))
        c.executemany('insert or ignore into seller_world values(?,?)',[(sellers[r[1]],worlds[r[2]]) for r in visits if r[2] is not None])
        n={}
        def at(*k): n[k]=n.get(k,0)+1; return n[k]
        for v,nm,i,k,*rest in q('select visit,name,item_id,category,price,per_bundle,count,sold,rows,was from listings where visit between ? and ? order by rowid',a,b): c.execute('insert into offer values(?,?,?,?,?,?,?,?,?)',(item(nm,i,k),v,at('o',v),*rest))
        for v,nm,i,k,each,many,t in q('select visit,name,item_id,category,each,items,time from sales where visit between ? and ? order by rowid',a,b): c.execute('insert into sale values(?,?,?,?,?,?)',(item(nm,i,k),t,v,at('s',v),each,many))
        for v,nm,i,pr,pb,st,*rest in q('select visit,name,item_id,price,per_bundle,stats,slots,improved,gender,type,read,ended,sold,slot from checks where visit between ? and ? order by rowid',a,b): c.execute('insert into looked values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(item(nm,i,None,False),v,at('c',v),pr,pb,stat(st),*rest))
        for v,sl,ce,nm,i,*rest in q('select visit,slot,certain,name,item_id,price,per_bundle,count,sold,seen,read from slots where visit between ? and ? and visit in (select id from visits where seen>=?)',a,b,cut): c.execute('insert into slot values(?,?,?,?,?,?,?,?,?,?)',(v,sl,None if nm is None else item(nm,i,None,False),ce,*rest))
        for t,u in (('places','place'),('counted','counted')): c.executemany(f'insert into {u} values(?,?,?)',q(f'select * from {t} where visit between ? and ? and (? or visit in (select id from visits where seen>=?))',a,b,t=='counted',cut))
        last=b; c.execute('update came set visit=?',(last,)); c.execute('commit')
    last=0
    while True:
        looks=q('select id,server,channel,map,title,started,seen from unnamed where id>? order by id limit ?',last,hundred)
        if not looks: break
        a,b=looks[0][0],looks[-1][0]; n={}; c.execute('begin')
        for r in looks: c.execute('insert into unnamed values(?,?,?,?,?,?,?)',(r[0],world(r[1]),*r[2:]))
        for u,nm,i,k,*rest in q('select unnamed,name,item_id,category,price,per_bundle,count,sold,rows from unnamed_rows where unnamed between ? and ? order by rowid',a,b):
            n[u]=n.get(u,0)+1; c.execute('insert into unnamed_offer values(?,?,?,?,?,?,?,?)',(item(nm,i,k),u,n[u],*rest))
        last=b; c.execute('update came set unnamed=?',(last,)); c.execute('commit')
    c.execute('update came set done=1'); return c
def due(c,keep,now=None):
    """The days that are wholly older than that; `now` is the newest visit."""
    newest=now or c.execute('select max(seen) from visit').fetchone()[0]; cut=int((newest-keep*DAY)//DAY)
    return [d for (d,) in c.execute('select distinct cast(seen/86400 as integer) from visit where seen<? union select distinct cast(seen/86400 as integer) from unnamed where seen<? order by 1',(cut*DAY,cut*DAY))]
def one_day(c,d):
    c.execute('begin')
    for s in STATEMENTS: c.execute(s,(d,) if '?1' in s else ())
    c.execute('commit')
def sum_up(c,keep,now=None,times=None):
    for d in due(c,keep,now):
        t=time.perf_counter(); one_day(c,d)
        if times is not None: times.append((time.perf_counter()-t)*1000)
def told(ts): ts=sorted(ts); return f'{len(ts)} days, middle {statistics.median(ts):.1f} ms, 95 of 100 {ts[int(len(ts)*.95)]:.1f}, longest {ts[-1]:.1f}'
