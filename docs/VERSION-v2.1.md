# LAURA v2.1: summary of changes since v2.0

The version number is for this summary only and does not appear anywhere in the app. Work is done one numbered item at a time.

## Panel tabs and shortcuts
- **Side tabs:** the library (left) and details (right) panels each have a small tab on their inner edge, vertically centered, that closes and reopens them. The old top-right panel icon is gone. A closed panel leaves its tab at the screen edge with the arrow flipped.
- **Shortcuts:** Ctrl+[ toggles the library panel, Ctrl+] the details panel (also while typing in a field; not in presentation mode). The details panel still starts closed.
- **Layout:** the viewer expands into the space of any closed panel. Under 900 px wide the left tab is hidden and the right tab returns to the top right.
- **Tests:** browser test 57 now expects the centered tab; new browser test 63 covers both tabs and both shortcuts.

## Atomic sizes (item 4)
- **Radii table:** `src/core/radii.mjs` holds van der Waals radii (Bondi/Mantina; Alvarez for metals) and covalent radii (Cordero 2008) for 29 elements. Before, only H, C, N, O, P and S were defined; every other element (F, Cl, Br, I, Na, Fe, Zn…) silently got a carbon-sized sphere and a 0.8 Å covalent radius. `js/foundation/constants.js` carries the same numbers (a test checks they match) plus colours for the new elements.
- **Atom size option** (Display Options, saved in sessions, old sessions load as before): **Ball and stick** (default, unchanged: vdW × 0.25, so the relative sizes are the vdW ratios H 1.20 : O 1.52 : N 1.55 : C 1.70), **Covalent radii** (true covalent radii, H 0.31, C 0.76, O 0.66 Å, bonded spheres touch) and **Space-filling** (true vdW radii, bonds and lone pairs hidden, with a one-line notice).
- **Hydrogen vs heavy atoms:** H is at least 15% smaller than every other element in every mode (29% vs C and 21% vs O in the vdW modes, 59% vs C in covalent mode). A test enforces this.
- **Labs:** the Mirror, Bond Rotation and Electron labs used one size for every non-hydrogen atom (Cl, Br, I looked like carbon). They now size by element (vdW × 0.18, still smaller than the main viewer so bonds stay visible). Sugar and Chair labs are unchanged.
- **Compare and Blender export** use the same radii (Blender export gained F, Cl, Br, I).
- **Note:** bond detection uses covalent radii, so molecules with halogens or metals now get the correct bond cut-offs.

## Aromatic bonds (item 5)
- Aromatic ring bonds are stored as order 1.5 and were drawn as a thick plus a thin cylinder (3D) or a solid plus dashed line (2D), so every ring bond looked double. They are now **drawn as one Kekulé structure**: benzene, phenol, toluene, aniline and pyridine show three double and three single bonds alternating; fused rings (naphthalene, indole, purines) get one double bond per ring atom; imidazole puts C=N and C=C in the ring and leaves the N-H single.
- The same orders are used in the **3D view, the 2D diagram, the 2D projection, Compare and the Blender export**, so they agree.
- **Stored orders are unchanged** (`mol.orders`, still 1.5): hybridization, bond counts, lone pairs and the details panel are not affected. The drawn orders are `mol.dorders` (`Core.kekuleOrders`). Delocalised groups that are not rings (carboxylate, guanidinium) stay as before.
- Which of the two equivalent Kekulé forms is drawn is arbitrary (benzene has two); the Bond orders checkbox still switches everything to single lines.

## Default viewer and atom selection (items 6, 7 and 8)
- **Toolbar toggles on the viewer:** Hydrogens (H), **Lone pairs (L)** and **Element labels (E)** are one-click buttons above the molecule, in sync with the Display Options checkboxes, so nothing needs the details panel. Defaults stay uncluttered: element labels on; hydrogens, lone pairs and "Selected only" off; the details panel closed so the structure fills the viewer.
- **Selected atoms are obvious:** a translucent yellow shell is drawn with the wire sphere, and every selected atom (up to 12) gets a yellow tag with its element and atom number (C3, O7) in the viewer.
- **Selected-atom card (bottom left of the viewer):** element symbol and number (C1), element name and atom number, a bond count and hybridization, and chips for every bonded atom with its bond order (single, double, triple, aromatic; hydrogens are listed even when hidden). With 2 to 4 atoms selected it also shows distance, angle or dihedral. × clears the selection; Details opens the right panel. For protein structures it adds atom name, residue and chain.
- **Scientific details** stays an optional collapsed section in the details panel; the selection and measurements are still listed there too.
- **Item 8 (collapsible panels)** was completed by the side tabs and Ctrl+[ / Ctrl+] described above; nothing more was needed.
- **Tests:** new browser test 65.

