import { Component, computed, inject } from '@angular/core';
import { LangueService } from '../services/langue';

const MESSAGES = {
  fr: {
    avertissement: 'Estimation de prix pour voitures d’occasion en Tunisie.',
    sourcesLabel: 'Sources de données',
    sourcesList: 'automobile.tn · tayara.tn · baniola.tn',
    projet: '© 2026 Karhbti Price',
  },
  en: {
    avertissement: 'Used car price estimation in Tunisia.',
    sourcesLabel: 'Data sources',
    sourcesList: 'automobile.tn · tayara.tn · baniola.tn',
    projet: '© 2026 Karhbti Price',
  },
};

@Component({
  selector: 'app-footer',
  standalone: true,
  templateUrl: './footer.html',
  styleUrl: './footer.scss',
})
export class FooterComponent {
  private langue = inject(LangueService).langue;
  readonly t = computed(() => MESSAGES[this.langue()]);
}