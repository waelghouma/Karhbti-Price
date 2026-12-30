import { Component, ElementRef, computed, effect, inject, signal, untracked, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ChatbotService, ReponseChat } from '../services/chatbot';
import { Estimation } from '../services/karhabti';
import { Langue, LangueService } from '../services/langue';

interface Message {
  auteur: 'bot' | 'utilisateur';
  /* Texte découpé : les morceaux d'indice impair étaient entre * ** et s'affichent en gras. */
  morceaux: string[];
  estimation?: Estimation;
}

/** Catalogue FR/EN de l'interface. Les réponses du bot sont traduites par l'API. */
const MESSAGES = {
  fr: {
    titre: 'Assistant Karhbti', ouvrir: "Ouvrir l'assistant", fermer: "Fermer l'assistant",
    recommencer: 'Nouvelle conversation', saisie: 'Votre message', envoyer: 'Envoyer', attente: 'Réponse en cours…',
    estimationVehicule: 'ESTIMATION DU VÉHICULE',
    valeurEstimee: 'Valeur estimée du véhicule',
    devise: 'DT', fourchettePrix: 'Fourchette de prix',
    minimum: 'Minimum', maximum: 'Maximum',
    noteIndicative: 'Cette estimation est indicative et ne remplace pas une expertise du véhicule.',
    facteurs: 'Facteurs influençant l’estimation',
    impactPositif: 'Impact positif',
    impactNegatif: 'Impact négatif',
    impactNeutre: 'Impact neutre',
    importanceRelative: 'Importance relative',
    important: 'Important', modere: 'Modéré', faible: 'Faible',
    telecharger: 'Télécharger l’estimation',
    erreurApi: "Impossible de contacter l'assistant. Vérifiez que l'API est lancée, puis réessayez.",
    erreurEstimation: "L'estimation a échoué côté serveur. Démarrez une nouvelle conversation pour réessayer.",
    expiree: 'La conversation précédente a expiré, en voici une nouvelle.',
    variables: {
      marque: 'Marque', modele: 'Modèle', annee: 'Année', kilometrage: 'Kilométrage',
      carburant: 'Carburant', boite: 'Boîte', puissance_fiscale: 'Puissance fiscale', ville: 'Ville',
    } as Record<string, string>,
    explications: {
      marque: 'La marque est comparée aux annonces similaires et à sa valeur de revente.',
      modele: 'Le modèle est comparé aux véhicules similaires présents dans les annonces.',
      annee: 'L’année renseigne sur l’âge du véhicule et son évolution de valeur.',
      kilometrage: 'Le kilométrage reflète l’usage du véhicule et son usure potentielle.',
      carburant: 'Le type de carburant peut influencer la demande et les coûts d’usage.',
      boite: 'Le type de boîte peut influencer les préférences des acheteurs.',
      puissance_fiscale: 'La puissance fiscale peut peser sur les taxes et les coûts d’usage.',
      ville: 'Les prix observés peuvent varier selon le marché local.',
    } as Record<string, string>,
  },
  en: {
    titre: 'Karhbti assistant', ouvrir: 'Open the assistant', fermer: 'Close the assistant',
    recommencer: 'New conversation', saisie: 'Your message', envoyer: 'Send', attente: 'Replying…',
    estimationVehicule: 'VEHICLE ESTIMATE',
    valeurEstimee: 'Estimated vehicle value',
    devise: 'TND', fourchettePrix: 'Estimated price range',
    minimum: 'Minimum', maximum: 'Maximum',
    noteIndicative: 'This estimate is indicative and does not replace a professional vehicle inspection.',
    facteurs: 'Factors influencing the estimate',
    impactPositif: 'Positive impact',
    impactNegatif: 'Negative impact',
    impactNeutre: 'Neutral impact',
    importanceRelative: 'Relative importance',
    important: 'High', modere: 'Moderate', faible: 'Low',
    telecharger: 'Download estimate',
    erreurApi: 'Cannot reach the assistant. Check that the API is running, then try again.',
    erreurEstimation: 'The estimate failed on the server. Start a new conversation to try again.',
    expiree: 'The previous conversation expired, so here is a new one.',
    variables: {
      marque: 'Brand', modele: 'Model', annee: 'Year', kilometrage: 'Mileage',
      carburant: 'Fuel', boite: 'Gearbox', puissance_fiscale: 'Tax horsepower', ville: 'City',
    } as Record<string, string>,
    explications: {
      marque: 'The make is compared with similar listings and its resale value.',
      modele: 'The model is compared with similar vehicles in the listings.',
      annee: 'The year indicates the vehicle’s age and how its value may change.',
      kilometrage: 'Mileage reflects vehicle use and potential wear.',
      carburant: 'Fuel type can influence buyer demand and running costs.',
      boite: 'Transmission type can influence buyer preferences.',
      puissance_fiscale: 'Tax horsepower can affect taxes and running costs.',
      ville: 'Observed prices can vary between local markets.',
    } as Record<string, string>,
  },
};

