"""The sums of made-up days, reckoned by hand; and by chance: no sum of sold rows is higher than the most that one visit showed."""
import random; from change import *
def store():
    c=sqlite3.connect(':memory:',isolation_level=None); c.executescript(TABLES)
    c.executescript("insert into item values(1,'Meat',1,'Etc',null,null,100000),(2,'Star',2070005,'Use',null,null,null),(3,'Cap',1000,'Equip',null,null,null); insert into world values(1,'A',null),(2,'B',null); insert into totals values(1,'[]'); insert into stats values(1,'[]',1)")
    return c
N=[0]
def visit(c,s,day,rows,hour=1,sales=(),world=1,title=None,own=0,looks=()):
    N[0]+=1; v=N[0]; t=day*DAY+hour*3600; c.execute('insert or ignore into seller values(?,?)',(s,f's{s}'))
    c.execute("insert into visit values(?,?,?,1,'m',?,?,?,1,?,1,0,0,1)",(v,s,world,title or f't{s}',t,t,own))
    if world: c.execute('insert or ignore into seller_world values(?,?)',(s,world))
    for j,(i,price,b,n,sold,r) in enumerate(rows): c.execute('insert into offer values(?,?,?,?,?,?,?,?,null)',(i,v,j,price,b,n,sold,r))
    for j,(i,each,p) in enumerate(sales): c.execute('insert into sale values(?,?,?,?,?,?)',(i,t,v,j,each,p))
    for j,(price,sold) in enumerate(looks): c.execute("insert into looked values(3,?,?,?,1,1,0,0,null,null,0,null,?,null)",(v,j,price,sold))
def look(c,title,day,rows,world=1,hour=1):
    N[0]+=1; c.execute("insert into unnamed values(?,?,1,'m',?,?,?)",(N[0],world,title,day*DAY+hour*3600,day*DAY+hour*3600))
    for j,(i,price,b,n,sold,r) in enumerate(rows): c.execute('insert into unnamed_offer values(?,?,?,?,?,?,?,?)',(i,N[0],j,price,b,n,sold,r))
def days(c): 
    for d in due(c,0,now=10**8): one_day(c,d)
def sales(c,i=1): return c.execute('select day,sum(rows),sum(pieces) from day_sale where item=? group by day order by day',(i,)).fetchall()
S=lambda n,p=100:(1,p,1,0,1,n)
bad=[]
def is_(what,got,want):
    print('ok ' if got==want else 'NOT',what,got); 
    if got!=want: bad.append(what)
def case(what,visits,want,**k):
    c=store(); [visit(c,1,d,[S(n)] if n else [],**k) for d,n in visits]; days(c); is_(what,[r[:2] for r in sales(c)],want)
