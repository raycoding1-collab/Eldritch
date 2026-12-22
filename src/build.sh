#!/usr/bin/env bash
# Rebuilds everything from the CC0 base anatomy. Needs Blender 5.1, python3 with numpy scipy pillow OpenEXR opencolorio.
#   ELD_HBM = path to human_base_meshes_bundle.blend (Blender Studio, v1.4.1)      ELD_WORK = cache folder (default .work)
set -e; cd "$(dirname "$0")/.."; mkdir -p "${ELD_WORK:-.work}/tex"; W="${ELD_WORK:-.work}"; bl(){ blender -b "$@"; }
bl --factory-startup -P src/01_export_anatomy.py -- male; bl --factory-startup -P src/01_export_anatomy.py -- female; bl --factory-startup -P src/01b_export_skeleton.py
python3 src/02_sculpt.py 2; python3 src/02_sculpt.py 3            # starve, seal, unhinge
python3 src/04_throat.py                                          # teeth and the eye
bl --factory-startup -P src/05b_blanket.py                        # cloth simulation
python3 src/03_pose.py 3 2; python3 src/04b_hair.py; python3 src/04c_roots.py
for w in left back right ceil; do python3 src/05_textures.py $w & done; wait
bl --factory-startup -P src/06_scene.py                           # -> scene.blend
bl "$W/scene.blend" -P src/07_render.py -- hero "$W/final_hero.exr" 2400 1600 150 0 thr=.012
# real-time version
bl "$W/scene.blend" -P src/09_lod.py
for s in "head 2048 4" "rear 2048 4" "blanket 2048 4" "eye 1024 8" "body 4096 2" "shell 4096 2" "props 4096 2"; do bl "$W/web.blend" -P src/10_bake.py -- maps $s; done
bl "$W/web.blend" -P src/10_bake.py -- vcol; bl "$W/web.blend" -P src/10_bake.py -- pano
bl "$W/web.blend" -P src/10_bake.py -- light LAMP 96 1536; bl "$W/web.blend" -P src/10_bake.py -- light MOON 96 1536
bl "$W/web.blend" -P src/11_dump.py; python3 src/12_pack.py
