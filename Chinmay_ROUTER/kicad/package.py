"""Makes dist/staged-router-kicad.zip for KiCad's Plugin and Content Manager (Install from File). Run `node build.js` first."""
import json
import os
import zipfile

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(R, "kicad", "staged_router")
meta = {
    "$schema": "https://go.kicad.org/pcm/schemas/v1",
    "name": "Staged router",
    "description": "Routes a board stage by stage, with voltage drop, heat, impedance and crosstalk checks",
    "description_full": "Power, high speed lanes, high speed pairs, differential, single ended. Stop after any stage, work by hand, carry on. Hand-made tracks stay as they are and are checked too.",
    "identifier": "com.github.enpeasant-09.staged-router",
    "type": "plugin",
    "author": {"name": "enpeasant-09", "contact": {"web": "https://github.com/enpeasant-09/ee-design-building-blocks"}},
    "license": "unrestricted",
    "resources": {},
    "versions": [{"version": "0.1.0", "status": "testing", "kicad_version": "9.0"}],
}
out = os.path.join(R, "dist", "staged-router-kicad.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("metadata.json", json.dumps(meta, indent=2))
    for f in sorted(os.listdir(P)):
        if f.endswith((".py", ".png")):
            z.write(os.path.join(P, f), "plugins/" + f)
    z.write(os.path.join(R, "simbench", "bridge.py"), "plugins/bridge.py")
    z.write(os.path.join(R, "dist", "autorouter.html"), "plugins/autorouter.html")
    z.write(os.path.join(P, "icon64.png"), "resources/icon.png") if os.path.exists(os.path.join(P, "icon64.png")) else None
print(out, os.path.getsize(out) // 1024, "kB")
