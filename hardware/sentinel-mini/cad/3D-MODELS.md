# 3D model notes

The main PCB now references project-local files under models/. U1 (nRF9151), U2 (MAX-M10S), U3 (BQ24074) and J2 (SIM8060 with a card silhouette) use simplified visualization bodies generated for this project. Body heights, shell details, markings and SIM mechanics are approximate. These shapes are unsuitable for manufacturing clearance approval. Obtain supplier mechanical models before enclosure release.

Other models were copied from the installed KiCad 10 library. KiCad library attribution and license information is available at https://www.kicad.org/libraries/license/ . The four simplified models and battery model were authored for this project.

Open sentinel-mini.kicad_pcb for the populated PCB view. Open assembly-study-DO-NOT-MANUFACTURE.kicad_pcb for a separate exploded study with a 29 x 36 x 4.75 mm battery silhouette raised 12 mm above the board. Battery position is illustrative. It has no modeled harness, antennas or enclosure and does not define a finished mechanical assembly. The regular manufacturing export script targets sentinel-mini.kicad_pcb only.

Reload the board from disk in KiCad to see changes. An already open editor can retain an older copy. Preserve any unsaved personal edits before reloading.

Regenerating build_design.py replaces the board and its model references. Preserve this reviewed board before regeneration and reapply the visualization setup afterward.
