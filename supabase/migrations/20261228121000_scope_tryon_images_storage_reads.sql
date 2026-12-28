/*
  Scope reads of the private tryon-images bucket.

  - Anonymous clients can no longer read customer model photos.
  - Product garment inputs remain readable by anon, matching the previous
    public catalog image use.
  - Authenticated dashboard users can read only objects referenced by their
    own try-on sessions or products.
*/

DROP POLICY IF EXISTS "Anon read tryon input folders only" ON storage.objects;
DROP POLICY IF EXISTS "Authenticated read all tryon-images" ON storage.objects;
DROP POLICY IF EXISTS "Authenticated read own tryon-images" ON storage.objects;
DROP POLICY IF EXISTS "Anon read tryon garment inputs only" ON storage.objects;

CREATE POLICY "Anon read tryon garment inputs only"
ON storage.objects
FOR SELECT
TO anon
USING (
  bucket_id = 'tryon-images'
  AND split_part(name, '/', 1) = 'tryon-garments'
);

CREATE POLICY "Authenticated read own tryon-images"
ON storage.objects
FOR SELECT
TO authenticated
USING (
  bucket_id = 'tryon-images'
  AND (
    EXISTS (
      SELECT 1
      FROM public.tryon_sessions s
      WHERE (
        s.user_id = (SELECT auth.uid())
        OR (
          s.user_id IS NULL
          AND EXISTS (
            SELECT 1
            FROM public.products p
            WHERE p.id::text = s.product_id
              AND p.user_id = (SELECT auth.uid())
          )
        )
      )
      AND (
        position(storage.objects.name in coalesce(s.model_image, '')) > 0
        OR position(storage.objects.name in coalesce(s.result_image, '')) > 0
      )
    )
    OR EXISTS (
      SELECT 1
      FROM public.products p
      WHERE p.user_id = (SELECT auth.uid())
        AND position(storage.objects.name in coalesce(p.garment_image, '')) > 0
    )
  )
);
