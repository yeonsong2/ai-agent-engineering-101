#!/usr/bin/env bash
# circuit breaker: every 5 min for 2 h, if the kit has sent more payments than the ledger shows supplies for us (+1 in flight), kill the kit.
HERE="$(cd "$(dirname "$0")" && pwd)"; START=$(grep -n "agent_kit v5.3" "$HERE/logs/agent-kit.log" | tail -n 1 | cut -d: -f1); T0=$(date +%s)
for i in $(seq 1 24); do
  sleep 300
  sent=$(tail -n +"$START" "$HERE/logs/agent-kit.log" | grep -c '\[maroo\].*sent')
  got=$(/opt/conda/bin/python -c "
import json,urllib.request
l=json.load(urllib.request.urlopen('https://market.ourolabs.ai/api/ledger?after=-500',timeout=30)); es=l if isinstance(l,list) else next(v for v in l.values() if isinstance(v,list))
print(sum(1 for e in es if e.get('kind')=='supply' and e['data'].get('shop')=='yeonsong2' and e['ts']>$T0-800))" 2>/dev/null || echo 0)
  echo "$(date '+%F %T') sent=$sent ledger_supplies=$got"
  if [ "$sent" -gt $((got+1)) ]; then echo "$(date '+%F %T') BREAKER: $sent payments but $got supplies - killing the kit"; kill "$(cat "$HERE/kit.pid")"; exit 1; fi
done