## Comparison (item 11)
- **Easy to find:** a Compare button sits in the viewer toolbar (key **C**). It opens a small bar over the viewer with a drop-down of every molecule; picking one (or clicking a molecule in the library while the bar is open) shows it beside the current molecule at once.
- **Drag and drop:** drag a molecule name from the library onto the viewer and release: the side-by-side comparison opens immediately (a dashed "Drop to compare with …" hint shows while dragging; keyboard and touch users have the button). Dropping a file still imports it.
- **Side by side in 3D:** B is drawn beside A with the same display choices as the main view: element labels, bond orders (Kekulé rings), hydrogens on/off, and the same atom-size mode and radii for both, so relative sizes are comparable. B follows when you toggle hydrogens, bond orders or atom size. Before, B ignored the hydrogen setting and had no atom labels (browser test 42 now turns hydrogens on first).
- **Comparison card:** formula, atom count (hydrogens), molecular weight, bond count and **molecular geometry** for each, measured from the coordinates (`Core.geometrySummary`): per element, linear / bent / trigonal planar / trigonal pyramidal / tetrahedral / square planar / bipyramidal / octahedral, the mean bond angle and lone-pair count (water: O bent 104.4°, 2 lone pairs; ammonia: N trigonal pyramidal 106.7°, 1 lone pair). Heavy-atom-only structures are flagged because neighbours are missing. Buttons: change B, swap A and B, full table (the earlier property table and CSV), exit.
- Loading another molecule from the library ends the comparison. The old "Show B beside A in 3D" button now uses the same view.
- **Tests:** `tests/geometry-summary.test.mjs`, browser test 66.

## Sugar and Chair labs (item 12): verified, one fix
- **Sugar lab:** the eight D-aldohexose Fischer patterns (allose RRRR, altrose LRRR, glucose RLRR, mannose LLRR, gulose RRLR, idose LRLR, galactose RLLR, talose LLLR), D/L from C5, and the epimer / diastereomer / enantiomer rules were checked and are correct. Unchanged.
- **Chair lab:** the stereochemistry is correct. β-D-glucopyranose has all five non-hydrogen substituents equatorial in ⁴C₁, α is axial at C1, mannose is axial at C2 and galactose at C4 (the C2 and C4 epimers of glucose), a flip swaps axial and equatorial, and the Haworth up/down assignments are right. Ring C–C is 1.534 Å and the ring angle 109.9°.
- **Fixed:** substituent bonds were drawn 1.25 to 1.29 Å long. They are now C–O 1.43 Å and C–CH₂OH 1.53 Å, same directions and classification (`tests/chair-core.test.mjs`).
- **Known simplification (left as is):** the ring C–O5 bond is drawn 1.53 Å like the C–C bonds (real value about 1.43 Å), and hydrogens are not drawn in this lab.

## Mirror Lab (item 9)
- **Each molecule moves independently:** drag a view to rotate that molecule itself (not the camera); Shift-drag or right-drag moves it; the wheel zooms; arrow keys (Shift = move) work when a view is focused. The original and the mirror image are separate, so one can be moved while the other stays fixed.
- **Overlay on original:** puts the mirror image over a fixed, transparent cyan copy of the original so you can move it into place by hand. While you move it, every atom with no same-element atom of the original within 0.5 Å gets a **red halo** and the result line counts and names them live ("4 of 13 atoms do not match the original (red): C3, O4 …"). Reset removes the overlay.
- **Which atoms stop it superimposing:** after **Check superimposability** the best rotation is applied automatically and the atoms that cannot be placed on their matched partner (more than 0.5 Å) are marked red. **Stereocentres** (atoms with four different substituents, found by comparing the whole substituent, not just the neighbour element) are named in the heading and drawn with a gold ring in both views (alanine: C2; glycine, methane, water, ethane, benzene: none).
- **Less text, bigger views:** the paragraphs under the title were removed (one short About section, a one-line key legend and one result line). The views are about 2.5 times taller (64% of the window height, up to 720 px) and the dialog is up to 1500 px wide.
- **Code:** `chiralCentres`, `atomClasses`, `nearestSameElement`, `mappedDistances` in `src/core/mirror-core.mjs`; tests in `tests/mirror-highlights.test.mjs` and browser test 67.

