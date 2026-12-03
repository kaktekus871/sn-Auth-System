import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../auth.service';
import { ResendVerification } from '../resend-verification/resend-verification';

type VerifyStatus = 'loading' | 'success' | 'invalid' | 'failed';

@Component({
  selector: 'app-verify-email',
  imports: [RouterLink, ResendVerification],
  templateUrl: './verify-email.html',
})
export class VerifyEmail implements OnInit {
  private auth = inject(AuthService);

  /** Bound from the ?token= query parameter. */
  token = input<string>();

  status = signal<VerifyStatus>('loading');

  ngOnInit(): void {
    const token = this.token();
    if (!token) {
      this.status.set('invalid');
      return;
    }

    this.auth.verifyEmail(token).subscribe({
      next: () => this.status.set('success'),
      error: (err: HttpErrorResponse) =>
        this.status.set(err.status === 400 || err.status === 422 ? 'invalid' : 'failed'),
    });
  }
}
