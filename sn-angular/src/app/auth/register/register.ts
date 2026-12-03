import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';
import { AuthService } from '../auth.service';
import { EMAIL_PATTERN, USERNAME_PATTERN, passwordsMatch } from '../validators';

@Component({
  selector: 'app-register',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './register.html',
})
export class Register {
  private fb = inject(NonNullableFormBuilder);
  private auth = inject(AuthService);

  submitting = signal(false);
  registeredEmail = signal<string | null>(null);
  serverError = signal<string | null>(null);

  form = this.fb.group(
    {
      username: ['', [
        Validators.required,
        Validators.minLength(3),
        Validators.maxLength(32),
        Validators.pattern(USERNAME_PATTERN),
      ]],
      email: ['', [Validators.required, Validators.maxLength(254), Validators.pattern(EMAIL_PATTERN)]],
      password: ['', [Validators.required, Validators.minLength(8), Validators.maxLength(128)]],
      confirmPassword: ['', Validators.required],
    },
    { validators: passwordsMatch },
  );

  submit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.submitting.set(true);
    this.serverError.set(null);
    const { confirmPassword, ...data } = this.form.getRawValue();

    this.auth
      .register(data)
      .pipe(finalize(() => this.submitting.set(false)))
      .subscribe({
        next: (user) => this.registeredEmail.set(user.email),
        error: (err: HttpErrorResponse) => {
          const field: unknown = err.error?.detail?.field;
          if (err.status === 409 && (field === 'username' || field === 'email')) {
            this.form.controls[field].setErrors({ taken: true });
          } else {
            this.serverError.set('Registration failed. Please try again later.');
          }
        },
      });
  }
}
