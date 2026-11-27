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

## Tests
- New unit tests: `tests/radii.test.mjs` (published values, covalent < vdW, H smaller, constants.js parity, session setting) and `tests/kekule.test.mjs`. New browser test 64.
- **Browser suite fixes:** the five cases that failed since v1.9 were stale tests, not app bugs, and are fixed: 11 and 20 looked for a section called "Teaching, session" (now "Session & export"); 39 expected "Selected only" to stay on after the selection was cleared (v1.9 turns it off, so the test now ticks it again); 46 expected a white outline on the theme button (v1.9 removed it on purpose, so it now checks there is none); 47 tested the Teaching button, which v1.9 removed (it now checks only the dialog outside-click behaviour); and 20 also needs a local JSZip copy, which the harness now looks for in more places (`JSZIP_PATH` overrides).
- `js/tools/teaching.js` (the guided water activity) is dead code since v1.9 and is left in place; remove it if you do not plan to bring the button back.
