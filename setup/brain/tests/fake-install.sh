#!/bin/bash
# The memory pieces on a fresh, made-up install: a throwaway home folder with a small NeoCortex built
# from the kit's template (one area with a few notes), a brain built by graphify's own builder, and
# the memory, guards, defaults, backup and distill setup steps run through setup.sh, twice. Nothing of
# the real home is read or changed, no night job is loaded, nothing is pushed anywhere, and no AI usage
# is spent (the distiller's model is a stand-in).
#
#   bash setup/brain/tests/fake-install.sh [--keep]     a Mac with graphify installed (uv tool graphifyy)
#
# It proves, and prints PASS or FAIL for each:
#   1. the recall hook, run as the agent app runs it, names a seeded note for a matching prompt, and
#      prints nothing for junk
#   2. the brain tool registered for the agent app answers query_graph over stdio (graphify's own
#      server when graphify has its mcp package, and the built-in one)
#   3. a chat saved by the reply hook becomes a dated note in the right area, the password masked
#   4. a prompt with a rule's trigger words gets that rule card
#   5. running the steps a second time changes nothing, and a hook the person had before is kept
#   6. the guards, run as the agent app runs them: each gate denies its bad call and allows a normal
#      one, the reply check sends a long last line back and passes a short one, the reply rules come
#      back after a chat is shortened, the ask gate blocks a needless question
#   7. the talk style and the settings defaults land, and a setting the person had is kept
#   8. the backup question: no answer asks, "no" does nothing, "yes" without GitHub skips plainly
#   9. the session board hook lands in both apps and fills the /clearable board; the phone pings are on;
#      Codex gets the status line inside the person's own [tui] table, and a status line they had is kept
#  10. the upkeep jobs: their job files are written (not loaded), and their self-tests pass
#  11. the voice question: no answer asks (and names the download size), "no" does nothing, "yes" (with
#      stand-in installers, nothing downloaded) installs, starts both services and adds the voice tool
set -u
KIT="$(cd "$(dirname "$0")/../../.." && pwd)"
SETUP="$KIT/setup/setup.sh"
TESTS="$KIT/setup/brain/tests"
REAL_HOME="$HOME"
GPY="${GRAPHIFY_PYTHON:-$REAL_HOME/.local/share/uv/tools/graphifyy/bin/python}"
[ -x "$GPY" ] || { echo "graphify is not installed here ($GPY); set GRAPHIFY_PYTHON"; exit 2; }

T="$(mktemp -d "${TMPDIR:-/tmp}/nc-fake-install.XXXXXX")"
export HOME="$T/home" NEOCORTEX_HOME="$T/home/.neocortex" NEOCORTEX_ESTATE="$T/home/NeoCortex"
export NEOCORTEX_NO_LAUNCHD=1 NEOCORTEX_DISTILL_LABEL=com.neocortex.fake-install-distill NEOCORTEX_NO_OPEN=1
export NEOCORTEX_BACKUP_LABEL=com.neocortex.fake-install-backup NEOCORTEX_GH="$T/no-gh-here"
export NEOCORTEX_UPKEEP_LABEL_PREFIX=com.neocortex.fake-install-upkeep- NEOCORTEX_DONE_PING=off
unset NEOCORTEX_DISTILL NEOCORTEX_DISTILL_RUN NEOCORTEX_BACKUP NEOCORTEX_VOICE CLAUDECODE CLAUDE_CODE_ENTRYPOINT T3CODE_HOME GH_TOKEN GITHUB_TOKEN
# The real home's own tools folder is taken off PATH, so no step can find (and change) a tool installed there.
PATH=$(printf '%s' "$PATH" | tr ':' '\n' | grep -vx "$REAL_HOME/.local/bin" | paste -sd: -); export PATH
E="$NEOCORTEX_ESTATE"
fails=0
pass() { echo "PASS  $*"; }
bad() { echo "FAIL  $*"; fails=$((fails + 1)); }
cleanup() { [ "${1:-}" = --keep ] && echo "kept: $T" || rm -rf "$T"; }

