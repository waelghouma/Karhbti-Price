export interface Facteur { variable: string; valeur: string | number; impact: number; effet: 'hausse' | 'baisse'; }
export interface Estimation { prix: number; borne_basse: number; borne_haute: number; mae: number; facteurs: Facteur[]; }
