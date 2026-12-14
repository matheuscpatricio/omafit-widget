/*
  O consultor da vitrine só liga quando a conta VTEX está vinculada
  ao mesmo public_id. Um domínio .myvtex.com informado pelo cliente
  não basta.
*/

CREATE OR REPLACE FUNCTION public.get_vtex_widget_flags(p_shop_domain text, p_public_id text)
RETURNS TABLE (stylist_enabled boolean)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.widget_keys wk
    JOIN public.subscriptions s
      ON s.user_id = wk.user_id
     AND s.status = 'active'
    JOIN public.store_links sl
      ON sl.public_id = wk.public_id
     AND sl.platform = 'vtex'
     AND lower(sl.shop_domain) = lower(btrim(coalesce(p_shop_domain, '')))
    WHERE wk.public_id = p_public_id
      AND wk.status = 'active'
      AND wk.user_id IS NOT NULL
      AND right(lower(coalesce(p_shop_domain, '')), 12) = '.myvtex.com'
      AND (
        s.images_limit = -1
        OR s.images_limit > 0
        OR s.plan_id IS NOT NULL
      )
  );
$$;

REVOKE ALL ON FUNCTION public.get_vtex_widget_flags(text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_vtex_widget_flags(text, text) TO anon, authenticated, service_role;