# ---- a fresh install: the template, one area with notes, a hook the person already had
mkdir -p "$HOME/.claude" "$HOME/.codex" "$E"
git -C "$E" init -q -b main
for f in CLAUDE.md CONTEXT.md ICM-CONVENTIONS.md .graphifyignore; do cp "$KIT/template/$f" "$E/$f"; done
for a in acme general personal system; do cp -R "$KIT/template/_template-organ" "$E/$a"; done
cat > "$E/manifest.json" <<EOF
{"owner": "Pat Example", "skeletonRoot": "$E", "domainFolders": ["acme", "general", "personal", "system"]}
EOF
cat > "$E/acme/knowledge/2026-01-05-wholesale-pricing.md" <<'EOF'
# Acme wholesale pricing decision

Acme moved wholesale buyers to the Blue plan on 2026-01-05. Sam Lee approved it.
EOF
cat > "$E/acme/knowledge/2026-01-12-supplier-switch.md" <<'EOF'
# Acme supplier switch to Northwind

Acme switched its paper supplier to Northwind. Sam Lee signed the contract.
EOF
cat > "$E/acme/knowledge/2026-01-20-hiring.md" <<'EOF'
# Acme hired a support lead

Dana joined Acme as the support lead.
EOF
echo '{"hooks":{"UserPromptSubmit":[{"hooks":[{"type":"command","command":"echo my-own-hook"}]}],"Stop":[{"hooks":[{"type":"command","command":"echo my-own-stop"}]}],"PreToolUse":[{"matcher":"Bash","hooks":[{"type":"command","command":"echo my-own-guard"}]}]},"env":{"ENABLE_TOOL_SEARCH":"false"},"agentPushNotifEnabled":false}' > "$HOME/.claude/settings.json"
echo '{"hooks":{"UserPromptSubmit":[{"matcher":"","hooks":[{"type":"command","command":"echo my-codex-hook"}]}]}}' > "$HOME/.codex/hooks.json"
printf 'model = "their-model"\n\n[tui]\nanimations = false\n' > "$HOME/.codex/config.toml"
mkdir -p "$NEOCORTEX_HOME"
echo "{\"kit\":\"$KIT\",\"estate\":\"$E\",\"ai\":\"claude\",\"steps\":{}}" > "$NEOCORTEX_HOME/setup-state.json"

# ---- the brain, built by graphify's own builder from an extraction (what the skill's readers write)
mkdir -p "$E/graphify-out"
printf '%s' "$GPY" > "$E/graphify-out/.graphify_python"
( cd "$E" && "$GPY" - <<'PY'
import json, re
from pathlib import Path
from graphify.build import build_from_json
from graphify.cluster import cluster
from graphify.export import to_json
nodes, edges = [], []
sam = {"id": "sam_lee", "label": "Sam Lee", "file_type": "document", "source_file": "acme/knowledge/2026-01-05-wholesale-pricing.md", "source_location": "L3"}
nodes.append(sam)
for p in sorted(Path("acme/knowledge").glob("2026-*.md")):
    rel = str(p)
    title = p.read_text().splitlines()[0].lstrip("# ").strip()
    nid = re.sub(r"[^a-z0-9]+", "_", p.stem.lower())
    nodes.append({"id": nid, "label": title, "file_type": "document", "source_file": rel, "source_location": "L1"})
    if "Sam Lee" in p.read_text():
        edges.append({"source": "sam_lee", "target": nid, "relation": "references", "confidence": "EXTRACTED",
                      "confidence_score": 1.0, "source_file": rel, "weight": 1.0})
G = build_from_json({"nodes": nodes, "edges": edges, "hyperedges": [], "input_tokens": 0, "output_tokens": 0})
to_json(G, cluster(G), "graphify-out/graph.json")
print("brain: %d nodes, %d edges" % (G.number_of_nodes(), G.number_of_edges()))
PY
) || { echo "graphify could not build the brain"; cleanup; exit 1; }

