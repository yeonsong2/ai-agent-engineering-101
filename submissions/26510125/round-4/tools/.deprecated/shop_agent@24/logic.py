import json,math,statistics,time,re,httpx
P='prices.json'
def load():
 try:return json.load(open(P,encoding='utf8'))
 except:return {}
def save(x):
 try:json.dump(x,open(P,'w',encoding='utf8'),ensure_ascii=False)
 except:pass
def price(u,sales,now,ps,my):
 s=u.get('sku');g=u.get('grade');k=f'{s}:{g}';cap=int(u.get('list_price') or 0) or None;c=int(u.get('cost') or 0);sup=int(u.get('supplied_at') or now);exp=u.get('expires_at');v=sales.get((s,g),[]);r=ps.get(k,{})
 if v: med=statistics.median(v);r.update(median=med,kind='market',median_at=now)
 else:med=r.get('median')
 if med is not None:
  a=math.ceil(med) if g=='C' else math.ceil(med*1.05)
  if s=='G08f8a849' and g in ('A','B'):a=max(a,16500)
  if g!='C' and now-sup>=10800 and my.get((s,g),0)<now-10800:a=math.ceil(a*.97)
  if g!='C' and 172800-(now-sup)%172800<=21600:a=math.ceil(a*.95)
 else:
  if r.get('kind')!='cost':r.update(ask=math.ceil(c*.8),set_at=now,kind='cost')
  a=max(math.ceil(c*.2),math.ceil(r['ask']*.85**int((now-r['set_at'])//7200)))
  if u.get('kind')=='food' and exp and exp-now<=43200:a=min(a,math.ceil(c*.3))
 if cap:a=min(a,cap)
 ps[k]=r;return max(1,a)
def run(args,kit):
 now=int(time.time());ps=load();h={'authorization':'Bearer '+kit.token('shop')};b=kit.market
 try:us=httpx.get(b+'/api/inventory',headers=h,timeout=10).json().get('units',[])
 except:us=[]
 try:
  z=httpx.get(b+'/api/ledger?after=-500',timeout=10).json();rs=z if isinstance(z,list) else z.get('entries',z.get('ledger',[]))
 except:rs=[]
 sales={};my={}
 for x in rs:
  x=x.get('settle',x);k=(x.get('sku'),x.get('grade'));a=x.get('amount')
  if k[0] and k[1] and isinstance(a,(int,float)):sales.setdefault(k,[]).append(a)
 t=args.get('text','');lo=t.lower()
 if any(x in lo for x in ['살게요','구매할게요','결제할게요']):return {'reply':'결제서는 이미 드렸습니다. buy에 yeonsong2만 넣으세요.','state':'completed'}
 u=None
 for q in us:
  n=str(q.get('name') or q.get('title') or q.get('sku') or '')
  if q.get('sku') in t or n in t or n.replace(' ','') in t:u=q;break
 if u is None and t.strip() and not any(x in lo for x in ['안녕','뭐 있어','재고','포장','중량','팩','개']):return {'reply':'요청하신 품목은 없습니다.','state':'completed'}
 u=u or (us[0] if us else None)
 if not u:return {'reply':'현재 재고가 없습니다.','state':'completed'}
 p=price(u,sales,now,ps,my);m=re.search(r'(\d[\d,]*)\s*(?:원|크레딧)',t)
 if m:p=min(p,max(math.ceil(p*.95),int(m.group(1).replace(',',''))))
 item=u.get('sku');pl={'id':args.get('task_id',''),'shop':'yeonsong2','shop_url':kit.shop_url,'item':item,'price':p,'task':'checkout','currency':'CREDIT','iat':now,'unit':u.get('id',item),'claim':u.get('grade'),'warranty_hours':0};jwt=kit.sign_jwt(pl,'shop');save(ps)
 return {'reply':f'{u.get("name") or item}, {u.get("grade","")}등급, 남은 시간 확인 필요, {p}크레딧입니다.\n결제는 buy에 agent "yeonsong2"만 넣으시면 방금 드린 결제서로 됩니다. 결제서 문자열을 옮겨 적지 마세요(한 글자만 달라도 서명이 깨집니다).','data':{'checkout_jwt':jwt,'item':item,'price':p},'state':'completed'}