-- Auth System database schema (PostgreSQL 14+)
-- Run this script once against an empty database.

CREATE EXTENSION IF NOT EXISTS citext;

-- Registered users
CREATE TABLE users (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username      CITEXT      NOT NULL UNIQUE,
    email         CITEXT      NOT NULL UNIQUE,
    password_hash TEXT        NOT NULL,
    is_verified   BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT users_username_format CHECK (username ~ '^[A-Za-z0-9_]{3,32}$'),
    CONSTRAINT users_email_length    CHECK (char_length(email) <= 254)
);

-- One-time email verification tokens (only SHA-256 hashes are stored)
CREATE TABLE email_verification_tokens (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id     BIGINT      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  BYTEA       NOT NULL UNIQUE,
    expires_at  TIMESTAMPTZ NOT NULL,
    used_at     TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT evt_token_hash_len        CHECK (octet_length(token_hash) = 32),
    CONSTRAINT evt_expires_after_created CHECK (expires_at > created_at)
);

CREATE INDEX idx_evt_user_id ON email_verification_tokens(user_id);

-- Refresh tokens for JWT sessions (only SHA-256 hashes are stored)
CREATE TABLE refresh_tokens (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id     BIGINT      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  BYTEA       NOT NULL UNIQUE,
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT rt_token_hash_len CHECK (octet_length(token_hash) = 32)
);

CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);
