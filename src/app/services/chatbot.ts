import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Estimation } from './karhabti';
import { Langue } from './langue';

const API_CHAT = 'http://127.0.0.1:8000/api/chat/sessions';

export interface ReponseChat {
  session_id: string;
  reply: string;
  pending: string | null;
  completed: boolean;
  features: Record<string, string | number>;
  estimate: Estimation | null;
}

@Injectable({ providedIn: 'root' })
export class ChatbotService {
  private http = inject(HttpClient);

  /** Fenêtre du chatbot ouverte ou fermée (pilotée aussi par le header). */
  readonly ouvert = signal(false);

  demarrer(language: Langue): Observable<ReponseChat> {
    return this.http.post<ReponseChat>(API_CHAT, { language });
  }

  envoyer(sessionId: string, message: string): Observable<ReponseChat> {
    return this.http.post<ReponseChat>(API_CHAT + '/' + sessionId + '/messages', { message });
  }

  supprimer(sessionId: string): Observable<void> {
    return this.http.delete<void>(API_CHAT + '/' + sessionId);
  }
}