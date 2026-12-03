import { HttpClient, HttpContext, HttpContextToken } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, catchError, finalize, map, of, shareReplay, switchMap, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import { MessageResponse, RegisterRequest, TokenResponse, User } from './auth.models';

/** Marks requests the interceptor must not touch (no token, no auto-refresh). */
export const SKIP_AUTH = new HttpContextToken<boolean>(() => false);

@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private api = `${environment.apiUrl}/auth`;

  /** Options for requests that need the httpOnly refresh cookie. */
  private cookieRequestOptions = {
    withCredentials: true,
    context: new HttpContext().set(SKIP_AUTH, true),
  };

  private _accessToken = signal<string | null>(null);
  private _user = signal<User | null>(null);

  readonly accessToken = this._accessToken.asReadonly();
  readonly user = this._user.asReadonly();
  readonly isLoggedIn = computed(() => this._user() !== null);

  /** Shared in-flight refresh request, so parallel 401s trigger only one refresh. */
  private refreshInFlight$: Observable<string> | null = null;

  register(data: RegisterRequest): Observable<User> {
    return this.http.post<User>(`${this.api}/register`, data);
  }

  verifyEmail(token: string): Observable<void> {
    return this.http.post<void>(`${this.api}/verify-email`, { token });
  }

  resendVerification(email: string): Observable<MessageResponse> {
    return this.http.post<MessageResponse>(`${this.api}/resend-verification`, { email });
  }

  login(login: string, password: string): Observable<User> {
    return this.http
      .post<TokenResponse>(`${this.api}/login`, { login, password }, this.cookieRequestOptions)
      .pipe(
        tap((r) => this._accessToken.set(r.access_token)),
        switchMap(() => this.loadMe()),
      );
  }

  refresh(): Observable<string> {
    this.refreshInFlight$ ??= this.http
      .post<TokenResponse>(`${this.api}/refresh`, null, this.cookieRequestOptions)
      .pipe(
        map((r) => r.access_token),
        tap((token) => this._accessToken.set(token)),
        finalize(() => (this.refreshInFlight$ = null)),
        shareReplay(1),
      );
    return this.refreshInFlight$;
  }

  loadMe(): Observable<User> {
    return this.http.get<User>(`${this.api}/me`).pipe(tap((u) => this._user.set(u)));
  }

  /** Called once on app start: restores the session from the refresh cookie. */
  restoreSession(): Observable<void> {
    return this.refresh().pipe(
      switchMap(() => this.loadMe()),
      map(() => undefined),
      catchError(() => {
        this.clearSession();
        return of(undefined);
      }),
    );
  }

  logout(): Observable<unknown> {
    return this.http.post(`${this.api}/logout`, null, this.cookieRequestOptions).pipe(
      catchError(() => of(null)),
      tap(() => this.clearSession()),
    );
  }

  clearSession(): void {
    this._accessToken.set(null);
    this._user.set(null);
  }
}