@Component({
  selector: 'app-chatbot',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './chatbot.html',
  styleUrl: './chatbot.scss',
})
export class ChatbotComponent {
  private api = inject(ChatbotService);
  private langue = inject(LangueService).langue;
  private fil = viewChild<ElementRef<HTMLElement>>('fil');

  readonly ouvert = this.api.ouvert;
  readonly t = computed(() => MESSAGES[this.langue()]);
  readonly messages = signal<Message[]>([]);
  readonly chargement = signal(false);
  readonly erreur = signal<string | null>(null);
  saisie = '';

  private sessionId: string | null = null;
  private langueSession: Langue | null = null;
  /** L'API renvoie l'estimation à chaque message une fois terminée : on ne l'affiche qu'une fois. */
  private estimationAffichee = false;

  constructor() {
    // Démarre à la première ouverture. Si la langue change avant le premier message
    // de l'utilisateur, on repart dans la nouvelle langue. Une conversation déjà
    // commencée garde la sienne : l'API fixe la langue au démarrage.
    effect(() => {
      const langue = this.langue();
      if (!this.ouvert() || this.chargement()) return;
      untracked(() => {
        const commencee = this.messages().some(m => m.auteur === 'utilisateur');
        if (!this.erreur() && !commencee && this.langueSession !== langue) void this.recommencer();
      });
    });

    // Garde le dernier message visible.
    effect(() => {
      this.messages();
      this.chargement();
      const zone = this.fil()?.nativeElement;
      if (zone) setTimeout(() => (zone.scrollTop = zone.scrollHeight));
    });
  }

  /** Ouvre une nouvelle session sur l'API et efface l'ancienne. */
  async recommencer(info?: string): Promise<void> {
    if (this.chargement()) return;
    const ancienne = this.sessionId;
    const langue = this.langue();
    this.sessionId = null;
    this.erreur.set(null);
    this.messages.set([]);
    this.chargement.set(true);
    if (ancienne) this.api.supprimer(ancienne).subscribe({ error: () => undefined });
    try {
      const reponse = await firstValueFrom(this.api.demarrer(langue));
      this.sessionId = reponse.session_id;
      this.langueSession = langue;
      if (info) this.ajouter('bot', info);
      this.afficherReponse(reponse);
    } catch {
      this.erreur.set(this.t().erreurApi);
    } finally {
      this.chargement.set(false);
    }
  }

  async envoyer(): Promise<void> {
    const texte = this.saisie.trim();
    if (!texte || this.chargement()) return;
    if (!this.sessionId) await this.recommencer();
    if (!this.sessionId) return;

    this.saisie = '';
    this.erreur.set(null);
    this.ajouter('utilisateur', texte);
    this.chargement.set(true);
    let expiree = false;
    try {
      this.afficherReponse(await firstValueFrom(this.api.envoyer(this.sessionId, texte)));
    } catch (e) {
      const statut = e instanceof HttpErrorResponse ? e.status : 0;
      if (statut === 404) {
        // Les sessions sont en mémoire : elles disparaissent quand l'API redémarre.
        expiree = true;
        this.sessionId = null;
      } else {
        // Statut 0 = API injoignable (une erreur 500 sans en-tête CORS donne aussi 0).
        this.erreur.set(statut >= 500 ? this.t().erreurEstimation : this.t().erreurApi);
      }
    } finally {
      this.chargement.set(false);
    }
    if (expiree) await this.recommencer(this.t().expiree);
  }

