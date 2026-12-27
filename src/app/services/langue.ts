import { Injectable, signal } from '@angular/core';

export type Langue = 'fr' | 'en';

/** Langue choisie dans le header, partagée par toutes les parties de l'interface. */
@Injectable({ providedIn: 'root' })
export class LangueService {
  readonly langue = signal<Langue>('fr');
}