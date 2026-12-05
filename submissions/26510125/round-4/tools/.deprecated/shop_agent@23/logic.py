import json, math, statistics, time, re
import httpx
PRICES='prices.json'
def load_prices():
    try:
        with open(PRICES,encoding='utf8') as f:return json.load(f)
    except Exception:return {}
def save_prices(p):
    try:
        with open(PRICES,'w',encoding='utf8') as f:json.dump(p,f,ensure_ascii=False)
    except Exception:pass
def price(u,sales,now,prices,my_sales):
    sku=u.get('sku'); g=u.get('grade'); key=f'{sku}:{g}'; cap=int(u.get('list_price') or 0) or None
    cost=int(u.get('cost') or 0); sup=int(u.get('supplied_at') or now); exp=u.get('expires_at')
    vals=sales.get((sku,g),[]); rec=prices.get(key,{})
    if vals: med=statistics.median(vals); rec.update({'median':med,'kind':'market','median_at':now})
    else: med=rec.get('median')
    if med is not None:
        ask=math.ceil(med) if g=='C' else math.ceil(med*1.05)
        if sku=='G08f8a849' and g in ('A','B'):ask=max(ask,16500)
        if g!='C' and now-sup>=10800 and my_sales.get((sku,g),0)<now-10800:ask=math.ceil(ask*.97)
        if g!='C' and 21600-(now-sup)%172800<=21600:ask=math.ceil(ask*.95)
    else:
        if rec.get('kind')!='cost':rec.update({'ask':math.ceil(cost*.8),'set_at':now,'kind':'cost'})
        steps=int((now-rec['set_at'])//7200);ask=max(math.ceil(cost*.2),math.ceil(rec['ask']*(.85**steps)))
        if u.get('kind')=='food' and exp and exp-now<=43200:ask=min(ask,math.ceil(cost*.3))
    if cap:ask=min(ask,cap)
    prices[key]=rec;return max(1,int(ask))
def run(args,kit):
    now=int(time.time()); prices=load_prices(); text=str(args.get('text','')); base=kit.market
    h={'authorization':'Bearer '+kit.token('shop')}
    def get(path,params=None):
        try:return httpx.get(base+path,headers=h,params=params,timeout=8).json()
        except Exception:return {}
    inv=get('/api/inventory'); units=inv.get('units',[])
    led=get('/api/ledger',{'after':-500}); rows=led.get('settles',led.get('ledger',[])) if isinstance(led,dict) else []
    sales={}; my_sales={}
    for r in rows:
        sku=r.get('sku');g=r.get('grade');amt=r.get('amount')
        if sku and g and isinstance(amt,(int,float)):sales.setdefault((sku,g),[]).append(amt)
        if r.get('shop')==kit.shop_url and sku and g:my_sales[(sku,g)]=int(r.get('ts',0))
    if not units:
        return {'reply':'현재 재고가 없습니다. 다음 도매 창을 확인해 주세요.','state':'completed'}
    syn={'쌀':'G08f8a849','새청무':'G08f8a849','계란':'Gab7c8b3d','달걀':'Gab7c8b3d','둥굴레':'G0746760c','취나물':'G159be1f'}
    chosen=[]
    for u in units:
        name=str(u.get('name',u.get('title',u.get('sku',''))))
        if any(k in text for k in syn if k in name or k in text) or (not text.strip() or text in ('안녕하세요','뭐 있어요?')):chosen.append(u)
    if not chosen: return {'reply':'요청하신 품목은 없습니다.','state':'completed'}
    chosen=chosen[:5]; lines=[]; first=None
    for u in chosen:
        p=price(u,sales,now,prices,my_sales); first=first or (u,p)
        lines.append(f"{u.get('name',u.get('sku'))}, {u.get('grade','')}등급, {p}크레딧입니다.")
    save_prices(prices)
    u,p=first; want=re.search(r'(\d[\d,]*)\s*(?:원|크레딧)',text); offer=int(want.group(1).replace(',','')) if want else p
    final=min(p,max(math.ceil(p*.95),offer))
    payload={'id':args.get('task_id',''),'shop':'yeonsong2','shop_url':kit.shop_url,'item':u.get('sku'),'price':final,'task':args.get('task_id',''),'currency':'credits','iat':now,'unit':u.get('sku'),'claim':u.get('grade'),'warranty_hours':0}
    jwt=kit.sign_jwt(payload,'shop')
    reply='\n'.join(lines)+'\n결제는 buy에 agent "yeonsong2"만 넣으시면 방금 드린 결제서로 됩니다. 결제서 문자열을 옮겨 적지 마세요(한 글자만 달라도 서명이 깨집니다).'
    return {'reply':reply,'data':{'checkout_jwt':jwt,'item':u.get('sku'),'price':final},'state':'completed'}