## Bond Rotation Lab (item 10)
- **Bigger:** the 3D view and Newman projection are 64% of the window height (up to 660 px) instead of 320 px; the Newman circle, bonds and labels are drawn about twice as large; the dialog is up to 1500 px wide.
- **Less text:** the intro paragraph, the long direction sentence and the long legend were cut to one line each; the About section is shorter.
- **More molecules (investigation and result):** 14 library molecules already have rotatable bonds (ethane, ethanol, methanol, acetic acid, glycine, alanine, serine, cysteine, valine, acetone, phenol, toluene, aniline) and the 3D rotation and Newman projection already worked for all of them; only the energy curve was limited to ethane. It now also covers the **methanol C–O bond** (threefold potential, 4.5 kJ/mol, about 1.1 kcal/mol; measured 1.07 kcal/mol), for either viewing direction. The bond list says "· energy curve" for bonds that have one. Other bonds show no curve on purpose: ethanol, propane/butane-type and amino-acid bonds need a different (non-threefold or force-field) model that is not validated here, and the lab says so instead of inventing numbers. Candidates for later: propane (13.8 kJ/mol) and butane (anti/gauche) if they are added to the library.
- **Ethane energy diagram:** unchanged (same curve, 12 kJ/mol, same axes and click-to-set).
- **Code:** `torsionModel` and `torsionEnergy` in `src/core/energy-core.mjs` (`ethanePhase` and `ethaneEnergy` are kept); tests in `tests/torsion-model.test.mjs` and browser test 68.
- **Test stand-in:** `tests/browser/three_shim.js` gained the few Three.js methods the labs use (distanceTo, addScaledVector, a small Quaternion and Euler, dispose), so the labs now run in the browser tests.

## Viewer follow-ups
- **Selected only refits:** with Selected only on, every change of the selection (deselecting an atom, box-select, Invert, Select by…) now refits the view to the atoms still shown. Before, the camera stayed where it was and the remaining atoms could end up tiny or off-centre.
- **Box select:** **Shift + drag** draws a dashed box and adds every visible atom inside it to the selection; **Shift + Alt + drag** removes them (the box turns red). Plain drag still rotates and the right button still pans. Ball and stick view only; Chains view keeps whole-chain clicking. A toast says how many atoms were added or removed.
- **Select mode (S):** a toolbar button (dashed box) and the S key turn plain click-and-drag into box selection, so no modifier is needed. A plain click still selects or deselects one atom; Alt while dragging removes; right-drag pans and the wheel zooms; press S again to rotate with a plain drag. Shift + drag keeps working in the normal mode. The button is lit and the cursor is a crosshair while the mode is on.
- **Easier deselecting:** click empty space to clear the selection (also in Select mode); **Esc** clears the selection (and a second Esc leaves Select mode; Esc still closes dialogs first); the card's × and Alt + drag still work; clicking a selected atom still deselects it.
- **Labels checkbox removed** from Analysis. Selected atoms always get their element + number tag (up to 12; no clutter above that), the card shows atom details, and element labels stay a toolbar toggle. Old sessions still load (the saved `labels` setting is ignored). Browser tests 35 to 37 were rewritten, 70 added.
- **Element labels button:** new tag icon (the old one looked like a letter A with a line).
- **Info:** Assistant Professor **Ali Yassin**, School of Arts & Sciences, Physical Sciences Department (details from the contact card supplied), is listed under Assistant Professor Nathalie Hayeck in "Initiated in collaboration with". No email or photo is shown.
- **README and Help** updated: side-panel tabs and shortcuts, toolbar toggles (H, L, E, C), selection card, box select, Selected only, compare (button, picker, drag and drop, geometry), Mirror and Bond rotation lab changes, line-ending convention.
- **Tests:** browser test 69.
- **Patch line endings:** `src/**/*.mjs` and `tests/*.mjs` are Unix (LF) files and the rest are Windows (CRLF), as in v2.0. A patch for the LF files must use LF in its context lines, otherwise `git apply` fails at line 1 with `autocrlf` on; the mirror/bond-rotation patch was rebuilt for that reason.

## Tests
- New unit tests: `tests/radii.test.mjs` (published values, covalent < vdW, H smaller, constants.js parity, session setting) and `tests/kekule.test.mjs`. New browser test 64.
- **Browser suite fixes:** the five cases that failed since v1.9 were stale tests, not app bugs, and are fixed: 11 and 20 looked for a section called "Teaching, session" (now "Session & export"); 39 expected "Selected only" to stay on after the selection was cleared (v1.9 turns it off, so the test now ticks it again); 46 expected a white outline on the theme button (v1.9 removed it on purpose, so it now checks there is none); 47 tested the Teaching button, which v1.9 removed (it now checks only the dialog outside-click behaviour); and 20 also needs a local JSZip copy, which the harness now looks for in more places (`JSZIP_PATH` overrides).
- `js/tools/teaching.js` (the guided water activity) is dead code since v1.9 and is left in place; remove it if you do not plan to bring the button back.