hashes() { cat "$HOME/.claude/settings.json" "$HOME/.claude.json" "$HOME/.codex/hooks.json" "$HOME/.codex/config.toml" \
  "$E/system/references/rule-cards.md" "$E/system/references/reply-contract.md" "$E/.gitignore" \
  "$HOME/.claude/output-styles/plain-words.md" "$NEOCORTEX_HOME/wired.json" "$NEOCORTEX_HOME/upkeep.json" \
  "$HOME"/Library/LaunchAgents/com.neocortex.fake-install-upkeep-*.plist 2>/dev/null | shasum -a 256 | cut -c1-16; }
hook_cmd() {  # the command the agent app runs for one of our hooks, read from its settings
  /usr/bin/python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print([h["command"] for g in s["hooks"][sys.argv[2]] for h in g["hooks"] if "neocortex-"+sys.argv[4]+" "+sys.argv[3] in h["command"]][0])' "$HOME/.claude/settings.json" "$1" "$2" "${3:-memory}"
}
deny_of() { /usr/bin/python3 -c 'import json,sys; t=sys.stdin.read().strip(); print(json.loads(t)["hookSpecificOutput"]["permissionDecision"] if t else "allow")'; }

# ---- the steps, as finish-setup runs them
echo "== memory step"
bash "$SETUP" --step memory --json
echo "== distill step, no answer yet"
bash "$SETUP" --step distill --json; [ $? = 3 ] && pass "distill asks first (needs-you), off by default" || bad "distill did not ask first"
[ "$(/bin/bash "$KIT/setup/memory.sh" wire status export | /usr/bin/python3 -c 'import json,sys; print(json.load(sys.stdin)["export"]["claude"])')" = False ] \
  && pass "the chat saver is not wired before a yes" || bad "the chat saver was wired without a yes"
echo "== distill step, yes"
NEOCORTEX_DISTILL=on bash "$SETUP" --step distill --json
echo "== guards and defaults steps"
bash "$SETUP" --step guards --json; [ $? = 0 ] && pass "the guards step ran" || bad "the guards step failed"
bash "$SETUP" --step defaults --json; [ $? = 0 ] && pass "the defaults step ran" || bad "the defaults step failed"

# 8. the backup question
echo "== backup step, no answer yet"
bash "$SETUP" --step backup --json; [ $? = 3 ] && pass "8. backup asks first (needs-you), off by default" || bad "8. backup did not ask first"
echo "== backup step, no"
NEOCORTEX_BACKUP=off bash "$SETUP" --step backup --json
[ ! -e "$NEOCORTEX_HOME/backup.json" ] && [ ! -e "$HOME/Library/LaunchAgents/com.neocortex.fake-install-backup.plist" ] \
  && [ -z "$(git -C "$E" for-each-ref refs/neocortex)" ] && pass "8. 'no' does nothing (no settings, no job, no copy)" || bad "8. 'no' left something behind"
echo "== backup step, yes, but GitHub is not set up"
ob=$(NEOCORTEX_BACKUP=on bash "$SETUP" --step backup --json); echo "$ob"
echo "$ob" | grep -q '"state":"skipped"' && echo "$ob" | grep -q 'GitHub is not set up on this Mac' \
  && [ ! -e "$HOME/Library/LaunchAgents/com.neocortex.fake-install-backup.plist" ] \
  && pass "8. 'yes' without GitHub says so plainly and skips" || bad "8. 'yes' without GitHub did not skip plainly"
NEOCORTEX_BACKUP=off bash "$SETUP" --step backup --json >/dev/null

