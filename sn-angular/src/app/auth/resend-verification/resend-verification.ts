import { Component, OnInit, inject, input, signal } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { AuthService } from '../auth.service';
import { EMAIL_PATTERN } from '../validators';

type ResendStatus = 'idle' | 'sending' | 'sent' | 'failed';

@Component({
  selector: 'app-resend-verification',
  imports: [ReactiveFormsModule],
  templateUrl: './resend-verification.html',
})
export class ResendVerification implements OnInit {
  private auth = inject(AuthService);

  initialEmail = input<string>('');

  status = signal<ResendStatus>('idle');
  email = new FormControl('', {
    nonNullable: true,
    validators: [Validators.required, Validators.pattern(EMAIL_PATTERN)],
  });

  ngOnInit(): void {
    if (this.initialEmail()) {
      this.email.setValue(this.initialEmail());
    }
  }

  send(): void {
    if (this.email.invalid) {
      this.email.markAsTouched();
      return;
    }
    this.status.set('sending');
    this.auth.resendVerification(this.email.value).subscribe({
      next: () => this.status.set('sent'),
      error: () => this.status.set('failed'),
    });
  }
}
