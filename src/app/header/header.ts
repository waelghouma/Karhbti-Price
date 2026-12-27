import { Component, computed, inject } from '@angular/core';
import { Router } from '@angular/router';
import { ChatbotService } from '../services/chatbot';
import { LangueService } from '../services/langue';

const MESSAGES = {
  fr: {
    accueil: 'Karhbti Price, accueil',
    home: 'Home',
    assistant: 'Chat with the assistant',
    langue: 'Langue',
  },
  en: {
    accueil: 'Karhbti Price, home',
    home: 'Home',
    assistant: 'Chat with the assistant',
    langue: 'Language',
  },
};

@Component({
  selector: 'app-header',
  standalone: true,
  templateUrl: './header.html',
  styleUrl: './header.scss',
})
export class HeaderComponent {
  private chatbot = inject(ChatbotService);
  readonly langue = inject(LangueService).langue;
  readonly t = computed(() => MESSAGES[this.langue()]);

  constructor(private router: Router) {}

  ouvrirChatbot(): void {
    this.chatbot.ouvert.set(true);
  }
}