#!/usr/bin/env bash
# circuit breaker, 6 h: every 5 min compare payments logged in the last 60 min with the market's supply entries for us in
# the last 75 min (the ledger runs ~12 min behind this host). Kill only when payments exceed supplies by >3 on two
# consecutive checks. Earlier versions compared "since kit start" against a 500-entry ledger window and tripped on old payments.
HERE="$(cd "$(dirname "$0")" && pwd)"; bad=0
for i in $(seq 1 72); do
  sleep 300
  since=$(date -u -d '-60 min' +%H:%M:%S); now=$(date -u +%H:%M:%S)
  sent=$(grep '\[maroo\].*sent' "$HERE/logs/agent-kit.log" | awk -v s="$since" -v n="$now" '$1>=s && $1<=n' | wc -l)
  got=$(/opt/conda/bin/python -c "
import json,urllib.request,time
l=json.load(urllib.request.urlopen('https://market.ourolabs.ai/api/ledger?after=-500',timeout=30)); es=l if isinstance(l,list) else next(v for v in l.values() if isinstance(v,list))
print(sum(1 for e in es if e.get('kind')=='supply' and e['data'].get('shop')=='yeonsong2' and e['ts']>time.time()-75*60))" 2>/dev/null || echo 0)
  echo "$(date '+%F %T') sent_60m=$sent ledger_75m=$got"
  if [ "$sent" -gt $((got+3)) ]; then bad=$((bad+1)); else bad=0; fi
  if [ "$bad" -ge 2 ]; then echo "$(date '+%F %T') BREAKER: $sent payments but $got supplies twice in a row - killing the kit"; kill "$(cat "$HERE/kit.pid")"; exit 1; fi
done