# 10. the upkeep jobs
echo "== upkeep step"
bash "$SETUP" --step upkeep --json; [ $? = 0 ] && pass "10. the upkeep step ran" || bad "10. the upkeep step failed"
n=$(ls "$HOME"/Library/LaunchAgents/com.neocortex.fake-install-upkeep-*.plist 2>/dev/null | wc -l | tr -d ' ')
[ "$n" = 3 ] && grep -q 'neocortex-upkeep' "$HOME/Library/LaunchAgents/com.neocortex.fake-install-upkeep-reap.plist" \
  && [ -L "$NEOCORTEX_HOME/bin/neocortex-upkeep" ] && pass "10. three upkeep job files written (not loaded in this test)" || bad "10. upkeep job files ($n)"
/bin/bash "$KIT/setup/upkeep.sh" jobs off caches >/dev/null && bash "$SETUP" --step upkeep --json | grep -q '"state":"skipped"' \
  && [ ! -e "$HOME/Library/LaunchAgents/com.neocortex.fake-install-upkeep-caches.plist" ] \
  && pass "10. a job the person switched off stays off when the step runs again" || bad "10. a switched-off job came back"
/bin/bash "$KIT/setup/upkeep.sh" jobs on caches >/dev/null

# 11. the voice question, with stand-in installers (nothing is downloaded)
echo "== voice step, no answer yet"
ov=$(bash "$SETUP" --step voice --json); rc=$?; echo "$ov"
[ $rc = 3 ] && echo "$ov" | grep -q '3.5 GB' && pass "11. voice asks first and says the download size" || bad "11. voice did not ask first ($rc)"
echo "== voice step, no"
NEOCORTEX_VOICE=off bash "$SETUP" --step voice --json
! grep -qs voicemode "$HOME/.claude.json" "$HOME/.codex/config.toml" && pass "11. 'no' adds nothing" || bad "11. 'no' added the voice tool"
mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/uv" <<EOF
#!/bin/bash
echo "uv \$*" >> "$T/voice-calls.log"
[ "\$1 \$2" = "tool install" ] || exit 0
printf '#!/bin/bash\necho "voicemode \$*" >> "$T/voice-calls.log"\n' > "$HOME/.local/bin/voicemode"
chmod +x "$HOME/.local/bin/voicemode"
EOF
chmod +x "$HOME/.local/bin/uv"
echo "== voice step, yes"
NEOCORTEX_VOICE=on bash "$SETUP" --step voice --json; rc=$?
cat "$T/voice-calls.log"
[ $rc = 0 ] && grep -q 'uv tool install voice-mode==' "$T/voice-calls.log" && grep -q 'voicemode service install whisper' "$T/voice-calls.log" \
  && grep -q 'voicemode service install kokoro' "$T/voice-calls.log" && grep -q 'voicemode service enable kokoro' "$T/voice-calls.log" \
  && grep -q '"voicemode"' "$HOME/.claude.json" && grep -q 'mcp_servers.voicemode' "$HOME/.codex/config.toml" \
  && pass "11. 'yes' installs the voice tool, its two services, and adds it to both apps" || bad "11. voice on ($rc)"

# 5. twice changes nothing; their hooks are kept
h1=$(hashes)
echo "== second run"
out2=$(bash "$SETUP" --step memory --json; NEOCORTEX_DISTILL=on bash "$SETUP" --step distill --json
       bash "$SETUP" --step guards --json; bash "$SETUP" --step defaults --json; NEOCORTEX_BACKUP=off bash "$SETUP" --step backup --json
       bash "$SETUP" --step upkeep --json; NEOCORTEX_VOICE=on bash "$SETUP" --step voice --json)
