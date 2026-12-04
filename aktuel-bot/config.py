"""Bot ayarları. Değiştirmek istediğin her şey burada."""

# Instagram sayfa adı (görsellerin altına ve açıklamaya yazılır).
# Ortam değişkeni IG_HANDLE varsa o kullanılır.
IG_HANDLE = "aktuel.radari"

# X (Twitter) kullanıcı adı (@ olmadan). Boşsa X'te paylaşılmaz.
# Ortam değişkeni X_HANDLE varsa o kullanılır.
X_HANDLE = "aktuelradari"

# Marketler: kaynak, görünen ad, renkler, hashtag'ler.
# source: "bim" -> bim.com.tr resmi afiş sayfası, "akakce" -> akakce.com/brosurler/<slug>
MARKETS = {
    "bim": {
        "name": "BİM",
        "source": "bim",
        "color": "#E30613",
        "text_color": "#FFFFFF",
        "ig_username": "",  # gönderide etiketlenecek resmi hesap (boşsa etiket yok)
        "tags": ["bim", "bimaktüel", "bimaktuel", "bimindirim", "bimkatalog"],
    },
    "a101": {
        "name": "A101",
        "source": "akakce",
        "slug": "a101",
        "color": "#00A6E2",
        "text_color": "#FFFFFF",
        "ig_username": "",
        "tags": ["a101", "a101aktüel", "a101aktuel", "aldınaldın", "a101katalog"],
    },
    "sok": {
        "name": "ŞOK",
        "source": "akakce",
        "slug": "sok",
        "color": "#FFD400",
        "text_color": "#1B2A8C",
        "ig_username": "",
        "tags": ["şok", "şokaktüel", "sokaktuel", "şokmarket", "haftanınfırsatları"],
    },
    "migros": {
        "name": "Migros",
        "source": "akakce",
        "slug": "migros",
        "color": "#FF7A00",
        "text_color": "#FFFFFF",
        "ig_username": "",
        "tags": ["migros", "migroskop", "migrosaktüel", "migroskatalog", "moneyindirim"],
    },
    "carrefoursa": {
        "name": "CarrefourSA",
        "source": "akakce",
        "slug": "carrefoursa",
        "color": "#0A4DA2",
        "text_color": "#FFFFFF",
        "ig_username": "",
        "tags": ["carrefoursa", "carrefour", "carrefoursaaktüel", "carrefoursakatalog"],
    },
}

COMMON_TAGS = ["aktüel", "aktuelurunler", "aktüelkatalog", "indirim", "kampanya",
               "marketindirimleri", "haftanınindirimleri", "ucuzluk", "fırsat"]

# Başlığında bunlar geçen broşürler atlanır (marketlerin kendi sosyal medya postları,
# Akakçe'nin ürün özet sayfaları vb.). Küçük harfle yaz.
SKIP_TITLE_KEYWORDS = ["instagram", "facebook", "ürünleri"]

# Hangi broşürler paylaşılsın: başlangıcı bugünden en fazla X gün önce ...
MAX_DAYS_SINCE_START = 6
# ... ya da en fazla Y gün sonra olanlar ("Yarın BİM'de" içerikleri için).
MAX_DAYS_UNTIL_START = 3

# Bir broşürden en fazla kaç sayfa paylaşılsın.
# Instagram kaydırmalı gönderi en fazla 10 görsel alır; fazlası ayrı gönderilere bölünür.
MAX_POST_PAGES = 10
MAX_STORY_PAGES = 2   # Instagram API 24 saatte ~50 paylaşım (hikâyeler dahil) izin veriyor
CAROUSEL_SIZE = 10

# Bir çalıştırmada en fazla kaç broşür paylaşılsın. Instagram API 24 saatte sınırlı sayıda
# içerik (gönderi + hikâye) kabul ediyor; bot paylaşmadan önce kalan kotayı kontrol eder.
MAX_BROCHURES_PER_RUN = 5

# X (Twitter): bir broşür için en fazla kaç post (her postta 4 görsel; X post başına ücretli).
X_MAX_POSTS_PER_BROCHURE = 2

# Açıklamada listelenecek öne çıkan ürün sayısı.
CAPTION_TOP_PRODUCTS = 8

# Affiliate kısmı eklendiğinde açıklamaya düşülecek reklam etiketi.
AD_DISCLOSURE = ""  # örn. "#reklam #işbirliği"

