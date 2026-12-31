-- Rollback for supabase/migrations/20261231100000_drop_legacy_merchants_read_tryon_images_policy.sql
-- Backup of storage.objects policy "Merchants read their try-on images" (project lhkgnirolvbmomeduoaj), saved 2026-12-31 before drop.
-- pg_policies: permissive=PERMISSIVE, roles={authenticated}, cmd=SELECT, with_check=NULL
-- qual:
-- ((bucket_id = 'tryon-images'::text) AND (EXISTS ( SELECT 1
--    FROM tryon_sessions session
--   WHERE ((session.user_id = auth.uid()) AND ((COALESCE(session.model_image, ''::text) ~~ (('%'::text || objects.name) || '%'::text)) OR (COALESCE(session.result_image, ''::text) ~~ (('%'::text || objects.name) || '%'::text)))))))
--
-- Ready-to-run recreate statement (rollback):
CREATE POLICY "Merchants read their try-on images"
ON storage.objects
AS PERMISSIVE
FOR SELECT
TO authenticated
USING (
  ((bucket_id = 'tryon-images'::text) AND (EXISTS ( SELECT 1
   FROM tryon_sessions session
  WHERE ((session.user_id = auth.uid()) AND ((COALESCE(session.model_image, ''::text) ~~ (('%'::text || objects.name) || '%'::text)) OR (COALESCE(session.result_image, ''::text) ~~ (('%'::text || objects.name) || '%'::text)))))))
);