echo "$out2"
h2=$(hashes)
[ "$h1" = "$h2" ] && pass "5. a second run changed no file ($h1)" || bad "5. a second run changed files ($h1 -> $h2)"
[ "$(echo "$out2" | grep -c '"state":"skipped"')" = 7 ] && pass "5. all seven steps report already set up" || bad "5. a step ran again"
grep -q 'echo my-own-hook' "$HOME/.claude/settings.json" && grep -q 'echo my-own-stop' "$HOME/.claude/settings.json" \
  && grep -q 'echo my-own-guard' "$HOME/.claude/settings.json" \
  && grep -q 'echo my-codex-hook' "$HOME/.codex/hooks.json" && grep -q 'their-model' "$HOME/.codex/config.toml" \
  && [ "$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["env"]["ENABLE_TOOL_SEARCH"])' "$HOME/.claude/settings.json")" = false ] \
  && pass "5. the hooks and settings the person had are kept" || bad "5. a pre-existing hook or setting was lost"

# 6. the guards, through the exact commands wired into the agent app
GATES=$(hook_cmd PreToolUse gates guards); ASK=$(hook_cmd PreToolUse ask guards); LINT=$(hook_cmd Stop lint guards)
REIN=$(hook_cmd SessionStart reinject guards)
APP='application "Mess''ages"'; HK="hai""ku"; ACT="acti""vate"
g() { /usr/bin/python3 -c 'import json,sys; print(json.dumps({"tool_name": sys.argv[1], "tool_input": json.loads(sys.argv[2]), "cwd": sys.argv[3]}))' "$1" "$2" "$E" | /bin/bash -c "$GATES" | deny_of; }
cmdj() { /usr/bin/python3 -c 'import json,sys; print(json.dumps({"command": sys.argv[1]}))' "$1"; }
[ "$(g Bash "$(cmdj "osascript -e 'tell $APP to send \"hi\" to buddy \"+15550100\"'")")" = deny ] \
  && [ "$(g Bash "$(cmdj 'ls -la')")" = allow ] && pass "6. the message gate denies a scripted text and allows ls" || bad "6. message gate"
[ "$(g Bash "$(cmdj 'open ~/Desktop/report.pdf')")" = deny ] && [ "$(g Bash "$(cmdj 'git log --oneline -3')")" = allow ] \
  && pass "6. the open gate denies opening a file on the screen" || bad "6. open gate"
[ "$(g Bash "$(cmdj "osascript -e 'tell application \"Finder\" to $ACT'")")" = deny ] \
  && [ "$(g Bash "$(cmdj "osascript -e 'tell application \"Finder\" to get name of every window'")")" = allow ] \
  && pass "6. the focus gate denies taking the front window and allows a read" || bad "6. focus gate"
AGJ="{\"model\": \"$HK\", \"prompt\": \"x\"}"   # a variable: bash 3.2 splits nested quotes in $( )
[ "$(g Agent "$AGJ")" = deny ] && [ "$(g Agent '{"model": "sonnet", "prompt": "x"}')" = allow ] \
  && pass "6. the model gate denies the cheapest model and allows Sonnet" || bad "6. model gate"
a1=$(printf '%s' '{"tool_name":"AskUserQuestion","tool_input":{"questions":[{"question":"Should I go ahead and run the tests?","header":"Tests","options":[{"label":"Yes","description":""},{"label":"No","description":""}],"multiSelect":false}]}}' | /bin/bash -c "$ASK" | deny_of)
a2=$(printf '%s' '{"tool_name":"AskUserQuestion","tool_input":{"questions":[{"question":"Which layout for the home page?","header":"Layout","options":[{"label":"Grid of cards","description":""},{"label":"One long list","description":""}],"multiSelect":false}]}}' | /bin/bash -c "$ASK" | deny_of)
[ "$a1" = deny ] && [ "$a2" = allow ] && pass "6. the ask gate blocks a needless question and allows a real choice" || bad "6. ask gate ($a1, $a2)"
LONGL="I looked at every file in the folder and fixed the three broken links in the notes about the spring plan and the budget, and the checker now passes on all of them."
printf '{"last_assistant_message":"Done.\\n%s","stop_hook_active":false}' "$LONGL" | CLAUDE_CODE_ENTRYPOINT=t3-code /bin/bash -c "$LINT" 2>/dev/null; l1=$?
printf '{"last_assistant_message":"%s\\nFixed 3 links; nothing needed from you.","stop_hook_active":false}' "$LONGL" | CLAUDE_CODE_ENTRYPOINT=t3-code /bin/bash -c "$LINT"; l2=$?
[ $l1 = 2 ] && [ $l2 = 0 ] && pass "6. the reply check sends a long last line back and passes a short one" || bad "6. reply check ($l1, $l2)"
r=$(echo '{"hook_event_name":"SessionStart","source":"compact"}' | /bin/bash -c "$REIN")
echo "$r" | head -2
echo "$r" | grep -q 'The last line is the reply.' && [ -f "$E/system/references/reply-contract.md" ] \
  && pass "6. the reply rules come back after the chat is shortened (from the folder's copy)" || bad "6. reinject"
