from django.core.management.base import BaseCommand

from menu.models import MenuItem, SiteSetting

SAMPLE_ITEMS = [
    # Breakfast
    {
        "name": "Chechebsa Royal",
        "name_amharic": "ጨጨብሳ ሮያል",
        "description": "Warm shredded flatbread sautéed in spiced berbere and purified butter, served with honey and Greek yogurt.",
        "description_amharic": "በበርበሬና በቅቤ የተጠበሰ ቂጣ ከማርና ከእርጎ ጋር የሚቀርብ።",
        "price": "380.00",
        "category": MenuItem.Category.BREAKFAST,
        "tags": ["non_fasting", "chef_special"],
        "sort_order": 1,
        "is_todays_special": True,
    },
    {
        "name": "Fasting Ful Medames",
        "name_amharic": "የጾም ፉል",
        "description": "Slow-simmered fava beans topped with fresh diced tomatoes, jalapeños, red onions, and olive oil with warm bread.",
        "description_amharic": "በቲማቲም፣ በቃሪያ፣ በቀይ ሽንኩርትና በወይራ ዘይት የተዘጋጀ ፉል ከዳቦ ጋር።",
        "price": "290.00",
        "category": MenuItem.Category.BREAKFAST,
        "tags": ["vegan"],
        "sort_order": 2,
        "is_todays_special": False,
    },
    {
        "name": "Highland Herb Omelette",
        "name_amharic": "ኦምሌት በቅመም",
        "description": "Three farm-fresh eggs folded with caramelized onions, bell peppers, aged cheese, and roasted potatoes.",
        "description_amharic": "ከአይብ፣ ከሽንኩርትና ከቃሪያ ጋር የተጠበሰ እንቁላል ከተጠበሰ ድንች ጋር።",
        "price": "340.00",
        "category": MenuItem.Category.BREAKFAST,
        "tags": ["non_fasting", "gluten_free"],
        "sort_order": 3,
        "is_todays_special": False,
    },
    # Lunch
    {
        "name": "Beyaynetu Grand Platter",
        "name_amharic": "ልዩ በያይነቱ",
        "description": "Vibrant assortment of misir wot, kik alicha, gomen, shiro, and beetroot salad over 100% teff injera.",
        "description_amharic": "ምስር ወጥ፣ ክክ አልጫ፣ ጎመን፣ ሽሮና ቀይ ስር በጤፍ እንጀራ ላይ የቀረበ።",
        "price": "520.00",
        "category": MenuItem.Category.LUNCH,
        "tags": ["vegan", "gluten_free"],
        "sort_order": 4,
        "is_todays_special": True,
    },
    {
        "name": "Doro Wot Signature",
        "name_amharic": "ልዩ ዶሮ ወጥ",
        "description": "Ethiopia's iconic slow-braised chicken stew in spiced berbere and niter kibbeh with soft-boiled egg and ayib.",
        "description_amharic": "በባህላዊ ቅመማ ቅመምና በቅቤ የበሰለ ዶሮ ወጥ ከእንቁላልና ከአይብ ጋር።",
        "price": "780.00",
        "category": MenuItem.Category.LUNCH,
        "tags": ["non_fasting", "gluten_free", "chef_special"],
        "sort_order": 5,
        "is_todays_special": True,
    },
    {
        "name": "Tagliatelle al Tartufo",
        "name_amharic": "ታግሊያቴሌ ፓስታ",
        "description": "Silky ribbon pasta tossed with wild mushrooms, roasted garlic cream, and freshly shaved parmesan.",
        "description_amharic": "በእንጉዳይ፣ በነጭ ሽንኩርትና በፓርሜዛን አይብ የተዘጋጀ ፓስታ።",
        "price": "640.00",
        "category": MenuItem.Category.LUNCH,
        "tags": ["non_fasting"],
        "sort_order": 6,
        "is_todays_special": False,
    },
    # Dinner
    {
        "name": "Special Kitfo",
        "name_amharic": "ልዩ ክትፎ",
        "description": "Finely minced prime beef warmed in spiced clarified butter and mitmita, served with ayib, gomen, and kocho.",
        "description_amharic": "በቅቤና በሚጥሚጣ የተለወሰ ጥራት ያለው ስጋ ከአይብ፣ ከጎመንና ከቆጮ ጋር።",
        "price": "890.00",
        "category": MenuItem.Category.DINNER,
        "tags": ["non_fasting", "gluten_free", "chef_special"],
        "sort_order": 7,
        "is_todays_special": False,
    },
    {
        "name": "Shekla Tibs",
        "name_amharic": "የሸክላ ጥብስ",
        "description": "Sizzling tender beef cubes seared with rosemary, garlic, and green chili, served in a hot clay pot.",
        "description_amharic": "በሮዝሜሪና በነጭ ሽንኩርት የተጠበሰ የበሬ ሥጋ በጋለ ሸክላ የሚቀርብ።",
        "price": "850.00",
        "category": MenuItem.Category.DINNER,
        "tags": ["non_fasting", "gluten_free"],
        "sort_order": 8,
        "is_todays_special": False,
    },
    {
        "name": "Grilled Nile Perch",
        "name_amharic": "የተጠበሰ ዓሣ",
        "description": "Herb-marinated lake Nile perch fillet served with saffron rice, charred lemon, and seasonal vegetables.",
        "description_amharic": "በቅመም የተጠበሰ የዓሣ ፍሌት ከሩዝና ከአትክልት ጋር።",
        "price": "760.00",
        "category": MenuItem.Category.DINNER,
        "tags": ["gluten_free"],
        "sort_order": 9,
        "is_todays_special": False,
    },
    # Drinks
    {
        "name": "Traditional Jebena Buna",
        "name_amharic": "የጀበና ቡና",
        "description": "Freshly roasted Yirgacheffe single-origin coffee brewed in a clay jebena, served with aromatic rue.",
        "description_amharic": "በሸክላ ጀበና የተፈላ ትኩስ የይርጋጨፌ ቡና ከጤና አዳም ጋር።",
        "price": "140.00",
        "category": MenuItem.Category.DRINKS,
        "tags": ["vegan", "gluten_free"],
        "sort_order": 10,
        "is_todays_special": False,
    },
    {
        "name": "Golden Tej (Honey Wine)",
        "name_amharic": "ወርቃማ ጠጅ",
        "description": "House-crafted Ethiopian honey wine aged with gesho hops, served chilled in a traditional berele flask.",
        "description_amharic": "ከንጹህ ማርና ጌሾ የተዘጋጀ ባህላዊ ጠጅ በብርሌ የሚቀርብ።",
        "price": "260.00",
        "category": MenuItem.Category.DRINKS,
        "tags": ["vegan", "gluten_free"],
        "sort_order": 11,
        "is_todays_special": False,
    },
    {
        "name": "Spiced Mango & Avocado Spritzer",
        "name_amharic": "የማንጎና አቮካዶ ጁስ",
        "description": "Layered fresh Ethiopian mango and creamy avocado puree finished with lime zest and sparkling water.",
        "description_amharic": "ትኩስ የማንጎና የአቮካዶ ጭማቂ ከሎሚ ጋር።",
        "price": "220.00",
        "category": MenuItem.Category.DRINKS,
        "tags": ["vegan", "gluten_free"],
        "sort_order": 12,
        "is_todays_special": False,
    },
    # Desserts
    {
        "name": "Ethiopian Coffee Tiramisu",
        "name_amharic": "የቡና ቲራሚሱ",
        "description": "Mascarpone cream layered with espresso-soaked sponge crafted from roasted Harrar coffee beans.",
        "description_amharic": "በሐረር ቡናና በማስካርፖኔ ክሬም የተዘጋጀ ጣፋጭ ቲራሚሱ።",
        "price": "390.00",
        "category": MenuItem.Category.DESSERTS,
        "tags": ["non_fasting", "chef_special"],
        "sort_order": 13,
        "is_todays_special": False,
    },
    {
        "name": "Warm Honey & Cardamom Baklava",
        "name_amharic": "የማር ባክላቫ",
        "description": "Crisp golden phyllo pastry layered with toasted pistachios and drizzled with Tigray white honey syrup.",
        "description_amharic": "በለውዝና በነጭ ማር የተዘጋጀ ጣፋጭ ባክላቫ።",
        "price": "320.00",
        "category": MenuItem.Category.DESSERTS,
        "tags": ["vegan"],
        "sort_order": 14,
        "is_todays_special": False,
    },
]


class Command(BaseCommand):
    help = "Seed initial bilingual hotel & restaurant menu items and default SiteSetting."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing menu items before seeding.",
        )

    def handle(self, *args, **options):
        SiteSetting.get_solo()

        if options["reset"]:
            MenuItem.objects.all().delete()

        created_count = 0
        for item_data in SAMPLE_ITEMS:
            _, created = MenuItem.objects.get_or_create(
                name=item_data["name"],
                defaults=item_data,
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Menu seeding complete ({created_count} created, {MenuItem.objects.count()} total items)."
            )
        )
