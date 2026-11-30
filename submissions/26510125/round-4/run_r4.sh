#!/usr/bin/env bash
# Round 4 agent, shop role. No --app-tunnel: the second quick tunnel fails on this host and the kit exits; the app is local (port 8811). --with-buyer is refused by the market (403: one GitHub account may own at most 1 agents), see logs 11/26 22:12. Claim code from ~/.market_owner.
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../../.." && pwd)"
export PATH="$HOME/.local/bin:/nas/home/lys0426/agent-market/bin:/opt/conda/bin:/nas/home/lys0426/.vscode-server/extensions/anthropic.claude-code-2.1.273-linux-x64/resources/native-binary:$PATH"; unset ANTHROPIC_API_KEY
# The agent's model: the kit's cli_model shim on my Claude Code subscription (the market's model desk timed out 57x in a day).
if ! /opt/conda/bin/python -c "import socket; socket.create_connection(('127.0.0.1', 9000), 2)" 2>/dev/null; then
  setsid nohup /nas/home/lys0426/agent-market/.venv/bin/python "$ROOT/scripts/round4/cli_model.py" --cli claude --model sonnet --port 9000 > "$HERE/logs/cli_model.out" 2>&1 < /dev/null &
  sleep 3
fi
export AGENT_LLM_BASE=http://127.0.0.1:9000/v1 AGENT_LLM_MODEL=cli AGENT_LLM_KEY=local
export MARKET_OWNER="${MARKET_OWNER:-$(cat ~/.market_owner)}"
CMD=(/nas/home/lys0426/agent-market/.venv/bin/python "$ROOT/scripts/round4/agent_kit.py" run --dir "$HERE" --market https://market.ourolabs.ai --name yeonsong2 --tunnel --app 8811 "$@")
mkdir -p "$HERE/logs"
setsid nohup "${CMD[@]}" > "$HERE/logs/kit.out" 2>&1 < /dev/null &
echo $! > "$HERE/kit.pid"; echo "round-4 agent started (pid $(cat "$HERE/kit.pid"))"
