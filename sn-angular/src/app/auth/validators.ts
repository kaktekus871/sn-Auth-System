import { ValidatorFn } from '@angular/forms';

/** Requires a dot in the domain part, matching the backend EmailStr validation. */
export const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Same rule as the users_username_format CHECK constraint. */
export const USERNAME_PATTERN = /^[A-Za-z0-9_]+$/;

/** Group validator: password and confirmPassword must be equal. */
export const passwordsMatch: ValidatorFn = (group) => {
  const password = group.get('password')?.value;
  const confirm = group.get('confirmPassword')?.value;
  return password && confirm && password !== confirm ? { passwordsMismatch: true } : null;
};
