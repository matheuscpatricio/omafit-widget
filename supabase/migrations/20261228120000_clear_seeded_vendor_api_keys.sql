/*
  Remove the previously seeded vendor API key from api_config.

  Only rows that still contain the compromised seeded value are cleared.
  Keys that a merchant later replaced are left unchanged.
  The plaintext value is not stored in this migration.
*/

CREATE EXTENSION IF NOT EXISTS pgcrypto;

UPDATE public.api_config
SET
  key_value = '',
  updated_at = now()
WHERE key_name = 'fashn_api_key'
  AND encode(digest(key_value, 'sha256'), 'hex') = '50a5d5bda81449471fc1bf96f18e07cba3b47cdfa0e3e91938bf727786b4792b';
