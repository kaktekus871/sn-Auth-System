import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, input, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { finalize } from 'rxjs';
import { AuthService } from '../auth.service';
import { ResendVerification } from '../resend-verification/resend-verification';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink, ResendVerification],
  templateUrl: './login.html',
})
export class Login {
  private fb = inject(NonNullableFormBuilder);
  private auth = inject(AuthService);
  private router = inject(Router);

  /** Bound from the ?returnUrl= query parameter. */
  returnUrl = input<string>();

  submitting = signal(false);
  error = signal<string | null>(null);
  /** Not null when the account exists but the email is not verified. */
  unverifiedEmailHint = signal<string | null>(null);

  form = this.fb.group({
    login: ['', Validators.required],
    password: ['', Validators.required],
  });

  submit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.submitting.set(true);
    this.error.set(null);
    this.unverifiedEmailHint.set(null);
    const { login, password } = this.form.getRawValue();

    this.auth
      .login(login, password)
      .pipe(finalize(() => this.submitting.set(false)))
      .subscribe({
        next: () => this.router.navigateByUrl(this.safeReturnUrl()),
        error: (err: HttpErrorResponse) => {
          if (err.status === 401) {
            this.error.set('Invalid login or password');
          } else if (err.status === 403 && err.error?.detail?.code === 'email_not_verified') {
            this.unverifiedEmailHint.set(login.includes('@') ? login : '');
          } else {
            this.error.set('Login failed. Please try again later.');
          }
        },
      });
  }

  /** Only allow internal paths to prevent open redirects. */
  private safeReturnUrl(): string {
    const url = this.returnUrl();
    return url && url.startsWith('/') && !url.startsWith('//') ? url : '/profile';
  }
}
