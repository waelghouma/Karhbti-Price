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
    prix: 'Prix estimé', fourchette: 'Fourchette',
    erreurApi: "Impossible de contacter l'assistant. Vérifiez que l'API est lancée, puis réessayez.",
    erreurEstimation: "L'estimation a échoué côté serveur. Démarrez une nouvelle conversation pour réessayer.",
    expiree: 'La conversation précédente a expiré, en voici une nouvelle.',
    variables: {
      marque: 'Marque', modele: 'Modèle', annee: 'Année', kilometrage: 'Kilométrage',
      carburant: 'Carburant', boite: 'Boîte', puissance_fiscale: 'Puissance fiscale', ville: 'Ville',
    } as Record<string, string>,
  },
  en: {
    titre: 'Karhbti assistant', ouvrir: 'Open the assistant', fermer: 'Close the assistant',
    recommencer: 'New conversation', saisie: 'Your message', envoyer: 'Send', attente: 'Replying…',
    prix: 'Estimated price', fourchette: 'Range',
    erreurApi: 'Cannot reach the assistant. Check that the API is running, then try again.',
    erreurEstimation: 'The estimate failed on the server. Start a new conversation to try again.',
    expiree: 'The previous conversation expired, so here is a new one.',
    variables: {
      marque: 'Brand', modele: 'Model', annee: 'Year', kilometrage: 'Mileage',
      carburant: 'Fuel', boite: 'Gearbox', puissance_fiscale: 'Tax horsepower', ville: 'City',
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
    return Math.round(valeur).toLocaleString(fr ? 'fr-FR' : 'en-US') + (fr ? ' DT' : ' TND');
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