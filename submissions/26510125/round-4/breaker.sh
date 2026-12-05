#!/usr/bin/env bash
# circuit breaker, 4 h: every 5 min compare payments logged since the latest kit start with the market's supply entries for us.
# The ledger runs ~12 min behind this host, so a payment may show up two checks later: kill only when the gap is >3 on two
# consecutive checks (one real confirm failure already stops the tool; this catches a tool that keeps paying).
HERE="$(cd "$(dirname "$0")" && pwd)"; T0=$(date +%s); bad=0
for i in $(seq 1 48); do
  sleep 300
  START=$(grep -n "agent_kit v5.3" "$HERE/logs/agent-kit.log" | tail -n 1 | cut -d: -f1)
  sent=$(tail -n +"$START" "$HERE/logs/agent-kit.log" | grep -c '\[maroo\].*sent')
  got=$(/opt/conda/bin/python -c "
import json,urllib.request
l=json.load(urllib.request.urlopen('https://market.ourolabs.ai/api/ledger?after=-500',timeout=30)); es=l if isinstance(l,list) else next(v for v in l.values() if isinstance(v,list))
print(sum(1 for e in es if e.get('kind')=='supply' and e['data'].get('shop')=='yeonsong2' and e['ts']>$T0-1500))" 2>/dev/null || echo 0)
  echo "$(date '+%F %T') sent=$sent ledger_supplies=$got"
  if [ "$sent" -gt $((got+3)) ]; then bad=$((bad+1)); else bad=0; fi
  if [ "$bad" -ge 2 ]; then echo "$(date '+%F %T') BREAKER: $sent payments but $got supplies twice in a row - killing the kit"; kill "$(cat "$HERE/kit.pid")"; exit 1; fi
done