  nomVariable(variable: string): string {
    return this.t().variables[variable] ?? variable;
  }

  dt(valeur: number): string {
    const fr = this.langue() === 'fr';
    const montant = Math.round(valeur).toLocaleString(fr ? 'fr-FR' : 'en-US');
    return `${montant} ${fr ? 'DT' : 'TND'}`;
  }

  directionImpact(impact: number): string {
    if (impact > 0) return this.t().impactPositif;
    if (impact < 0) return this.t().impactNegatif;
    return this.t().impactNeutre;
  }

  niveauImportance(
    facteurs: Estimation['facteurs'],
    facteur: Estimation['facteurs'][number],
  ): string {
    const classement = [...facteurs].sort(
      (a, b) => Math.abs(b.impact) - Math.abs(a.impact),
    );
    const rang = classement.findIndex(item => item.variable === facteur.variable);
    if (rang === 0) return this.t().important;
    if (rang === 1) return this.t().modere;
    return this.t().faible;
  }

  explicationFacteur(variable: string): string {
    const explication = this.t().explications[variable];
    if (explication) return explication;
    return this.langue() === 'fr'
      ? 'Ce critère est comparé aux annonces disponibles pour estimer sa contribution au prix.'
      : 'This feature is compared with available listings to estimate its contribution to the price.';
  }

  largeurImpact(facteurs: Estimation['facteurs'], impact: number): number {
    const maximum = Math.max(...facteurs.map(facteur => Math.abs(facteur.impact)), 0);
    return maximum === 0 ? 0 : (Math.abs(impact) / maximum) * 50;
  }

  debutBarre(facteurs: Estimation['facteurs'], impact: number): number {
    const largeur = this.largeurImpact(facteurs, impact);
    return impact < 0 ? 50 - largeur : 50;
  }

  telechargerEstimation(estimation: Estimation): void {
    const facteurs = estimation.facteurs.map(facteur =>
      `- ${this.nomVariable(facteur.variable)} : ${facteur.valeur} — ${this.directionImpact(facteur.impact)} (${this.t().importanceRelative.toLowerCase()} : ${this.niveauImportance(estimation.facteurs, facteur)})`
    );
    const contenu = [
      this.langue() === 'fr' ? 'ESTIMATION DE VÉHICULE — KARHBTI PRICE' : 'VEHICLE ESTIMATE — KARHBTI PRICE',
      `${this.t().valeurEstimee} : ${this.dt(estimation.prix)}`,
      `${this.t().fourchettePrix} : ${this.dt(estimation.borne_basse)} – ${this.dt(estimation.borne_haute)}`,
      '',
      `${this.t().facteurs} :`,
      ...facteurs,
      '',
      this.t().noteIndicative,
    ].join('\n');
    const fichier = new Blob([contenu], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(fichier);
    const lien = document.createElement('a');
    lien.href = url;
    lien.download = 'estimation-karhbti.txt';
    document.body.appendChild(lien);
    lien.click();
    lien.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  private afficherReponse(r: ReponseChat): void {
    this.ajouter('bot', r.reply, this.estimationAffichee ? undefined : (r.estimate ?? undefined));
    this.estimationAffichee = r.estimate !== null;
  }

  private ajouter(auteur: Message['auteur'], texte: string, estimation?: Estimation): void {
    const morceaux = auteur === 'bot' ? texte.split('**') : [texte];
    this.messages.update(liste => [...liste, { auteur, morceaux, estimation }]);
  }
}