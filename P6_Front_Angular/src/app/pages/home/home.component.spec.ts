import { ComponentFixture, fakeAsync, TestBed, tick } from '@angular/core/testing';

import { HomeComponent } from './home.component';
import { OlympicService } from 'src/app/core/services/olympic.service';
import {
  provideHttpClient,
  withInterceptorsFromDi,
} from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { environment } from 'src/environments/environment';

describe('HomeComponent', () => {
  let component: HomeComponent;
  let fixture: ComponentFixture<HomeComponent>;
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [HomeComponent],
      providers: [
        OlympicService,
        provideHttpClient(withInterceptorsFromDi()),
        provideHttpClientTesting(),
      ],
    }).compileComponents();

    http = TestBed.inject(HttpTestingController);
  });

  function createComponent(): void {
    fixture = TestBed.createComponent(HomeComponent);
    component = fixture.componentInstance;
    fixture.componentRef.setInput('olympics', []);
    fixture.detectChanges();
  }

  afterEach(() => {
    // Vérifie qu'aucune requête inattendue ne reste en attente.
    http.verify();
  });

  it('affiche la connexion lorsque le backend répond UP', () => {
    // La page vérifie le backend dès son ouverture.
    createComponent();
    http.expectOne(environment.workshopStatusUrl).flush({ status: 'UP' });
    fixture.detectChanges();
    expect(component.backendStatus()).toBe('connected');
    expect(fixture.nativeElement.textContent).toContain('API connectée');
  });

  it('affiche une erreur et permet de retenter la connexion', () => {
    // Une erreur HTTP reste visible, puis une nouvelle tentative peut réussir.
    createComponent();
    http.expectOne(environment.workshopStatusUrl).flush('Indisponible', {
      status: 503,
      statusText: 'Service Unavailable',
    });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('API indisponible');
    fixture.nativeElement.querySelector('button').click();
    http.expectOne(environment.workshopStatusUrl).flush({ status: 'UP' });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('API connectée');
  });

  it('signale une réponse de statut inattendue', () => {
    // Une réponse HTTP 200 ne suffit pas si l'état annoncé n'est pas UP.
    createComponent();
    http.expectOne(environment.workshopStatusUrl).flush({ status: 'DOWN' });
    fixture.detectChanges();
    expect(component.backendStatus()).toBe('unavailable');
  });

  it('signale une requête qui dépasse le délai', fakeAsync(() => {
    // Une API silencieuse ne laisse pas la page en attente indéfiniment.
    createComponent();
    const request = http.expectOne(environment.workshopStatusUrl);
    tick(5000);
    fixture.detectChanges();
    expect(request.cancelled).toBeTrue();
    expect(fixture.nativeElement.textContent).toContain('API indisponible');
  }));
});
