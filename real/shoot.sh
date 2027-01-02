#!/usr/bin/env bash
# shoot.sh PLANFOLDER RUNFOLDER SHOT OUT.jpg [RAYS] [MORE]   new sky, then the darkroom; MORE is JSON that goes over the usual settings
set -eu
here=$(cd "$(dirname "$0")" && pwd); plan=$1 run=$2 shot=$3 out=$4 rays=${5:-1} more=${6:-"{}"}
wide=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['wide'])" "$run/$shot/shot.json")
[ -n "${KEEP:-}" ] && [ -f "$run/$shot/behind.raw" ] || python3 "$here/heaven.py" "$plan" "$shot" "$run/$shot" "$wide" "$rays"
base='{"rooms":2.0,"sky_light":3.6,"key":1.6,"neon":0.9,"lamps":12,"beam":0,"haze":0.0026,"glowing":0.5,"expose":1.25,"contrast":1.36,"motes":0,"stream":false,"heaven":1.9,"mist":[0.036,0.050,0.084],"grain":0.6}'
node "$here/develop.mjs" "$plan" "$run/$shot" "$out" "$(python3 -c "import json,sys; print(json.dumps({**json.loads(sys.argv[1]), **json.loads(sys.argv[2])}))" "$base" "$more")" | cut -c1-70
