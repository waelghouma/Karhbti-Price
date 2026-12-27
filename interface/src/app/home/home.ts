import { Component, computed, inject } from '@angular/core';
import { ChatbotService } from '../services/chatbot';
import { LangueService } from '../services/langue';

const MESSAGES = {
  fr: {
    badge: 'Conçu pour le marché tunisien',
    titreDebut: 'Le juste prix pour ',
    titreAccent: "une voiture d'occasion",
    titreFin: ' en Tunisie',
    intro:
      "Karhbti Price compare votre voiture à des milliers d'annonces tunisiennes et vous donne un prix estimé, une fourchette et les raisons de ce prix.",
    assistant: "Discuter avec l'assistant",

    chiffres: [
      { valeur: '4 594', nom: 'annonces analysées' },
      { valeur: '57', nom: 'marques' },
      { valeur: '24', nom: 'gouvernorats' },
      { valeur: '3', nom: "sites d'annonces" },
    ],

    etapesTitre: 'Comment ça marche',
    etapesLien: 'En savoir plus →',
    etapes: [
      {
        titre: 'Décrivez la voiture',
        texte:
          'Entrez 8 détails : marque, modèle, année, kilométrage, carburant, boîte, puissance fiscale et ville.',
      },
      {
        titre: 'Le modèle calcule',
        texte:
          'Un modèle de Machine Learning entraîné sur des annonces réelles estime le prix en dinars.',
      },
      {
        titre: 'Lisez le résultat',
        texte:
          'Vous obtenez un prix, une fourchette et les trois facteurs qui ont le plus compté.',
      },
    ],

    servicesTitre: 'Ce que vous obtenez',
    services: [
      {
        titre: 'Un prix et une fourchette',
        texte: 'Un montant estimé, avec un minimum et un maximum.',
      },
      {
        titre: 'Les facteurs du prix',
        texte: "Ce qui fait monter ou baisser l'estimation.",
      },
    ],
  },

  en: {
    badge: 'Made for the Tunisian market',
    titreDebut: 'The right price for ',
    titreAccent: 'a used car',
    titreFin: ' in Tunisia',
    intro:
      'Karhbti Price compares your car with thousands of Tunisian listings and gives you an estimated price, a price range and the reasons behind it.',
    assistant: 'Chat with the assistant',

    chiffres: [
      { valeur: '4,594', nom: 'listings analysed' },
      { valeur: '57', nom: 'brands' },
      { valeur: '24', nom: 'governorates' },
      { valeur: '3', nom: 'listing sites' },
    ],

    etapesTitre: 'How it works',
    etapesLien: 'Learn more →',
    etapes: [
      {
        titre: 'Describe the car',
        texte:
          'Enter 8 details: brand, model, year, mileage, fuel, gearbox, tax horsepower and city.',
      },
      {
        titre: 'The model calculates',
        texte:
          'A Machine Learning model trained on real listings estimates the price in dinars.',
      },
      {
        titre: 'Read the result',
        texte:
          'You get a price, a range, and the three factors that mattered most.',
      },
    ],

    servicesTitre: 'What you get',
    services: [
      {
        titre: 'A price and a range',
        texte: 'An estimated amount, with a minimum and a maximum.',
      },
      {
        titre: 'The price factors',
        texte: 'What pushes the estimate up or down.',
      },
    ],
  },
};

@Component({
  selector: 'app-home',
  templateUrl: './home.html',
  styleUrl: './home.scss',
})
export class HomeComponent {
  private chatbot = inject(ChatbotService);
  private langue = inject(LangueService).langue;
  readonly t = computed(() => MESSAGES[this.langue()]);

  ouvrirChatbot(): void {
    this.chatbot.ouvert.set(true);
  }
}