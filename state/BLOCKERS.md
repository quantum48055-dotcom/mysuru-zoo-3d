# Blockers

| Loop | Blocker | Alternative tried | Fallback in use | Who can clear it |
|---|---|---|---|---|
| 1 | download.blender.org is not reachable from the loop machine (network policy) | pip `bpy==5.3.1` (works) | `.venv` with pip bpy; scripts/bootstrap.sh still tries the official build first | The user, by allowing download.blender.org in the environment's network settings (optional; bpy is enough) |
| 1 | Playwright Chromium download blocked (Playwright CDN not reachable; no browser preinstalled) | npm-packaged Chromium; that install was not permitted on this machine | `eval/run_eval.py` checks G2 statically (JS syntax, import map, config references, glTF validation) and estimates draw calls and triangles from the GLB; no viewer screenshots | The user, by allowing the Playwright browser download host in the environment's network settings |
| 1 | cdn.jsdelivr.net not reachable | three.js from the npm registry | three.js r187 vendored into `web/vendor/three/` | Nobody needs to; vendoring also makes the viewer work offline |
| 1 | Pushing tags (`loop-NN`) and `loop-NN` branches is refused by the git proxy; only `main` and `claude/project-thread-hepk2e` accept pushes | Pushed the tag and branch separately (refused) | `loop-NN` branches stay local to each run; kept loops are recorded as commit SHAs in `STATE.json` `kept_commits` (`last_kept.commit`, `best.commit`) instead of tags | The user, if they want real tags (not needed for the run) |
