from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class SiteSetting(models.Model):
    """Singleton settings for restaurant branding and optional welcome splash."""

    DEFAULT_RESTAURANT_NAME = "🏨 የሆቴልና ሬስቶራንት ዲጂታል ሜኑ"

    custom_restaurant_name = models.CharField(
        max_length=150,
        blank=True,
        default="",
        help_text="Optional custom restaurant name. Leave blank to display the default bilingual title.",
    )
    logo = models.ImageField(
        upload_to="branding/",
        max_length=500,
        blank=True,
        null=True,
        help_text="Optional rounded logo shown in the customer header and welcome splash.",
    )
    welcome_image = models.ImageField(
        upload_to="branding/",
        max_length=500,
        blank=True,
        null=True,
        help_text="Optional full-screen 4-second welcome splash image on menu load.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Restaurant Branding & Welcome Splash"
        verbose_name_plural = "Restaurant Branding & Welcome Splash"

    def __str__(self) -> str:
        return self.display_name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls) -> "SiteSetting":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def display_name(self) -> str:
        name = (self.custom_restaurant_name or "").strip()
        return name if name else self.DEFAULT_RESTAURANT_NAME


HotelSetting = SiteSetting


class MenuItem(models.Model):
    """Bilingual dish or beverage item on the hotel & restaurant digital menu."""

    MAX_TODAYS_SPECIALS = 5

    class Category(models.TextChoices):
        BREAKFAST = "breakfast", "Breakfast / ቁርስ"
        LUNCH = "lunch", "Lunch / ምሳ"
        DINNER = "dinner", "Dinner / እራት"
        DRINKS = "drinks", "Drinks / መጠጦች"
        DESSERTS = "desserts", "Desserts / ጣፋጭ"

    CATEGORY_META = {
        "breakfast": {"en": "Breakfast", "am": "ቁርስ", "emoji": "🍳"},
        "lunch": {"en": "Lunch", "am": "ምሳ", "emoji": "🍲"},
        "dinner": {"en": "Dinner", "am": "እራት", "emoji": "🍽️"},
        "drinks": {"en": "Drinks", "am": "መጠጦች", "emoji": "☕"},
        "desserts": {"en": "Desserts", "am": "ጣፋጭ", "emoji": "🍰"},
    }

    TAG_META = {
        "vegan": {"en": "Vegan", "am": "ጾም", "emoji": "🌱"},
        "non_fasting": {"en": "Non-Fasting", "am": "የፍስግ", "emoji": "🍖"},
        "gluten_free": {"en": "Gluten-Free", "am": "ከግሉተን ነጻ", "emoji": "🌾"},
        "chef_special": {"en": "Chef Special", "am": "የሼፍ ልዩ", "emoji": "👨‍🍳"},
    }

    TAG_ALIASES = {
        "vegan": "vegan",
        "ጾም": "vegan",
        "fasting": "vegan",
        "non-fasting": "non_fasting",
        "non_fasting": "non_fasting",
        "non fasting": "non_fasting",
        "የፍስግ": "non_fasting",
        "gluten-free": "gluten_free",
        "gluten_free": "gluten_free",
        "gluten free": "gluten_free",
        "ከግሉተን ነጻ": "gluten_free",
        "chef special": "chef_special",
        "chef_special": "chef_special",
        "chef-special": "chef_special",
        "የሼፍ ልዩ": "chef_special",
    }

    name = models.CharField(max_length=150)
    name_amharic = models.CharField(max_length=150, blank=True, default="")
    description = models.TextField(blank=True, default="")
    description_amharic = models.TextField(blank=True, default="")
    price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Price in ETB")
    category = models.CharField(
        max_length=32,
        choices=Category.choices,
        default=Category.LUNCH,
    )
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text='Dietary tags such as ["vegan", "non_fasting", "gluten_free", "chef_special"]',
    )
    image = models.ImageField(upload_to="menu_items/", max_length=500, blank=True, null=True)
    image_url = models.URLField(max_length=500, blank=True, default="")
    available = models.BooleanField(
        default=True,
        help_text="Master visibility flag. Uncheck to remove from customer menu & staff list.",
    )
    unavailable_today_date = models.DateField(
        blank=True,
        null=True,
        help_text="Set to today's date to mark 'Unavailable Today'; resets automatically tomorrow.",
    )
    is_todays_special = models.BooleanField(
        default=False,
        help_text="Feature in Today's Specials carousel (max 5 items).",
    )
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Menu Item"
        verbose_name_plural = "Menu Items"

    def __str__(self) -> str:
        if self.name_amharic:
            return f"{self.name_amharic} / {self.name}"
        return self.name

    @classmethod
    def normalize_tags(cls, raw_tags) -> list[str]:
        if not raw_tags:
            return []
        if not isinstance(raw_tags, list):
            raise ValidationError({"tags": "Tags must be a JSON list."})
        normalized = []
        for item in raw_tags:
            if not isinstance(item, str):
                continue
            key = cls.TAG_ALIASES.get(item.strip().lower(), item.strip())
            if key and key not in normalized:
                normalized.append(key)
        return normalized

    @property
    def is_unavailable_today(self) -> bool:
        return self.unavailable_today_date == timezone.localdate()

    @property
    def resolved_image_url(self) -> str:
        if self.image:
            try:
                if getattr(settings, "USE_CLOUDINARY", False) or self.image.storage.exists(self.image.name):
                    return self.image.url
            except Exception:
                pass
        return self.image_url or ""

    @property
    def category_emoji(self) -> str:
        return self.CATEGORY_META.get(self.category, {}).get("emoji", "🍽️")

    def get_tags_display(self) -> list[dict]:
        result = []
        for tag in self.tags or []:
            key = self.TAG_ALIASES.get(str(tag).strip().lower(), str(tag).strip())
            meta = self.TAG_META.get(key)
            if meta:
                result.append({"key": key, **meta})
            else:
                result.append({"key": key, "en": key, "am": key, "emoji": "🏷️"})
        return result

    def clean(self):
        super().clean()
        self.tags = self.normalize_tags(self.tags)
        if self.price is not None and self.price < 0:
            raise ValidationError({"price": "Price cannot be negative."})
        if self.is_todays_special and self.available:
            existing = MenuItem.objects.filter(
                is_todays_special=True,
                available=True,
            )
            if self.pk:
                existing = existing.exclude(pk=self.pk)
            if existing.count() >= self.MAX_TODAYS_SPECIALS:
                raise ValidationError(
                    {
                        "is_todays_special": (
                            f"Maximum of {self.MAX_TODAYS_SPECIALS} Today's Specials allowed. "
                            "Remove one before adding another."
                        )
                    }
                )