# ---------------------------------------------------------------------------
# Günlük "Aynı ürün, farklı fiyat" paylaşımı (kaynak: marketfiyati.org.tr)
# ---------------------------------------------------------------------------
COMPARE_DAILY_COUNT = 5            # günde kaç ürün
COMPARE_MIN_MARKETS = 3            # ürün en az kaç markette satılıyor olmalı
COMPARE_MIN_SPREAD = 0.15          # en ucuz ile en pahalı arasında en az %15 fark
COMPARE_MIN_DIFF_TL = 10.0         # ... ve en az 10 TL fark
COMPARE_MAX_RATIO = 2.5            # en pahalı / en ucuz > 2.5 ise muhtemelen veri hatası, atla
COMPARE_NO_REPEAT_DAYS = 14        # aynı ürün 14 gün içinde tekrar paylaşılmaz
COMPARE_PAGES = 3                  # her arama için kaç sayfa (25 ürün/sayfa) taransın

# Fiyatların alınacağı bölge (mağaza fiyatları bölgeye göre değişir).
COMPARE_AREA_LABEL = "İstanbul / Kadıköy"
COMPARE_LAT = 40.9909
COMPARE_LON = 29.0303
COMPARE_RADIUS_KM = 5

# Karşılaştırmayı Reels videosu olarak da paylaş.
COMPARE_REEL = True
# "duel": günün en büyük farkı olan tek ürün için ~8 sn'lik animasyonlu fiyat düellosu (önerilen;
# kısa video tekrar izlenir, sonda "yoruma yaz" çağrısı var). "list": eski 5 ürünlük uzun video.
COMPARE_REEL_STYLE = "duel"
# Reels müziği: telifsiz bir mp3 dosyasının yolu (aktuel-bot klasörüne göre), ör. "assets/music/reel.mp3".
# Boşsa video sessiz yayınlanır. Telifli müzik koyma: Instagram videoyu sessize alabilir ya da kaldırabilir.
REEL_MUSIC = ""   # boşsa aşağıdaki 4 parça sırayla döner

# Taranacak ürün grupları (her gruptan günde en fazla 1 ürün seçilir).
COMPARE_KEYWORDS = [
    "süt", "yoğurt", "peynir", "yumurta", "tereyağı", "çay", "kahve", "makarna", "pirinç",
    "bulgur", "mercimek", "un", "şeker", "ayçiçek yağı", "zeytinyağı", "salça", "kola",
    "maden suyu", "meyve suyu", "çikolata", "bisküvi", "cips", "deterjan", "yumuşatıcı",
    "bulaşık", "şampuan", "diş macunu", "tuvalet kağıdı", "kağıt havlu", "bebek bezi",
    "ıslak mendil", "sabun", "zeytin", "reçel", "bal", "ton balığı", "sucuk", "gofret",
]

# ---------------------------------------------------------------------------
# RADAR: pazaryerlerinde fiyatı gerçekten düşen ürünler (kaynak: akakce.com)
# ---------------------------------------------------------------------------
RADAR_PER_RUN = 3                   # bir çalıştırmada kaç ürün (günde 2 çalıştırma = 6 ürün)
RADAR_MIN_DROP = 8                  # Akakçe listesinde en az %8 düşüş
RADAR_SCAN_PAGES = 8                # "fiyatı düşen ürünler" kaç sayfa taransın (32 ürün/sayfa)
RADAR_MAX_INSPECT = 60              # en fazla kaç ürün sayfası incelensin
RADAR_NO_REPEAT_DAYS = 7            # aynı ürün 7 gün tekrar paylaşılmaz
RADAR_MARKETPLACES = ["Trendyol", "Hepsiburada", "Amazon", "N11"]
# Kategori: Akakçe kategori adında bu parçalar geçenler öne alınır (kitle: ev/market alışverişi)...
RADAR_CATEGORY_PRIORITY = [
    "supurge", "camasir", "bulasik", "buzdolabi", "firin", "fritoz", "airfryer", "kahve", "cay",
    "tost", "blender", "mikser", "dograyici", "rondo", "kettle", "su-isitici", "utu", "tencere",
    "tava", "mutfak", "yemek", "catal", "bicak", "saklama", "termos", "yag", "deterjan",
    "temizlik", "yumusatici", "kagit", "bebek", "bez", "mama", "biberon", "oyuncak", "sampuan",
    "sac", "krem", "parfum", "makyaj", "cilt", "yuz", "dis", "tiras", "epilasyon", "bakim",
    "deodorant", "vitamin", "kedi", "kopek", "evcil", "nevresim", "havlu", "yastik", "yorgan",
    "battaniye", "isitici", "vantilator", "klima", "nem", "hava-temizleyici", "su-aritma",
    "televizyon", "cep-telefonu", "akilli-saat", "kulaklik", "ayakkabi", "mont", "canta",
]
# ... bunlar hiç paylaşılmaz (niş: PC parçası, yazılım, oyun, hırdavat, bahçe, balıkçılık).
RADAR_CATEGORY_BLOCK = [
    "ram", "ekran-karti", "islemci", "anakart", "bilgisayar-kasasi", "kasa-fani", "sogutucu",
    "ssd", "harddisk", "hard-disk", "termal", "power-supply", "isletim-sistemi", "yazilim",
    "antivirus", "oyun", "oyuncu", "ps5", "ps4", "playstation", "xbox", "nintendo", "mouse", "klavye",
    "monitor", "router", "modem", "wifi", "switch", "kablo", "matkap", "lokma", "tornavida",
    "testere", "taslama", "kompresor", "ufleme", "cim-bicme", "tirpan", "balik", "balikci", "olta",
    "aku", "guc-kaynagi", "jenerator", "lastik", "jant", "motosiklet", "kamp", "disk",
]
RADAR_MIN_LOW_DAYS = 30            # fiyat geçmişine göre en az 30 günün dibinde olmalı (%3 tolerans)
RADAR_MIN_DROP_VS_TYPICAL = 8      # ve son 60 günün ortanca fiyatından en az %8 ucuz
SEPET_PER_RUN = 2                  # her radar turunda kaç "sepette indirim / kupon" kartı
SEPET_SCAN_PAGES = 2               # akakce.com/sepette-indirimle-en-ucuz kaç sayfa taransın
SEPET_MAX_INSPECT = 25
RADAR_REEL = True                  # her radar turunun en iyi fırsatı için "Günün Fırsatı" Reels'i
RADAR_REEL_KEEP_DAYS = 14          # Reels yorum→DM otomasyonu kaç gün açık kalsın
RADAR_REEL_COMMENT_REPLIES = [     # yoruma herkese açık cevap (DM'e ek olarak)
    "Linki DM'den gönderdim 📩",
    "DM kutuna bak, link orada 📩",
    "Gönderdim, DM'den kontrol et 🎯",
    "Link DM'de seni bekliyor 📩",
]
RADAR_KEYWORD = "RADAR"             # hikâyeye bu kelimeyi yazana link DM'den gider
RADAR_DM_KEYWORDS = ["radar", "link", "lınk", "linki"]
SEPET_DM_TEXT = ("🛒 Sepette indirimli ürünün linki: {name}\n💰 {price} – {marketplace}{code}\n"
                 "Kampanya ve stoklar değişebilir, kaçırmadan bak! 👇\n"
                 "🔔 Her gün böyle fırsatlar için takip etmeyi unutma!")
