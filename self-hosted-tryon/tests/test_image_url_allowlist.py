import unittest

from app.image_url_allowlist import is_allowed_tryon_image_url


class ImageUrlAllowlistTests(unittest.TestCase):
    def test_allows_store_and_storage_hosts(self):
        self.assertTrue(
            is_allowed_tryon_image_url(
                "https://lhkgnirolvbmomeduoaj.supabase.co/storage/v1/object/sign/tryon-images/a.jpg"
            )
        )
        self.assertTrue(is_allowed_tryon_image_url("https://cdn.shopify.com/s/files/photo.jpg"))
        self.assertTrue(is_allowed_tryon_image_url("https://loja.vtexassets.com/arquivos/foto.jpg"))
        self.assertTrue(is_allowed_tryon_image_url("https://omafit.co/images/garment.jpg"))
        self.assertTrue(
            is_allowed_tryon_image_url(
                "https://dcdn-us.mitiendanube.com/stores/006/994/912/products/sueter.jpg"
            )
        )
        self.assertTrue(is_allowed_tryon_image_url("https://cdn.tiendanube.com/stores/photo.jpg"))
        self.assertTrue(
            is_allowed_tryon_image_url("https://arrascaneta.lojavirtualnuvem.com.br/photo.jpg")
        )
        self.assertTrue(is_allowed_tryon_image_url("https://loja.nuvemshop.com.br/photo.jpg"))

    def test_rejects_internal_and_non_https_urls(self):
        self.assertFalse(is_allowed_tryon_image_url("http://cdn.shopify.com/a.jpg"))
        self.assertFalse(is_allowed_tryon_image_url("https://169.254.169.254/latest/meta-data"))
        self.assertFalse(is_allowed_tryon_image_url("https://evil.example/a.jpg"))
        self.assertFalse(is_allowed_tryon_image_url("https://user:pass@cdn.shopify.com/a.jpg"))
        self.assertFalse(is_allowed_tryon_image_url("https://notmitiendanube.com/photo.jpg"))
        self.assertFalse(is_allowed_tryon_image_url("not a url"))


if __name__ == "__main__":
    unittest.main()
