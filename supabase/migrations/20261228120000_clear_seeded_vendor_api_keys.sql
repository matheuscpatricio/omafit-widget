/*
  Remove vendor API keys that were previously seeded into api_config.

  Runtime provider credentials belong in environment secrets, not in
  per-user table rows. This migration blanks matching vendor key rows.
  It does not print or reinsert secret values.
*/

UPDATE public.api_config
SET
  key_value = '',
  updated_at = now()
WHERE key_name = 'fashn_api_key'
  AND key_value <> '';