CG=$(/usr/bin/python3 -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))))' "$HOME/.codex/hooks.json")
echo "$CG" | grep -q 'neocortex-guards gates --codex' && echo "$CG" | grep -q 'PostCompact' && echo "$CG" | grep -q 'neocortex-guards lint' \
  && pass "6. Codex has the gates, the reply check and the rules after shortening" || bad "6. Codex guards missing"

# 7. the talk style and the settings defaults
ST=$(/usr/bin/python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); e=s.get("env",{}); print(s.get("outputStyle"), e.get("CLAUDE_CODE_DISABLE_AUTO_MEMORY"), e.get("ANTHROPIC_DEFAULT_HAIKU_MODEL"), e.get("ANTHROPIC_SMALL_FAST_MODEL"), "statusLine" in s, s.get("skillOverrides",{}).get("hyperframes"))' "$HOME/.claude/settings.json")
echo "$ST"
[ "$ST" = "Plain words 1 claude-sonnet-5-5 claude-sonnet-5-5 True name-only" ] && [ -f "$HOME/.claude/output-styles/plain-words.md" ] \
  && pass "7. the talk style, memory off, Sonnet for small jobs, the status line and the short skill list landed" || bad "7. settings defaults"
SL=$(echo '{"model":{"display_name":"Opus"},"context_window":{"used_percentage":40},"rate_limits":{"five_hour":{"used_percentage":10}}}' | /bin/bash -c "$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["statusLine"]["command"])' "$HOME/.claude/settings.json")")
[ "$SL" = "Opus | chat 40% full | 5h: 10%" ] && pass "7. the status line reads its payload ($SL)" || bad "7. status line: $SL"

# 9. the session board, the phone pings, the Codex status line
BOARD=$(hook_cmd Stop board guards)
printf '{"hook_event_name":"Stop","session_id":"b0a4d-1","cwd":"%s","last_assistant_message":"Done.\\nFixed the links; nothing needed from you."}' "$E" | /bin/bash -c "$BOARD"
BS=$(/usr/bin/python3 "$KIT/skills/clearable/scripts/session-state.py" --board --all 2>&1); echo "$BS" | head -4
grep -q 'b0a4d-1' "$HOME/.claude/run/session-state.json" 2>/dev/null && echo "$BS" | grep -q 'Fixed the links' \
  && echo "$CG" | grep -q 'neocortex-guards board' \
  && pass "9. the session board hook is wired in both apps and fills the /clearable board" || bad "9. session board"
