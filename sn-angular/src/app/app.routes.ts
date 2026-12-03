import { Routes } from '@angular/router';
import { authGuard, guestGuard } from './auth/auth.guards';
import { Login } from './auth/login/login';
import { Register } from './auth/register/register';
import { VerifyEmail } from './auth/verify-email/verify-email';
import { Profile } from './profile/profile';

export const routes: Routes = [
  { path: 'login', component: Login, canActivate: [guestGuard], title: 'Log in' },
  { path: 'register', component: Register, canActivate: [guestGuard], title: 'Sign up' },
  { path: 'verify-email', component: VerifyEmail, title: 'Email verification' },
  { path: 'profile', component: Profile, canActivate: [authGuard], title: 'Profile' },
  { path: '', redirectTo: 'profile', pathMatch: 'full' },
  { path: '**', redirectTo: '' },
];