case('2 and then 1',[(10,2),(11,1)],[(10,1),(11,1)])
case('1 and then 2',[(10,1),(11,2)],[(11,2)])
case('2, 1 and 2, five days apart',[(10,2),(15,1),(20,2)],[(20,2)])
case('2, 1, 2, 1, 2',[(10,2),(15,1),(20,2),(25,1),(30,2)],[(30,2)])
case('2, 1 and 2, 35 days apart in all',[(10,2),(30,1),(45,2)],[(45,2)])
case('the same twice on one day',[(10,1),(10,1)],[(10,1)])
c=store(); visit(c,1,10,[S(1)],sales=[(1,100.0,2)]); visit(c,1,11,[S(1)]); days(c); is_('noticed, and its row stands for two days',sales(c),[(10,0,2),(11,1,0)])
c=store(); visit(c,1,10,[],sales=[(1,200.0,3),(1,200.0,4)]); days(c); is_('two noticed sales without a row',sales(c),[(10,2,7)])
c=store(); visit(c,1,10,[S(1,100000),(1,100000,1,1,0,1),(1,90,1,5,0,1)],sales=[(1,100000.0,1)]); days(c); is_('a price for the spot',(sales(c),c.execute('select shops,rows,lowest from day_offer').fetchall()),([],[(1,1,90.0)]))
c=store(); visit(c,1,10,[(2,5000,700,1,0,1)]); days(c); is_('a stack of stars has one price',c.execute('select lowest from day_offer').fetchall(),[(5000.0,)])
c=store(); visit(c,1,10,[(1,80,1,5,0,1)]); visit(c,2,10,[(1,80,1,5,0,1)]); days(c); is_('two shops that ask the same',c.execute('select shops,rows from day_offer').fetchall(),[(2,2)])
c=store(); look(c,'x',10,[(1,80,1,5,0,1),S(1)]); look(c,'x',11,[S(1)]); days(c); is_('a shop without a seller counts by its title',(c.execute('select day,shops from day_offer').fetchall(),[r[:2] for r in sales(c)]),([(10,1)],[(11,1)]))
c=store(); look(c,'t1',10,[(1,80,1,5,0,1),S(1)]); visit(c,1,10,[(1,80,1,5,0,1),S(1)],hour=2); days(c); is_('and gives way to a seller with it on that day',(c.execute('select shops from day_offer').fetchall(),[r[:2] for r in sales(c)]),([(1,)],[(10,1)]))
c=store(); look(c,'t1',10,[S(2)]); visit(c,1,11,[S(1)]); look(c,'t1',12,[S(2)]); days(c); is_('once with and once without its seller',[r[:2] for r in sales(c)],[(12,2)])
c=store(); visit(c,1,10,[S(1)],world=None,title='A'); visit(c,1,10,[S(1)],hour=9,title='Z'); look(c,'A',11,[S(1)]); days(c); is_('two titles on one day, and then without its seller',[r[:2] for r in sales(c)],[(11,1)])
c=store(); visit(c,1,10,[],sales=[(1,100.0,2)]); look(c,'t1',11,[S(1)]); days(c); is_('noticed, and its row seen without its seller',sales(c),[(10,0,2),(11,1,0)])
c=store(); visit(c,1,10,[],sales=[(1,100.0,2)]); look(c,'t1',10,[S(1)],hour=5); days(c); is_('the same on one day',sales(c),[(10,1,2)])
c=store(); visit(c,1,10,[(1,70,1,1,0,1)]); visit(c,1,12,[]); one_day(c,10); visit(c,2,10,[(1,60,1,1,0,1),S(3)])
c.execute('begin'); [c.execute(s,(10,) if '?1' in s else ()) for s in STATEMENTS[3:]]; c.execute('commit'); is_('a visit dated into a day that is done',(c.execute('select shops,lowest from day_offer').fetchall(),sales(c),c.execute("select many from total where what='visits'").fetchone()[0],c.execute('select count(*) from visit').fetchone()[0]),([(1,70.0)],[],2,1))
c=store(); visit(c,1,10,[S(1)],world=None); visit(c,1,11,[S(1)],world=1); days(c); is_('a visit without a world counts for its seller\'s only one',c.execute('select world,day,rows from day_sale').fetchall(),[(1,11,1)])
c=store(); visit(c,1,10,[S(1)],world=None); visit(c,1,11,[],world=1); visit(c,1,12,[],world=2); days(c); is_('and for none of two',sales(c),[])
c=store(); [visit(c,1,d,[],looks=[(500,1)]*n) for d,n in ((10,2),(15,1),(20,2))]; visit(c,2,10,[],looks=[(400,0)]); days(c); is_('pieces',c.execute('select day,sold,shops,rows,lowest from day_piece order by sold,day').fetchall(),[(10,0,1,1,400.0),(20,1,1,2,500.0)])
c=store(); visit(c,1,10,[(1,70,1,1,0,1)],own=1); visit(c,1,11,[(1,200000,1,1,0,1)],own=1); visit(c,1,12,[],own=1); days(c); is_('own last price, and that for the spot',c.execute('select spot,price from own_price').fetchall(),[(0,70),(1,200000)])
random.seed(1); most=0; less=0; all_=0
for k in range(3000):
    c=store(); seen={}; there={}
    for d in sorted(random.choices(range(10,50),k=random.randint(1,9))):
        s=random.choice((1,2)); n=random.randint(0,3); p=random.choice((100,120)); title=f't{s}'
        if random.random()<.3: look(c,title,d,[S(n,p)] if n else [],hour=random.randint(0,23))
        else: visit(c,s,d,[S(n,p)] if n else [],hour=random.randint(0,23),world=random.choice((1,1,None)))
        seen[(s,p)]=max(seen.get((s,p),0),n)
    days(c); got=c.execute('select coalesce(sum(rows),0) from day_sale').fetchone()[0]; all_+=1
    if got>sum(seen.values()): most+=1
    less+=got<sum(seen.values())
is_('by chance: too high in',most,0); print('lower than the most in',less,'of',all_)
print('WRONG: '+'; '.join(bad) if bad else 'all right')
