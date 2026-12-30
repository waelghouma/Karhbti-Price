import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ChatbotService } from '../services/chatbot';
import { LangueService } from '../services/langue';

import { ChatbotComponent } from './chatbot';

describe('ChatbotComponent', () => {
  let component: ChatbotComponent;
  let fixture: ComponentFixture<ChatbotComponent>;
  const langue = signal<'fr' | 'en'>('fr');

  beforeEach(async () => {
    langue.set('fr');
    await TestBed.configureTestingModule({
      imports: [ChatbotComponent],
      providers: [
        { provide: ChatbotService, useValue: { ouvert: signal(false) } },
        { provide: LangueService, useValue: { langue } },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(ChatbotComponent);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('shows relative impact levels without calculating a displayed amount', () => {
    const factors = [
      { variable: 'annee', valeur: 2017, impact: 3172, effet: 'hausse' as const },
      { variable: 'boite', valeur: 'manuelle', impact: -6789, effet: 'baisse' as const },
      { variable: 'puissance_fiscale', valeur: 5, impact: -4735, effet: 'baisse' as const },
    ];

    expect(component.directionImpact(-6789)).toBe('Impact négatif');
    expect(component.directionImpact(3172)).toBe('Impact positif');
    expect(component.niveauImportance(factors, factors[1])).toBe('Important');
    expect(component.niveauImportance(factors, factors[2])).toBe('Modéré');
    expect(component.niveauImportance(factors, factors[0])).toBe('Faible');
  });

  it('localizes estimate labels and currency with the selected language', () => {
    expect(component.dt(37684).replace(/\s/g, ' ')).toBe('37 684 DT');
    expect(component.directionImpact(-6789)).toBe('Impact négatif');

    langue.set('en');

    expect(component.dt(37684)).toBe('37,684 TND');
    expect(component.directionImpact(-6789)).toBe('Negative impact');
    expect(component.niveauImportance([
      { variable: 'boite', valeur: 'manual', impact: -6789, effet: 'baisse' },
    ], { variable: 'boite', valeur: 'manual', impact: -6789, effet: 'baisse' })).toBe('High');
  });
});
