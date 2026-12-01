"""Clearance value = cash + Σ(stock unit's grade median × 0.964): what the shop would score if it sold everything now.
Units come from card.json (the kit's own listing: name (SKU) · grade · price · hours); medians from the public ledger.
Run: python stock_value.py  -> one line, appended to logs/stock_value.jsonl"""
import json, re, statistics, time, urllib.request, collections
now = time.time(); es = []; after = -500
for _ in range(40):
    l = json.load(urllib.request.urlopen(f'https://market.ourolabs.ai/api/ledger?after={after}', timeout=30))
    chunk = l if isinstance(l, list) else next(v for v in l.values() if isinstance(v, list))
    if not chunk: break
    es = chunk + es
    if now - chunk[0]['ts'] > 31 * 3600 or chunk[0]['seq'] <= 1: break
    after = max(0, chunk[0]['seq'] - 501)
med = collections.defaultdict(list)
for e in es:
    d = e.get('data', {})
    if e.get('kind') == 'settle' and d.get('amount'): med[(d.get('sku'), d.get('grade'))].append(d['amount'])
desc = json.load(open('card.json', encoding='utf-8'))['description']
units = re.findall(r'\((G[0-9a-f]{8})\) · ([ABC])등급 · ([\d,]+)크레딧', desc)
val = 0; nomed = 0; by = collections.Counter()
for sku, grade, price in units:
    m = med.get((sku, grade)); by[grade] += 1
    if m: val += statistics.median(m) * 0.964
    else: val += int(price.replace(',', '')) * 0.964; nomed += 1
req = urllib.request.Request('https://rpc-testnet.maroo.io', data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance",
      "params": ['0x9BFA3bC11896f64439Cc6470861DA9b01a2f11B8', 'latest']}).encode(), headers={"content-type": "application/json", "user-agent": "Mozilla/5.0"})
cash = int(json.load(urllib.request.urlopen(req, timeout=30))['result'], 16) // 1000000000000000   # the shop's credits live on chain (1 credit = 1e15 wei)
print(f"stock (card.json): {len(units)} units {dict(by)} | stock value Σ(grade median×0.964) {val:,.0f} ({nomed} priced by listing) | cash (chain) {cash:,} | clearance value {cash + val:,.0f}" if cash else f"stock {len(units)} value {val:,.0f}; cash unknown")
with open('logs/stock_value.jsonl', 'a') as f: f.write(json.dumps({'ts': int(now), 'units': len(units), 'grades': dict(by), 'stock_value': int(val), 'cash': cash}) + '\n')
