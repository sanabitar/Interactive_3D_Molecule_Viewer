# LAURA tests

| Layer | Command | Needs |
|---|---|---|
| Unit + regression (scientific core, parsers, session, shortcuts, framing) | `npm test` | Node 22 |
| Real-browser regression (Playwright for Python, Chromium) | `python3 tests/browser/run_browser_tests.py` | `pip install playwright && playwright install chromium` |
| Blender-script logic (mock `bpy`, NOT Blender) | `python3 tests/blender_mock_check.py` | Playwright |
| Import timing / limits | `PERF=1,100,500,2000 python3 tests/perf_import.py` | Playwright |
| Fixtures | `node tools/make_fixtures.mjs` (synthetic); `tools/fetch_real_fixtures.sh` (real RCSB entries, needs network) | |

**Shim mode (default):** the browser tests replace Three.js with `tests/browser/three_shim.js` when no CDN is reachable. DOM/CSS/JS/logic are real; 3D rendering, picking and GPU memory are **not** exercised.
Run with `--real-cdn` on a networked machine for the real engine. **Still required externally:** run `import_molecule.py` inside Blender; test with real RCSB fixtures.

## v2.0 layout
```
index.html           the page: markup only (open it directly, or use Run LAURA.bat)
css/                 9 stylesheets, loaded in a fixed order (later rules override earlier ones)
js/                  the application: classic scripts in a fixed load order (see docs/ARCHITECTURE.md)
  foundation/        constants, the molecule library, Core (parsers, bonds, analysis)
  viewer/            three.js scene, display options, build(), labels, picking, chains
  app/ tools/ ui/    loading, session, imports, export | analysis dialogs, 2D view, compare, help | panels, header, lightbox
  main.js            wiring and START-UP (loaded last)
  generated/         hydrogens.js, lonepairs.js, layout2d.js, labs.js: BUILT from src/ by tools/build_viewer.mjs (do not edit)
src/core/            pure logic (parsers, analysis, radii.mjs = vdW and covalent radii, labs' cores, layout2d.mjs = 2D structure diagrams, hydrogens.mjs = valence-based H placement, lonepairs.mjs = lone-pair counts and directions)
src/labs/            lab UIs: mirror, bond rotation (+ energy panel), sugar, chair, electron
tests/               *.test.mjs (npm test), helpers/, fixtures/, browser/ (Playwright), blender_mock_check.py, perf_import.py
tools/               build_viewer.mjs, make_fixtures.mjs, fetch_real_fixtures.sh
docs/                ARCHITECTURE.md, VERSION-*.md, MERGE_NOTES, readme updates, archive/
```
After editing `src/core/hydrogens.mjs`, `src/core/layout2d.mjs` or anything in `src/labs/`, run `npm run build` (`node tools/build_viewer.mjs`); `npm test` fails if a generated file is stale.
There is no bundler: `index.html` loads plain classic scripts, so it also works when opened from disk (file://). For the browser suite: `python3 tests/browser/run_browser_tests.py` (defaults to `file://` of `index.html`), or run `python3 -m http.server 8799` in the project root and set `LAURA_URL=http://127.0.0.1:8799/index.html`.

2D view: a generated structure diagram (rings as regular polygons, fused rings, zigzag chains, substituents outward; no stereochemistry; bridged/spiro systems and >80 heavy atoms fall back to the flat projection). The page's inlined copy of `layout2d.mjs` is checked by `tests/layout2d.test.mjs`.

Hydrogens (v2.0): hidden by default; **Show hydrogens** (Display Options), the H button and the H key show them as bonded spheres in 3D and as bonded H atoms in 2D (hidden, 2D writes OH, NH₂, NH₃⁺ on the atom). Hiding never removes them from the structure. **Element labels** (on by default) write the element symbol on each atom sphere, sized to the sphere and decluttered. `tests/library.test.mjs` checks the hydrogen count and connectivity of all 43 built-in molecules.

Viewer controls (v2.0): the details panel starts closed; a small tab on the inner edge of each side panel (middle of the side) closes and reopens it; Ctrl+[ toggles the library panel and Ctrl+] the details panel (v2.1). The view button at the top left toggles Ball and stick / Chains (the only two views). Element labels are drawn per atom with `transform` and debounced so they do not flicker while rotating.

Lone pairs (v2.0): **Show lone pairs** (Display Options, off by default) draws lone electron pairs in Ball and stick view as translucent purple lobes with two electron dots; they are not atoms. Counts come from valence (water O 2, ammonia N 1, carbonyl O 2, amine N 1), directions from the real geometry (tetrahedral, in-plane for C=O and pyridine N, perpendicular to the plane for aniline/amide N), and atoms that look short of bonds are skipped rather than guessed. `tests/lonepairs.test.mjs` checks every built-in molecule against its Lewis structure.

Atom size and aromatic bonds (v2.1): Display Options has an **Atom size** choice (Ball and stick, Covalent radii, Space-filling) using published vdW and covalent radii (`src/core/radii.mjs`); aromatic rings are drawn as alternating single/double (Kekulé) bonds in 3D and 2D. Details in docs/VERSION-v2.1.md.

Viewer and selection (v2.1): the toolbar above the molecule has one-click toggles for **hydrogens (H)**, **lone pairs (L)** and **element labels (E)**, plus **compare (C)** and **select mode (S)**. Clicking an atom selects it. In **select mode** a plain drag draws a box that adds every atom inside it (press S again to rotate with a plain drag); **Shift + drag** does the same without switching modes; **Alt** while dragging removes the atoms inside the box. To deselect: click the atom again, click empty space, press Esc, or use the card's ×. Selected atoms (up to 12) are tagged with their element and number; the old Labels checkbox in Analysis was removed. A card at the bottom left shows the last selected atom (element, atom number, bonds with their orders, hybridization, and distance / angle / dihedral for 2 to 4 atoms) without opening the details panel; Scientific details stays collapsible in the panel. With **Selected only** on, the view refits to the remaining atoms whenever the selection changes.

Compare (v2.1): the compare button (or C), or dragging a molecule name from the library onto the viewer, draws a second molecule beside the current one with the same labels, bond orders, hydrogens and atom sizes, and a card with formula, atoms, weight, bonds and the molecular geometry measured from the coordinates (`Core.geometrySummary`). Full table and CSV stay under Analysis tools.

Labs (v2.1): the Mirror lab rotates and moves each copy by hand, overlays them with live red halos on atoms that do not match, and marks stereocentres; the Bond rotation lab is larger and has an energy curve for ethane and the methanol C–O bond (`src/core/energy-core.mjs`); the Sugar and Chair labs were checked for scientific accuracy (chair substituent bond lengths fixed). The About credits list Assistant Professors Nathalie Hayeck and Ali Yassin.

Line endings: `src/**/*.mjs` and `tests/*.mjs` use LF; `index.html`, `css/`, `js/` and `tests/browser/*.py` use CRLF, as in v2.0. Details of every v2.1 change are in docs/VERSION-v2.1.md.
