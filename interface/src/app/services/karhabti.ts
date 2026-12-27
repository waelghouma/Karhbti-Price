import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

const API_URL = 'http://127.0.0.1:8000';

export interface Voiture {
  marque: string; modele: string; annee: number; kilometrage: number;
  carburant: string; boite: string; puissance_fiscale: number; ville: string;
}
export interface Facteur { variable: string; valeur: string | number; impact: number; effet: 'hausse' | 'baisse'; }
export interface Estimation { prix: number; borne_basse: number; borne_haute: number; mae: number; facteurs: Facteur[]; }
export interface Verdict extends Estimation { prix_annonce: number; verdict: 'avantageux' | 'correct' | 'eleve'; ecart_pct: number; }
export interface Marche { marque: string; modele: string; nb_annonces: number; prix_min: number; prix_median: number; prix_moyen: number; prix_max: number; }

@Injectable({ providedIn: 'root' })
export class KarhbtiService {
  private http = inject(HttpClient);

  predict(v: Voiture): Observable<Estimation> {
  return this.http.post<Estimation>(API_URL + '/predict', v);
}
verdict(v: Voiture, prix_annonce: number): Observable<Verdict> {
  return this.http.post<Verdict>(API_URL + '/verdict', { ...v, prix_annonce });
}
marche(marque: string, modele: string): Observable<Marche> {
  return this.http.get<Marche>(API_URL + '/marche/' + encodeURIComponent(marque) + '/' + encodeURIComponent(modele));}}
