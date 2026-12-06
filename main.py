import glob,json,math,os,sys
EM=25000;BT=100000;DA=30
CM=6.0;CS=4.0;WR=0.8;SH=1.0;GC=0.10;GL=-0.05;DW=0.5;S0=0.5;S1=0.5;NW=2.0;AM=-0.015;QF=0.02;QS=6.0;QP=0.8
KB=((-0.015,0.0),(0.0,2.5),(0.015,5.5),(float("inf"),15.0))
def L(v):
 n=len(v)
 if n==0:return 0.0,0.0
 if n==1:return 0.0,float(v[0])
 x=list(range(n));y=[math.log(t) for t in v]
 a=sum(x)/n;b=sum(y)/n
 d=sum((t-a)**2 for t in x)
 if d==0:return 0.0,math.exp(b)
 s=sum((t-a)*(u-b) for t,u in zip(x,y))/d
 return s,math.exp(b+s*(n-1-a))
def M(v):
 s=sorted(v);n=len(s)
 if n==0:return 0.0
 m=n//2
 return s[m] if n%2 else .5*(s[m-1]+s[m])
def P(z):return .5*(1+math.erf(z/math.sqrt(2)))
def F(g,c):
 z=[float(v) for v in g.get("daily_visits") or [] if v>0]
 n=len(z)
 if n==0:return None
 m=M(z);p=c*m if m>0 else float("inf")
 w=[min(v,p) for v in z]
 a,b=L(w)
 if n>2:
  l=math.log(b) if b>0 else 0.0
  r=[math.log(v)-(l+a*(i-(n-1))) for i,v in enumerate(w)]
  q=sum(r)/n
  o=math.sqrt(sum((t-q)**2 for t in r)/n)
 else:o=0.0
 return {"n":n,"r":a,"l":b,"a":a,"v":b,"o":o,"k":z[-1]/m if m>0 else 99.0}
def D(gs):
 s=[]
 for g in gs:
  z=[float(v) for v in g.get("daily_visits") or [] if v>0]
  if len(z)<2:continue
  m=M(z);p=CS*m if m>0 else float("inf")
  w=[min(v,p) for v in z]
  t,_=L(w);s.append(t)
 return M(s) if s else 0.0
def S(g,f,d):
 v=g["visits"]
 if f["n"]<=2:s=0.0;l=f["l"]
 else:s=WR*f["r"]+(1-WR)*f["a"];l=f["l"]
 if f["k"]>99.0 and f["n"]>=5:s=min(s,0.0);l=min(l,f["v"])
 e=SH*s+DW*d
 e=max(GL,min(e,GC))
 t=0.0;y=1.0
 for _ in range(DA):y*=1+e;t+=y
 q=l*t;w=BT-v
 if q<=0 or w<=0:return -99.0
 z=(math.log(q)-math.log(w))/(S0+S1/math.sqrt(f["n"]))
 z-=NW*f["o"]
 if v>0 and g.get("favorites",0)/v<QF:z-=QP
 u=g.get("avg_session_min") or 0.0
 if 0<u<QS:z-=QP
 return z
def B(d):
 if d<AM:return 0.0
 for b,v in KB:
  if d<b:return v
 return 15.0
def E(p,k,t):
 if k==0:return 1.0 if t<0.5 else 0.0
 m=max(k,int(round(t)))
 d=sum(1/math.log2(i+2) for i in range(m))
 if d==0:return 0.0
 return sum(1/math.log2(i+2)*p[i] for i in range(k))/d
def R(s):
 gs=s.get("games") or []
 d=D(gs);c=[]
 for g in gs:
  try:v=int(g["visits"])
  except (KeyError,TypeError,ValueError):continue
  if v>=EM:continue
  f=F(g,CM)
  if f is None:continue
  c.append((S(g,f,d),str(g["id"])))
 c.sort(key=lambda x:(-x[0],x[1]))
 p=[P(z) for z,_ in c]
 t=B(d);k=0;b=E(p,0,t)
 for j in range(1,min(10,len(c))+1):
  e=E(p,j,t)
  if e>b:b,k=e,j
 return [x for _,x in c[:k]]
def main(a):
 if len(a)>=3:q=[(a[1],a[2])]
 else:
  q=[]
  for p in sorted(glob.glob("/input/*.in")):
   t=os.path.splitext(os.path.basename(p))[0]
   q.append((p,os.path.join("/output",t+".out")))
 for p,o in q:
  with open(p,encoding="utf-8") as f:s=json.load(f)
  r=R(s)
  os.makedirs(os.path.dirname(o) or ".",exist_ok=True)
  with open(o,"w",encoding="utf-8") as f:f.write(json.dumps({"ranked":r})+"\n")
 return 0
if __name__=="__main__":sys.exit(main(sys.argv))
