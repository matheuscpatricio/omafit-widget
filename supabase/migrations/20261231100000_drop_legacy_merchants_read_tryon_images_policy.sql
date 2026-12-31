/*
  Drop the legacy storage policy "Merchants read their try-on images" on storage.objects.

  Reads of the private tryon-images bucket by authenticated users are covered by
  "Authenticated read own tryon-images". The rollback statement is kept in
  supabase/rollback/restore_merchants_read_tryon_images_policy.sql.
*/

DROP POLICY IF EXISTS "Merchants read their try-on images" ON storage.objects;