RADAR_DM_TEXT = ("🎯 İşte radardaki ürünün linki: {name}\n💰 {price} – {marketplace}\n"
                 "Fiyatlar anlık değişebilir, kaçırmadan bak! 👇\n"
                 "🔔 Her gün böyle fırsatlar için takip etmeyi unutma!")

# Affiliate: onay gelince doldur. Bot ürün linkini buna göre dönüştürür.
#  "amazon": {"tag": "kodun-21"}                   -> amazon.com.tr/dp/ASIN?tag=kodun-21
#  "<pazaryeri>": {"template": "https://ag.../?ulp={url_enc}"}  -> ağ (deeplink) formatı
AFFILIATE = {}

# ---------------------------------------------------------------------------
# Saatlik otomatik çalıştırma (--auto). GitHub zamanlanmış görevleri bazen atladığı için
# bot her saat uyanır ve zamanı gelmiş, bugün yapılmamış işleri yapar.
# ---------------------------------------------------------------------------
AUTO_START_HOUR = 7          # bu saatten önce paylaşım yok (TR saati)
AUTO_END_HOUR = 23           # bu saatten sonra paylaşım yok
COMPARE_HOUR = 9             # fiyat karşılaştırması bu saatten sonra (günde 1)
RADAR_SLOTS = [("ogle", 12), ("aksam", 20)]   # radar turları ve başlama saatleri

# Instagram 24 saatlik paylaşım kotası yönetimi (gönderi + hikâye + Reels hepsi sayılır).
IG_RESERVE_FOR_PRIORITY = 12   # broşürler paylaşılırken radar ve karşılaştırma için ayrılan hak
COMPARE_MAX_STORIES = 3        # karşılaştırmadan kaç hikâye (kapak + ilk ürünler)

# ---------------------------------------------------------------------------
# Müzik: vidIQ ile üretilen 4 özgün, telifsiz parça. Reels ve hikâyelerde sırayla döner.
# ---------------------------------------------------------------------------
MUSIC_TRACKS = [
    "assets/music/1_pop_funk.mp3",
    "assets/music/2_tropical_house.mp3",
    "assets/music/3_radar_synth.mp3",
    "assets/music/4_akustik_pop.mp3",
]
STORY_VIDEO = True            # hikâyeleri müzikli kısa videoya çevir
STORY_VIDEO_SECONDS = 10      # hikâye videosu süresi; müzik bu süreye göre kırpılır/döngülenir
