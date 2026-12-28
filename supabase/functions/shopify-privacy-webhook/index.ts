import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "jsr:@supabase/supabase-js@2";
import { verifyShopifyWebhook } from "../_shared/shopify-webhook-verify.ts";

const TOPICS = new Set([
  "customers/data_request",
  "customers/redact",
  "shop/redact",
]);

function normalizeShop(value: string | null | undefined): string {
  return String(value || "")
    .trim()
    .toLowerCase()
    .replace(/^https?:\/\//, "")
    .replace(/\/.*$/, "");
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") {
    return new Response("Method not allowed", { status: 405 });
  }

  const secret = Deno.env.get("SHOPIFY_API_SECRET")?.trim();
  if (!secret) {
    console.error("[shopify-privacy-webhook] missing SHOPIFY_API_SECRET");
    return new Response("Server misconfigured", { status: 500 });
  }

  const rawBody = await req.text();
  const hmac = req.headers.get("X-Shopify-Hmac-Sha256");
  const topic = req.headers.get("X-Shopify-Topic") || "";
  const shopHeader = normalizeShop(req.headers.get("X-Shopify-Shop-Domain"));

  const valid = await verifyShopifyWebhook(rawBody, hmac, secret);
  if (!valid) {
    return new Response("Invalid webhook signature", { status: 401 });
  }

  if (!TOPICS.has(topic)) {
    return new Response(JSON.stringify({ ok: true, ignored: true }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }

  let payload: {
    shop_domain?: string;
    customer?: { email?: string };
  } = {};
  try {
    payload = rawBody ? JSON.parse(rawBody) : {};
  } catch {
    return new Response("Invalid JSON body", { status: 400 });
  }

  const shopDomain = normalizeShop(payload.shop_domain) || shopHeader;
  if (!shopDomain || (shopHeader && shopHeader !== shopDomain)) {
    return new Response("Shop domain mismatch", { status: 400 });
  }

  if (topic === "customers/data_request") {
    return new Response(JSON.stringify({ ok: true }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }

  const supabase = createClient(
    Deno.env.get("SUPABASE_URL") ?? "",
    Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "",
  );

  if (topic === "shop/redact") {
    const { data: analyticsRows, error: analyticsLookupError } = await supabase
      .from("session_analytics")
      .select("tryon_session_id")
      .eq("shop_domain", shopDomain);
    if (analyticsLookupError) {
      console.error("[shopify-privacy-webhook] shop analytics lookup failed");
      return new Response("Delete failed", { status: 500 });
    }

    const sessionIds = Array.from(
      new Set(
        (analyticsRows || [])
          .map((row) => String(row.tryon_session_id || "").trim())
          .filter(Boolean),
      ),
    );

    if (sessionIds.length > 0) {
      const { error: sessionByIdError } = await supabase
        .from("tryon_sessions")
        .update({ model_image: "", result_image: null, customer_email: "" })
        .in("id", sessionIds);
      if (sessionByIdError) {
        console.error("[shopify-privacy-webhook] shop session redact by analytics failed");
        return new Response("Delete failed", { status: 500 });
      }
    }

    const { error: sessionByNameError } = await supabase
      .from("tryon_sessions")
      .update({ model_image: "", result_image: null, customer_email: "" })
      .eq("shop_name", shopDomain);
    if (sessionByNameError) {
      console.error("[shopify-privacy-webhook] shop session redact by name failed");
      return new Response("Delete failed", { status: 500 });
    }

    const { error: analyticsError } = await supabase
      .from("session_analytics")
      .delete()
      .eq("shop_domain", shopDomain);
    if (analyticsError) {
      console.error("[shopify-privacy-webhook] shop analytics delete failed");
      return new Response("Delete failed", { status: 500 });
    }

    return new Response(JSON.stringify({ ok: true }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }

  const email = String(payload.customer?.email || "").trim().toLowerCase();
  if (!email) {
    return new Response(JSON.stringify({ ok: true, skipped: true }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }

  const { error: sessionError } = await supabase
    .from("tryon_sessions")
    .update({ model_image: "", result_image: null, customer_email: "" })
    .eq("shop_name", shopDomain)
    .eq("customer_email", email);
  if (sessionError) {
    console.error("[shopify-privacy-webhook] customer session redact failed");
    return new Response("Delete failed", { status: 500 });
  }

  return new Response(JSON.stringify({ ok: true }), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
});
