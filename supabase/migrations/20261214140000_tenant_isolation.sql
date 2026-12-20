/*
  Isola dados de loja e de comprador.

  - Funções SECURITY DEFINER que apagam contas ou devolvem cota/e-mail
    deixam de ser executáveis por anon e authenticated.
  - A view de CRM deixa de ser legível por esses papéis.
  - Sessões de provador com user_id nulo só aparecem para o dono do produto.
  - Insert anônimo em sessões e analytics é removido (as Edge Functions usam service_role).
  - Colunas de cobrança não são mais graváveis pelo usuário logado.
  - Leitura anônima de widget_keys, tokens da Shopify e catálogo inteiro é removida.
  - Tabela de medidas de uma loja já vinculada a outra conta não pode ser regravada.
*/

REVOKE ALL ON FUNCTION public.delete_user_and_related_data(uuid) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.delete_user_and_related_data(uuid) TO service_role;

REVOKE ALL ON FUNCTION public.check_shop_has_credits(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.check_shop_has_credits(text) TO service_role;

REVOKE ALL ON FUNCTION public.get_user_tryon_count(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.get_user_tryon_count(text) TO service_role;

REVOKE ALL ON TABLE public.crm_stores_view FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE public.crm_stores_view TO service_role;

DROP POLICY IF EXISTS "Anon can validate active widgets by public_id" ON public.widget_keys;

DROP POLICY IF EXISTS "Public and users can view stores" ON public.shopify_stores;
DROP POLICY IF EXISTS "Users can view own shopify stores" ON public.shopify_stores;
DROP POLICY IF EXISTS "Users can view their own Shopify stores" ON public.shopify_stores;

CREATE POLICY "Users can view own shopify stores"
  ON public.shopify_stores
  FOR SELECT
  TO authenticated
  USING (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS "Public can read products for try-on" ON public.products;

DROP POLICY IF EXISTS "Public can insert tryon sessions" ON public.tryon_sessions;
DROP POLICY IF EXISTS "Public can insert tryon sessions via widget" ON public.tryon_sessions;
DROP POLICY IF EXISTS "Authenticated users can insert tryon sessions" ON public.tryon_sessions;
DROP POLICY IF EXISTS "Authenticated users can view own tryon sessions" ON public.tryon_sessions;
DROP POLICY IF EXISTS "Authenticated users can update own tryon sessions" ON public.tryon_sessions;
DROP POLICY IF EXISTS "Authenticated users can delete own tryon sessions" ON public.tryon_sessions;

CREATE POLICY "Authenticated users can insert tryon sessions"
  ON public.tryon_sessions
  FOR INSERT
  TO authenticated
  WITH CHECK (user_id = (SELECT auth.uid()));

CREATE POLICY "Authenticated users can view own tryon sessions"
  ON public.tryon_sessions
  FOR SELECT
  TO authenticated
  USING (
    user_id = (SELECT auth.uid())
    OR (
      user_id IS NULL
      AND EXISTS (
        SELECT 1
        FROM public.products
        WHERE products.id::text = tryon_sessions.product_id
          AND products.user_id = (SELECT auth.uid())
      )
    )
  );

CREATE POLICY "Authenticated users can update own tryon sessions"
  ON public.tryon_sessions
  FOR UPDATE
  TO authenticated
  USING (user_id = (SELECT auth.uid()))
  WITH CHECK (user_id = (SELECT auth.uid()));

CREATE POLICY "Authenticated users can delete own tryon sessions"
  ON public.tryon_sessions
  FOR DELETE
  TO authenticated
  USING (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS "Authenticated users can view measurements from own sessions" ON public.user_measurements;

CREATE POLICY "Authenticated users can view measurements from own sessions"
  ON public.user_measurements
  FOR SELECT
  TO authenticated
  USING (
    EXISTS (
      SELECT 1
      FROM public.tryon_sessions
      WHERE tryon_sessions.id = user_measurements.tryon_session_id
        AND (
          tryon_sessions.user_id = (SELECT auth.uid())
          OR (
            tryon_sessions.user_id IS NULL
            AND EXISTS (
              SELECT 1
              FROM public.products
              WHERE products.id::text = tryon_sessions.product_id
                AND products.user_id = (SELECT auth.uid())
            )
          )
        )
    )
  );

DROP POLICY IF EXISTS "Public can insert session analytics via widget" ON public.session_analytics;

CREATE OR REPLACE FUNCTION public.protect_subscription_billing_columns()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = public
AS $$
BEGIN
  IF coalesce(auth.role(), '') <> 'authenticated' THEN
    RETURN NEW;
  END IF;

  IF TG_OP = 'INSERT' THEN
    NEW.user_id := auth.uid();
    NEW.plan_id := 'basic';
    NEW.status := 'active';
    NEW.images_limit := 100;
    NEW.images_used := 0;
    NEW.period_start := now();
    NEW.period_end := now() + interval '1 month';
    RETURN NEW;
  END IF;

  NEW.user_id := OLD.user_id;
  NEW.plan_id := OLD.plan_id;
  NEW.status := OLD.status;
  NEW.images_limit := OLD.images_limit;
  NEW.images_used := OLD.images_used;
  NEW.period_start := OLD.period_start;
  NEW.period_end := OLD.period_end;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS protect_subscription_billing_columns ON public.subscriptions;
CREATE TRIGGER protect_subscription_billing_columns
  BEFORE INSERT OR UPDATE ON public.subscriptions
  FOR EACH ROW
  EXECUTE FUNCTION public.protect_subscription_billing_columns();

CREATE OR REPLACE FUNCTION public.protect_shopify_shop_billing_columns()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = public
AS $$
BEGIN
  IF coalesce(auth.role(), '') <> 'authenticated' THEN
    RETURN NEW;
  END IF;

  IF TG_OP = 'INSERT' THEN
    NEW.user_id := auth.uid();
    NEW.plan := 'free';
    NEW.billing_status := 'pending';
    NEW.images_used_month := 0;
    NEW.images_included := 0;
    NEW.price_per_extra_image := 0;
    NEW.shopify_app_subscription_id := NULL;
    NEW.shopify_usage_line_item_id := NULL;
    RETURN NEW;
  END IF;

  NEW.user_id := OLD.user_id;
  NEW.shop_domain := OLD.shop_domain;
  NEW.plan := OLD.plan;
  NEW.billing_status := OLD.billing_status;
  NEW.images_used_month := OLD.images_used_month;
  NEW.images_included := OLD.images_included;
  NEW.price_per_extra_image := OLD.price_per_extra_image;
  NEW.shopify_app_subscription_id := OLD.shopify_app_subscription_id;
  NEW.shopify_usage_line_item_id := OLD.shopify_usage_line_item_id;
  NEW.billing_cycle_start := OLD.billing_cycle_start;
  NEW.billing_cycle_end := OLD.billing_cycle_end;
  NEW.last_billed_images := OLD.last_billed_images;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS protect_shopify_shop_billing_columns ON public.shopify_shops;
CREATE TRIGGER protect_shopify_shop_billing_columns
  BEFORE INSERT OR UPDATE ON public.shopify_shops
  FOR EACH ROW
  EXECUTE FUNCTION public.protect_shopify_shop_billing_columns();

CREATE OR REPLACE FUNCTION public.size_chart_owner_user_id(p_shop_domain text)
RETURNS uuid
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
  SELECT owner_id
  FROM (
    SELECT user_id AS owner_id
    FROM public.shopify_shops
    WHERE user_id IS NOT NULL
      AND lower(shop_domain) = lower(btrim(coalesce(p_shop_domain, '')))
    UNION ALL
    SELECT user_id
    FROM public.widget_keys
    WHERE user_id IS NOT NULL
      AND (
        lower(coalesce(shop_domain, '')) = lower(btrim(coalesce(p_shop_domain, '')))
        OR lower(coalesce(domain, '')) = lower(btrim(coalesce(p_shop_domain, '')))
      )
  ) owners
  WHERE owner_id IS NOT NULL
  LIMIT 1;
$$;

REVOKE ALL ON FUNCTION public.size_chart_owner_user_id(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.size_chart_owner_user_id(text) TO anon, authenticated, service_role;

CREATE OR REPLACE FUNCTION public.reject_foreign_size_chart_domain()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  owner uuid;
BEGIN
  IF coalesce(auth.role(), '') <> 'authenticated' THEN
    RETURN NEW;
  END IF;
  IF NEW.shop_domain IS NULL OR btrim(NEW.shop_domain) = '' THEN
    RETURN NEW;
  END IF;

  owner := public.size_chart_owner_user_id(NEW.shop_domain);
  IF owner IS NOT NULL AND owner IS DISTINCT FROM auth.uid() THEN
    RAISE EXCEPTION 'shop_domain belongs to another account';
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS reject_foreign_size_chart_domain ON public.size_charts;
CREATE TRIGGER reject_foreign_size_chart_domain
  BEFORE INSERT OR UPDATE ON public.size_charts
  FOR EACH ROW
  EXECUTE FUNCTION public.reject_foreign_size_chart_domain();
