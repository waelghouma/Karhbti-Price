import { Routes } from '@angular/router';
import { HomeComponent } from './home/home';
import { ChatbotComponent } from './chatbot/chatbot';   

export const routes: Routes = [{ path: '', component: HomeComponent },
  { path: 'chatbot', component: ChatbotComponent }
    
];