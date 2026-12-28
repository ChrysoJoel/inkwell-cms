#!/bin/sh
set -eu
umask 077
set -C
if [ -e .env ]; then
  echo "Keeping existing .env"
  exit 0
fi
password=$(openssl rand -hex 24)
key=$(openssl rand -hex 48)
{
  cat .env.example
  printf '\nSECRET_KEY=%s\nPOSTGRES_PASSWORD=%s\nDATABASE_URL=postgresql://cms:%s@localhost:5432/cms\n' "$key" "$password" "$password"
} > .env