NT=$(/usr/bin/python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print(s.get("inputNeededNotifEnabled"), s.get("agentPushNotifEnabled"))' "$HOME/.claude/settings.json")
[ "$NT" = "True False" ] && pass "9. the phone ping is on and the person's own 'off' is kept ($NT)" || bad "9. notification switches: $NT"
grep -q '^status_line = \["model-with-reasoning", "context-used", "five-hour-limit"\]' "$HOME/.codex/config.toml" \
  && grep -q '^animations = false' "$HOME/.codex/config.toml" && [ "$(grep -c '^\[tui\]' "$HOME/.codex/config.toml")" = 1 ] \
  && pass "9. Codex has the status line inside the person's own [tui] table" || bad "9. Codex status line"
H2="$T/home2"; mkdir -p "$H2/.codex"; printf '[tui]\nstatus_line = ["git-branch"]\n' > "$H2/.codex/config.toml"
HOME="$H2" NEOCORTEX_HOME="$H2/.neocortex" /usr/bin/python3 "$KIT/setup/brain/wire.py" on statusline >/dev/null
[ "$(cat "$H2/.codex/config.toml")" = "$(printf '[tui]\nstatus_line = ["git-branch"]')" ] \
  && pass "9. a Codex status line the person set is kept" || bad "9. a Codex status line the person set was changed"

# 1. recall, through the exact command wired into the agent app
RECALL=$(hook_cmd UserPromptSubmit recall)
r1=$(printf '{"hook_event_name":"UserPromptSubmit","prompt":"what was the Acme wholesale pricing decision?","cwd":"%s"}' "$E" | /bin/bash -c "$RECALL")
echo "$r1"
echo "$r1" | grep -q '\[Recall\]' && echo "$r1" | grep -q 'acme/knowledge/2026-01-05-wholesale-pricing.md' \
  && pass "1. recall names the seeded note" || bad "1. recall did not name the seeded note"
r2=$(printf '{"prompt":"ok cool go ahead","cwd":"%s"}' "$E" | /bin/bash -c "$RECALL"; printf '{"prompt":"zxqv blorp"}' | /bin/bash -c "$RECALL"; echo 'not json' | /bin/bash -c "$RECALL")
[ -z "$r2" ] && pass "1. recall prints nothing for junk" || bad "1. recall printed for junk: $r2"

# 2. the brain tool, through the command registered for the agent app
MCP_ARGS=$(/usr/bin/python3 -c 'import json,sys; s=json.load(open(sys.argv[1]))["mcpServers"]["graphify-brain"]; print(" ".join([s["command"]]+s["args"]))' "$HOME/.claude.json")
a1=$(/usr/bin/python3 "$TESTS/mcp_ask.py" query_graph '{"question":"Acme supplier switch Northwind"}' -- $MCP_ARGS)
echo "$a1" | cut -c1-400
echo "$a1" | grep -q '"tools": \[[^]]*"query_graph"' && echo "$a1" | grep -qi 'northwind' \
  && pass "2. the registered brain tool answers query_graph ($(echo "$a1" | /usr/bin/python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["server"]["name"], len(d["tools"]), "tools")'))" \
  || bad "2. the registered brain tool did not answer"
a2=$(/usr/bin/python3 "$TESTS/mcp_ask.py" query_graph '{"question":"Acme supplier switch Northwind"}' -- $MCP_ARGS --fallback)
echo "$a2" | grep -qi 'northwind' && pass "2. the built-in brain server answers too" || bad "2. the built-in brain server did not answer"
grep -q 'graphify-brain' "$HOME/.codex/config.toml" && pass "2. the brain tool is registered for Codex" || bad "2. no brain tool for Codex"

# 4. rule cards, through the wired command
CARDS=$(hook_cmd UserPromptSubmit cards)
c1=$(printf '{"prompt":"remember this for next time: invoices go out on Fridays","cwd":"%s"}' "$E" | /bin/bash -c "$CARDS")
echo "$c1" | cut -c1-200
echo "$c1" | grep -q 'Rules for this task: Filing:' && pass "4. a trigger word brings its rule card" || bad "4. no rule card"
[ -z "$(printf '{"prompt":"what is the weather"}' | /bin/bash -c "$CARDS")" ] && pass "4. no card for an unrelated prompt" || bad "4. a card fired on an unrelated prompt"
[ -f "$E/system/references/working-rules/README.md" ] && pass "4. the working-rules folder is in place" || bad "4. no working-rules folder"

# 3. a chat -> _harvest -> a dated note in the right area, the password masked
EXPORT=$(hook_cmd Stop export)
TR="$HOME/.claude/projects/fake/f00dcafe-1111.jsonl"; mkdir -p "$(dirname "$TR")"
PW="Zq""x9""58!"
/usr/bin/python3 - "$TR" "$PW" <<'PY'
import json, sys
rows = [{"type": "user", "timestamp": "2026-01-25T15:00:00Z", "message": {"role": "user", "content": "For Acme: we are moving the warehouse to Springfield in March, and the new alarm password is " + sys.argv[2] + "."}},
        {"type": "assistant", "timestamp": "2026-01-25T15:00:09Z", "message": {"role": "assistant", "content": [{"type": "text", "text": "Noted. Acme warehouse moves to Springfield in March. " + "I will keep that in mind for the move plan. " * 6}]}}]
open(sys.argv[1], "w").write("\n".join(json.dumps(r) for r in rows) + "\n")
PY
printf '{"hook_event_name":"Stop","session_id":"f00dcafe-1111","transcript_path":"%s","cwd":"%s/acme"}' "$TR" "$E" | /bin/bash -c "$EXPORT"
H=$(ls "$E"/_harvest/sessions/claude-session-*-f00dcafe.md 2>/dev/null | head -1)
[ -n "$H" ] && ! grep -q "$PW" "$H" && grep -q 'redacted-secret' "$H" && pass "3. the reply hook saved the chat to _harvest, password masked" || bad "3. the chat was not saved (or not masked)"
cat > "$T/model.py" <<'PY'
import re, sys
text = sys.stdin.read()
assert "ROUTING" in text and "acme" in text, "the prompt lacks the routing rules"
src = text.split("RAW INPUT:", 1)[1]
facts = [m.group(0).strip() for m in re.finditer(r"[^.:]*warehouse[^.]*\.", src)]
pw = re.findall(r"password is (\S+)", src)
print("@@@DOMAIN: acme\n## Decisions")
for f in dict.fromkeys(facts):
    print("- " + f)
print("- The alarm password is " + (pw[0] if pw else "unknown"))
PY
NEOCORTEX_DISTILL_CMD="/usr/bin/python3 $T/model.py" /bin/bash "$KIT/setup/memory.sh" distill --run
N=$(ls "$E"/acme/knowledge/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-distilled.md 2>/dev/null | head -1)
[ -n "$N" ] && echo "note: ${N#$E/}" && cat "$N"
[ -n "$N" ] && grep -q 'Springfield' "$N" && ! grep -q "$PW" "$N" && grep -q 'redacted-secret' "$N" \
  && pass "3. the chat became ${N#$E/}, password masked" || bad "3. no dated note in acme (or the password got through)"
[ -z "$(ls "$E"/general/knowledge/*-distilled.md 2>/dev/null)" ] && pass "3. nothing went to the wrong area" || bad "3. a note went to general"
grep -qx '_harvest/' "$E/.gitignore" && pass "3. _harvest/ is kept out of git" || bad "3. _harvest/ is not in .gitignore"
[ -f "$HOME/Library/LaunchAgents/com.neocortex.fake-install-distill.plist" ] && pass "3. the night distiller job file is written (not loaded in this test)" || bad "3. no night job file"

# the unit tests, on this machine
echo "== unit tests"
/bin/bash "$KIT/setup/memory.sh" test && pass "memory unit tests" || bad "memory unit tests"
/bin/bash "$KIT/setup/guards.sh" test && pass "guard and backup unit tests" || bad "guard and backup unit tests"
/bin/bash "$KIT/setup/upkeep.sh" test && pass "10. upkeep unit tests (leftover servers, T3 database, caches, jobs)" || bad "10. upkeep unit tests"

echo "== $([ $fails = 0 ] && echo ALL PASS || echo "$fails FAILED")"
cleanup "${1:-}"
exit $([ $fails = 0 ] && echo 0 || echo 1)
