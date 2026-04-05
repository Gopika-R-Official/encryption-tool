# Secure File Encryption Tool

A command-line tool for AES-256 file encryption, built with DevSecOps principles.
Supports password-based key derivation, key rotation, CI/CD pipeline integration,
and Docker deployment.

## Features

- AES-256-CBC encryption with PBKDF2 key derivation (200,000 iterations)
- Three password input methods: environment variable, key file, interactive prompt
- Key rotation — re-encrypt files with a new password without exposing plaintext
- Timestamped audit logging for every operation
- CI/CD ready — pipeline simulation included
- Fully containerized with Docker

## Tech Stack

- Python 3.11
- `cryptography` library (AES-256, PBKDF2-HMAC-SHA256)
- Docker

## Project Structure