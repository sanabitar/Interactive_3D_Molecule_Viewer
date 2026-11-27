// Atomic radii. vdW: Bondi (1964) with Mantina et al. (2009) values for the main-group elements and Alvarez (2013) for the transition metals.
// Covalent: Cordero et al. (2008), single-bond radii. Both in angstroms. X is LAURA's pseudo-atom (coarse-grained models), not an element.
export const VDW_RADII={H:1.2,He:1.4,Li:1.82,Be:1.53,B:1.92,C:1.7,N:1.55,O:1.52,F:1.47,Ne:1.54,Na:2.27,Mg:1.73,Al:1.84,Si:2.1,P:1.8,S:1.8,Cl:1.75,Ar:1.88,K:2.75,Ca:2.31,Mn:2.05,Fe:2.04,Co:2,Ni:1.97,Cu:1.96,Zn:1.39,Se:1.9,Br:1.85,I:1.98,X:1.5};
export const COV_RADII={H:.31,He:.28,Li:1.28,Be:.96,B:.84,C:.76,N:.71,O:.66,F:.57,Ne:.58,Na:1.66,Mg:1.41,Al:1.21,Si:1.11,P:1.07,S:1.05,Cl:1.02,Ar:1.06,K:2.03,Ca:1.76,Mn:1.39,Fe:1.32,Co:1.26,Ni:1.24,Cu:1.32,Zn:1.22,Se:1.2,Br:1.2,I:1.39,X:.7};
export const vdwRadius=el=>VDW_RADII[el]||1.7;
export const covalentRadius=el=>COV_RADII[el]||.8;
// Sphere radius drawn for an atom. 'bs' ball and stick: van der Waals radius x 0.25 (relative sizes are the vdW ratios, spheres small enough to show the bonds);
// 'cov' covalent radii at true scale (bonded spheres touch); 'sf' space-filling: van der Waals radius at true scale.
export const DISPLAY_SCALE={bs:.25,cov:1,sf:1};
export const displayRadius=(el,mode='bs')=>(mode==='cov'?covalentRadius(el):vdwRadius(el))*(DISPLAY_SCALE[mode]??.25);
// The teaching labs draw slightly smaller balls than the main viewer so that bonds and Newman/mirror cues stay visible; relative sizes are still the vdW ratios.
export const labRadius=el=>vdwRadius(el)*.18;
