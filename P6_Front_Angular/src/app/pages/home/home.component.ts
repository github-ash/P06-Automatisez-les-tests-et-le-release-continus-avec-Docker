
import { HttpClient } from '@angular/common/http';
import { Component, DestroyRef, inject, input, InputSignal, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { timeout } from 'rxjs';
import { Olympic } from 'src/app/core/models/Olympic';
import { environment } from 'src/environments/environment';

@Component({
  selector: 'app-home',
  imports: [],
  templateUrl: './home.component.html',
  styleUrls: ['./home.component.scss'],
})
export class HomeComponent {
  public readonly olympics: InputSignal<Array<Olympic>> =
    input.required<Array<Olympic>>();

  // Stocke l'état de la liaison pour informer l'utilisateur sans masquer les erreurs.
  public readonly backendStatus = signal<'checking' | 'connected' | 'unavailable'>('checking');

  // Utilise le client HTTP de l'application et arrête l'abonnement à la destruction.
  private readonly http = inject(HttpClient);
  private readonly destroyRef = inject(DestroyRef);

  constructor() {
    // Vérifie la liaison dès l'ouverture de la page.
    this.checkBackend();
  }

  public checkBackend(): void {
    // Affiche la vérification en cours avant chaque tentative.
    this.backendStatus.set('checking');
    this.http.get<{ status?: string }>(environment.workshopStatusUrl).pipe(
      // Évite de laisser l'interface en attente indéfiniment.
      timeout(5000),
      takeUntilDestroyed(this.destroyRef)
    ).subscribe({
      // Seule la réponse attendue de l'API confirme la liaison.
      next: (response) => this.backendStatus.set(
        response?.status === 'UP' ? 'connected' : 'unavailable'
      ),
      // Affiche explicitement une erreur réseau, CORS ou une expiration du délai.
      error: () => this.backendStatus.set('unavailable'),
    });
  }
}
