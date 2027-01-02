#!/usr/bin/env bash
# shoot.sh PLANFOLDER RUNFOLDER SHOT OUT.jpg [RAYS] [MORE]   new sky, then the darkroom; MORE is JSON that goes over the usual settings
set -eu
here=$(cd "$(dirname "$0")" && pwd); plan=$1 run=$2 shot=$3 out=$4 rays=${5:-1} more=${6:-"{}"}
wide=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['wide'])" "$run/$shot/shot.json")
[ -n "${KEEP:-}" ] && [ -f "$run/$shot/behind.raw" ] || python3 "$here/heaven.py" "$plan" "$shot" "$run/$shot" "$wide" "$rays"
base='{"rooms":2.0,"sky_light":7,"key":1.6,"neon":1.7,"lamps":9,"beam":0,"haze":0.0026,"glowing":0.5,"expose":1.2,"contrast":1.29,"motes":0,"stream":false,"heaven":1.9,"mist":[0.036,0.050,0.084],"grain":0.6}'
# the wide views show more of the evening sky on the walls, and more air between near and far; the streets a little
case $shot in city|tower|heli) look='{"sky_light":14,"key":4.5,"rooms":1.8,"expose":1.15,"contrast":1.24,"haze":0.0034}';; cafe|walk|street|fall|pad) look='{"sky_light":10,"key":2.6,"contrast":1.26}';; *) look='{}';; esac
node "$here/develop.mjs" "$plan" "$run/$shot" "$out" "$(python3 -c "import json,sys; print(json.dumps({k: v for x in sys.argv[1:] for k, v in json.loads(x).items()}))" "$base" "$look" "$more")" | cut -c1-70
