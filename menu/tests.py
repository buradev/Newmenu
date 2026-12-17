import io
import tempfile
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from .models import MenuItem, SiteSetting

User = get_user_model()


def make_test_png(name: str = "test.png") -> SimpleUploadedFile:
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), color=(212, 165, 116)).save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


class DigitalMenuTests(TestCase):
    def setUp(self):
        self.client_api = APIClient()
        self.staff_user = User.objects.create_user(
            username="staff",
            password="staffpassword123",
            is_staff=True,
            is_superuser=True,
        )
        self.regular_user = User.objects.create_user(
            username="guest",
            password="guestpassword123",
            is_staff=False,
        )
        self.items = [
            MenuItem.objects.create(
                name=f"Dish {i}",
                name_amharic=f"ምግብ {i}",
                description=f"Description {i}",
                description_amharic=f"መግለጫ {i}",
                price=100 + i * 50,
                category=MenuItem.Category.LUNCH if i % 2 == 0 else MenuItem.Category.BREAKFAST,
                tags=["vegan"] if i % 2 == 0 else ["non_fasting", "gluten_free"],
                sort_order=i,
            )
            for i in range(1, 8)
        ]

    def test_site_setting_singleton_and_default_name(self):
        s1 = SiteSetting.get_solo()
        self.assertEqual(s1.pk, 1)
        self.assertEqual(s1.display_name, SiteSetting.DEFAULT_RESTAURANT_NAME)

        s2 = SiteSetting(custom_restaurant_name="Addis Luxury Hotel")
        s2.save()
        self.assertEqual(s2.pk, 1)
        self.assertEqual(SiteSetting.objects.count(), 1)
        self.assertEqual(SiteSetting.get_solo().display_name, "Addis Luxury Hotel")

    def test_customer_menu_default_branding_and_no_splash(self):
        resp = self.client.get(reverse("customer_menu"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, SiteSetting.DEFAULT_RESTAURANT_NAME)
        self.assertNotContains(resp, 'id="welcome-splash"')
        self.assertContains(resp, 'id="specials-section" class="px-4 pt-4 hidden"')
        for label in ["All", "Breakfast", "Lunch", "Dinner", "Drinks", "Desserts"]:
            self.assertContains(resp, label)
        for tag in ["Vegan", "Non-Fasting", "Gluten-Free", "Chef Special"]:
            self.assertContains(resp, tag)

    def test_customer_menu_with_welcome_image_and_custom_branding(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                setting = SiteSetting.get_solo()
                setting.custom_restaurant_name = "Skylight Bistro"
                setting.logo = make_test_png("logo.png")
                setting.welcome_image = make_test_png("welcome.png")
                setting.save()

                resp = self.client.get(reverse("customer_menu"))
                self.assertEqual(resp.status_code, 200)
                self.assertContains(resp, "Skylight Bistro")
                self.assertContains(resp, 'id="welcome-splash"')
                self.assertContains(resp, "Skip →")

    def test_unavailable_today_resets_automatically_next_day(self):
        item = self.items[0]
        today = timezone.localdate()

        item.unavailable_today_date = today
        item.save()
        self.assertTrue(item.is_unavailable_today)

        item.unavailable_today_date = today - timedelta(days=1)
        item.save()
        self.assertFalse(item.is_unavailable_today)

    def test_staff_dashboard_auth_protection(self):
        # Unauthenticated redirects to staff login
        resp = self.client.get(reverse("staff_dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/staff/login/", resp["Location"])

        # Non-staff user is redirected back to login
        self.client.force_login(self.regular_user)
        resp = self.client.get(reverse("staff_dashboard"))
        self.assertEqual(resp.status_code, 302)

        # Staff user can log in via login page and view dashboard
        self.client.logout()
        login_resp = self.client.post(
            reverse("staff_login"),
            {"username": "staff", "password": "staffpassword123"},
        )
        self.assertEqual(login_resp.status_code, 302)
        self.assertEqual(login_resp["Location"], "/staff/")

        dash_resp = self.client.get(reverse("staff_dashboard"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, "Today's Specials Curator")

    def test_staff_api_permissions_and_unavailable_today_toggle(self):
        item = self.items[0]
        url = reverse("menu-item-set-unavailable-today", args=[item.id])

        # Unauthenticated rejected
        resp = self.client_api.patch(url)
        self.assertIn(resp.status_code, (401, 403))

        # Non-staff rejected
        self.client_api.force_authenticate(user=self.regular_user)
        resp = self.client_api.patch(url)
        self.assertEqual(resp.status_code, 403)

        # Staff toggles unavailable today on and off
        self.client_api.force_authenticate(user=self.staff_user)
        resp_on = self.client_api.patch(url, format="json")
        self.assertEqual(resp_on.status_code, 200)
        self.assertTrue(resp_on.data["is_unavailable_today"])
        self.assertEqual(resp_on.data["unavailable_today_date"], timezone.localdate().isoformat())

        resp_off = self.client_api.patch(url, format="json")
        self.assertEqual(resp_off.status_code, 200)
        self.assertFalse(resp_off.data["is_unavailable_today"])
        self.assertIsNone(resp_off.data["unavailable_today_date"])

    def test_staff_api_todays_special_max_five_enforced(self):
        self.client_api.force_authenticate(user=self.staff_user)

        for item in self.items[:5]:
            url = reverse("menu-item-set-todays-special", args=[item.id])
            resp = self.client_api.patch(url, format="json")
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(resp.data["is_todays_special"])

        # 6th special must be rejected server-side
        sixth_url = reverse("menu-item-set-todays-special", args=[self.items[5].id])
        resp_sixth = self.client_api.patch(sixth_url, format="json")
        self.assertEqual(resp_sixth.status_code, 400)
        self.assertIn("Maximum of 5", resp_sixth.data["detail"])

        # Removing one allows adding another
        remove_url = reverse("menu-item-set-todays-special", args=[self.items[0].id])
        self.assertEqual(self.client_api.patch(remove_url, format="json").status_code, 200)
        self.assertEqual(self.client_api.patch(sixth_url, format="json").status_code, 200)

        # Model clean() also enforces max 5
        seventh = self.items[6]
        seventh.is_todays_special = True
        with self.assertRaises(ValidationError):
            seventh.clean()

    def test_public_menu_api_filtering(self):
        hidden = MenuItem.objects.create(
            name="Hidden Item",
            price="100.00",
            category=MenuItem.Category.DRINKS,
            available=False,
        )
        resp = self.client_api.get("/api/menu/?category=lunch&tag=vegan")
        self.assertEqual(resp.status_code, 200)
        returned_ids = {item["id"] for item in resp.data}
        self.assertNotIn(hidden.id, returned_ids)
        for item in resp.data:
            self.assertEqual(item["category"], "lunch")
            self.assertIn("vegan", item["tags"])

    def test_admin_index_quick_link_and_singleton_redirect(self):
        self.client.force_login(self.staff_user)
        admin_index = self.client.get("/admin/")
        self.assertEqual(admin_index.status_code, 200)
        self.assertContains(admin_index, "Restaurant Branding &amp; Welcome Splash")

        changelist = self.client.get("/admin/menu/sitesetting/")
        self.assertEqual(changelist.status_code, 302)
        self.assertIn("/admin/menu/sitesetting/1/change/", changelist["Location"])

        change_page = self.client.get("/admin/menu/sitesetting/1/change/")
        self.assertEqual(change_page.status_code, 200)
        self.assertContains(change_page, "custom_restaurant_name")

    def test_admin_image_uploads_with_long_filenames(self):
        self.client.force_login(self.staff_user)
        long_name = ("long_image_filename_" * 7) + ".png"

        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                setting = SiteSetting.get_solo()
                site_resp = self.client.post(
                    f"/admin/menu/sitesetting/{setting.pk}/change/",
                    {
                        "custom_restaurant_name": "Addis Grand",
                        "welcome_image": make_test_png(long_name),
                    },
                )
                self.assertEqual(site_resp.status_code, 302)
                setting.refresh_from_db()
                self.assertTrue(bool(setting.welcome_image))

                item = self.items[0]
                item_resp = self.client.post(
                    f"/admin/menu/menuitem/{item.pk}/change/",
                    {
                        "name": item.name,
                        "name_amharic": item.name_amharic,
                        "description": item.description,
                        "description_amharic": item.description_amharic,
                        "price": str(item.price),
                        "category": item.category,
                        "tags": "[]",
                        "image": make_test_png(long_name),
                        "image_url": "",
                        "available": "on",
                        "sort_order": str(item.sort_order),
                    },
                )
                self.assertEqual(item_resp.status_code, 302)
                item.refresh_from_db()
                self.assertTrue(bool(item.image))

    def test_staff_qr_code_endpoint(self):
        qr_url = reverse("staff_menu_qr")

        # Unauthenticated redirects to login
        anon_resp = self.client.get(qr_url)
        self.assertEqual(anon_resp.status_code, 302)
        self.assertIn("/staff/login/", anon_resp["Location"])

        # Staff user receives valid PNG QR code
        self.client.force_login(self.staff_user)
        resp = self.client.get(qr_url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "image/png")
        self.assertTrue(resp.content.startswith(b"\x89PNG"))

        dl_resp = self.client.get(f"{qr_url}?download=1")
        self.assertEqual(dl_resp.status_code, 200)
        self.assertIn("attachment", dl_resp["Content-Disposition"])

    def test_customer_menu_ui_updates(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                setting = SiteSetting.get_solo()
                setting.welcome_image = make_test_png("welcome.png")
                setting.save()

                resp = self.client.get(reverse("customer_menu"))
                self.assertEqual(resp.status_code, 200)
                self.assertContains(resp, "Skip →")
                self.assertNotContains(resp, "ዝለል / Skip")
                self.assertNotContains(resp, "እንኳን በደህና መጡ")
                self.assertContains(resp, 'class="px-2 flex-1"')
