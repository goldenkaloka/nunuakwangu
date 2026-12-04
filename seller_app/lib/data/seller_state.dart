import 'package:flutter/foundation.dart';

import 'api_client.dart';

enum OrderStatus { mpya, imelipwa, imewasilishwa, imeghairiwa }

const productArts = ['art_dress', 'art_shirt', 'art_kanga', 'art_sandal'];

OrderStatus statusFromBucket(String bucket) => switch (bucket) {
  'wamelipa' => OrderStatus.imelipwa,
  'wamepokea' => OrderStatus.imewasilishwa,
  'zilizoghairiwa' => OrderStatus.imeghairiwa,
  _ => OrderStatus.mpya,
};

class GalleryImage {
  const GalleryImage({required this.id, required this.url});

  factory GalleryImage.fromJson(Map<String, dynamic> json) => GalleryImage(
    id: (json['id'] as num?)?.toInt() ?? 0,
    url: json['url'] as String? ?? '',
  );

  final int id;
  final String url;
}

class SellerBanner {
  const SellerBanner({
    required this.id,
    required this.title,
    this.subtitle = '',
    this.imageUrl,
    this.productName,
    this.ctaText = 'Nunua Sasa',
    this.active = true,
  });

  factory SellerBanner.fromJson(Map<String, dynamic> json) => SellerBanner(
    id: (json['id'] as num?)?.toInt() ?? 0,
    title: json['title'] as String? ?? '',
    subtitle: json['subtitle'] as String? ?? '',
    imageUrl: json['image'] as String?,
    productName: json['product_name'] as String?,
    ctaText: json['cta_text'] as String? ?? 'Nunua Sasa',
    active: json['is_active'] != false,
  );

  final int id;
  final String title;
  final String subtitle;
  final String? imageUrl;
  final String? productName;
  final String ctaText;
  final bool active;
}

class Category {
  Category({required this.id, required this.name, this.products = 0});

  factory Category.fromJson(Map<String, dynamic> json) => Category(
    id: (json['id'] as num?)?.toInt() ?? 0,
    name: json['name'] as String? ?? '',
    products: (json['products'] as num?)?.toInt() ?? 0,
  );

  final int id;
  final String name;
  final int products;
}

class Product {
  Product({
    this.id = 0,
    required this.name,
    required this.price,
    this.discountPrice,
    required this.stock,
    required this.art,
    this.imageUrl,
    this.slug = '',
    this.url = '',
    this.shortUrl = '',
    this.shareCode = '',
    this.active = true,
    this.featured = false,
    this.displayOrder = 999,
    this.description = '',
    this.category,
    this.gallery = const [],
  });

  factory Product.fromJson(Map<String, dynamic> json, {required String art}) {
    return Product(
      id: (json['id'] as num?)?.toInt() ?? 0,
      name: json['name'] as String? ?? '',
      price: (json['price'] as num?)?.toInt() ?? 0,
      discountPrice: (json['discount_price'] as num?)?.toInt(),
      stock: (json['stock'] as num?)?.toInt() ?? 0,
      art: art,
      imageUrl: json['image'] as String?,
      slug: json['slug'] as String? ?? '',
      url: json['url'] as String? ?? '',
      shortUrl: json['short_url'] as String? ?? '',
      shareCode: json['share_code'] as String? ?? '',
      active: json['active'] != false,
      featured: json['featured'] == true,
      displayOrder: (json['display_order'] as num?)?.toInt() ?? 999,
      description: json['description'] as String? ?? '',
      category: json['category'] as String?,
      gallery: [
        for (final item in json['gallery'] as List<dynamic>? ?? [])
          GalleryImage.fromJson(item as Map<String, dynamic>),
      ],
    );
  }

  final int id;
  final String name;
  final int price;
  final int? discountPrice;
  final int stock;
  final String art;
  final String? imageUrl;
  final String slug;
  final String url;
  final String shortUrl;
  final String shareCode;
  final bool active;
  final bool featured;
  final int displayOrder;
  final String description;
  final String? category;
  final List<GalleryImage> gallery;

  bool get hasDiscount => discountPrice != null && discountPrice! < price;
  int get finalPrice => hasDiscount ? discountPrice! : price;
  int get discountPercent =>
      hasDiscount ? (price - discountPrice!) * 100 ~/ price : 0;
  String get shareCodeValue => shareCode.isNotEmpty ? shareCode : 'NK$id';
}

class OrderLine {
  const OrderLine({
    required this.name,
    required this.quantity,
    required this.unitPrice,
    required this.subtotal,
  });

  factory OrderLine.fromJson(Map<String, dynamic> json) => OrderLine(
    name: json['name'] as String? ?? 'Bidhaa',
    quantity: (json['quantity'] as num?)?.toInt() ?? 1,
    unitPrice: (json['unit_price'] as num?)?.toInt() ?? 0,
    subtotal: (json['subtotal'] as num?)?.toInt() ?? 0,
  );

  final String name;
  final int quantity;
  final int unitPrice;
  final int subtotal;
}

class SellerOrder {
  SellerOrder({
    this.id = 0,
    required this.buyer,
    required this.code,
    required this.items,
    required this.amount,
    required this.status,
    required this.tint,
    this.phone = '',
    this.createdAt,
    this.lines = const [],
    this.rawStatus = 'pending',
    this.rawStatusLabel = 'Inasubiri',
    this.paymentStatus = 'unpaid',
    this.paymentStatusLabel = 'Haijalipwa',
    this.paymentMethodLabel = 'Malipo mtandaoni',
    this.region = '',
    this.address = '',
    this.notes = '',
    this.subtotal = 0,
    this.platformFee = 0,
    this.sellerAmount = 0,
    this.isProtected = false,
    this.protectionHolding = false,
    this.otpRequired = false,
    this.otpVerified = false,
    this.buyerConfirmed = false,
  });

  factory SellerOrder.fromJson(Map<String, dynamic> json, {required int tint}) {
    return SellerOrder(
      id: (json['id'] as num?)?.toInt() ?? 0,
      buyer: json['customer_name'] as String? ?? 'Mteja',
      code: json['number'] as String? ?? '',
      items: json['items_label'] as String? ?? 'Bidhaa',
      amount: (json['amount'] as num?)?.toInt() ?? 0,
      status: statusFromBucket(json['bucket'] as String? ?? 'mpya'),
      tint: tint,
      phone: json['customer_phone'] as String? ?? '',
      createdAt: DateTime.tryParse(json['created_at'] as String? ?? ''),
      lines: [
        for (final line in json['items'] as List<dynamic>? ?? [])
          OrderLine.fromJson(line as Map<String, dynamic>),
      ],
      rawStatus: json['status'] as String? ?? 'pending',
      rawStatusLabel: json['status_label'] as String? ?? 'Inasubiri',
      paymentStatus: json['payment_status'] as String? ?? 'unpaid',
      paymentStatusLabel:
          json['payment_status_label'] as String? ?? 'Haijalipwa',
      paymentMethodLabel:
          json['payment_method_label'] as String? ?? 'Malipo mtandaoni',
      region: json['region'] as String? ?? '',
      address: json['address'] as String? ?? '',
      notes: json['notes'] as String? ?? '',
      subtotal: (json['subtotal'] as num?)?.toInt() ?? 0,
      platformFee: (json['platform_fee'] as num?)?.toInt() ?? 0,
      sellerAmount: (json['seller_amount'] as num?)?.toInt() ?? 0,
      isProtected: json['is_protected'] == true,
      protectionHolding: json['protection_holding'] == true,
      otpRequired: json['otp_required'] == true,
      otpVerified: json['otp_verified'] == true,
      buyerConfirmed: json['buyer_confirmed_at'] != null,
    );
  }

  final int id;
  final String buyer;
  final String code;
  final String items;
  final int amount;
  OrderStatus status;
  final int tint;
  final String phone;
  final DateTime? createdAt;
  final List<OrderLine> lines;
  String rawStatus;
  String rawStatusLabel;
  String paymentStatus;
  String paymentStatusLabel;
  String paymentMethodLabel;
  final String region;
  final String address;
  final String notes;
  final int subtotal;
  final int platformFee;
  final int sellerAmount;
  bool isProtected;
  bool protectionHolding;
  bool otpRequired;
  bool otpVerified;
  bool buyerConfirmed;

  bool get paid => paymentStatus == 'paid';
  bool get delivered => rawStatus == 'delivered';
  bool get cancelled => rawStatus == 'cancelled';
  bool get open => !delivered && !cancelled;
  String get timeLabel => createdAt == null ? '' : timeAgo(createdAt!);
}

class Payout {
  const Payout({
    required this.amount,
    required this.date,
    required this.released,
  });

  factory Payout.fromJson(Map<String, dynamic> json) {
    final created = DateTime.tryParse(json['created_at'] as String? ?? '');
    final channel = json['channel'] as String? ?? 'M-Pesa';
    final day = created == null
        ? ''
        : '${created.day} ${monthTitle[created.month - 1]}';
    return Payout(
      amount: (json['amount'] as num?)?.toInt() ?? 0,
      date: '$day · $channel',
      released: json['status'] == 'completed',
    );
  }

  final int amount;
  final String date;
  final bool released;
}

class SellerState extends ChangeNotifier {
  SellerState([this._api]);

  SellerState.demo() : _api = null {
    categories.addAll([
      Category(id: 1, name: 'Nguo', products: 2),
      Category(id: 2, name: 'Viatu', products: 1),
    ]);
    products.addAll([
      Product(
        id: 1,
        name: 'Kitenge Dress',
        price: 50000,
        discountPrice: 45000,
        stock: 12,
        art: 'art_dress',
        slug: 'kitenge-dress',
        category: 'Nguo',
      ),
      Product(
        id: 2,
        name: 'Ankara Shirt',
        price: 28000,
        stock: 5,
        art: 'art_shirt',
        slug: 'ankara-shirt',
        category: 'Nguo',
      ),
      Product(
        id: 3,
        name: 'Kanga Set',
        price: 35000,
        stock: 0,
        art: 'art_kanga',
        slug: 'kanga-set',
      ),
      Product(
        id: 4,
        name: 'Leather Sandals',
        price: 32000,
        stock: 8,
        art: 'art_sandal',
        slug: 'leather-sandals',
        category: 'Viatu',
      ),
    ]);
    orders.addAll([
      SellerOrder(
        id: 1,
        buyer: 'Amina Mwinyi',
        code: 'NK-4821',
        items: 'Kitenge Dress × 1',
        amount: 45000,
        status: OrderStatus.mpya,
        tint: 0,
        phone: '0754000111',
        createdAt: DateTime.now().subtract(const Duration(minutes: 4)),
        rawStatusLabel: 'Inasubiri',
      ),
      SellerOrder(
        id: 2,
        buyer: 'Juma Kessy',
        code: 'NK-4820',
        items: 'Ankara Shirt × 2',
        amount: 56000,
        status: OrderStatus.imelipwa,
        tint: 1,
        phone: '0754000222',
        paymentStatus: 'paid',
        paymentStatusLabel: 'Imelipwa',
        rawStatus: 'confirmed',
        rawStatusLabel: 'Imethibitishwa',
        sellerAmount: 55160,
        platformFee: 840,
        subtotal: 56000,
        createdAt: DateTime.now().subtract(const Duration(hours: 1)),
        lines: const [
          OrderLine(
            name: 'Ankara Shirt',
            quantity: 2,
            unitPrice: 28000,
            subtotal: 56000,
          ),
        ],
      ),
      SellerOrder(
        id: 3,
        buyer: 'Neema Paul',
        code: 'NK-4818',
        items: 'Leather Sandals × 1',
        amount: 32000,
        status: OrderStatus.mpya,
        tint: 2,
        createdAt: DateTime.now().subtract(const Duration(hours: 3)),
      ),
      SellerOrder(
        id: 4,
        buyer: 'Salma Juma',
        code: 'NK-4815',
        items: 'Kanga Set × 2',
        amount: 70000,
        status: OrderStatus.imelipwa,
        tint: 3,
        paymentStatus: 'paid',
        paymentStatusLabel: 'Imelipwa',
        sellerAmount: 68950,
        platformFee: 1050,
        subtotal: 70000,
        createdAt: DateTime.now().subtract(const Duration(days: 1)),
      ),
      SellerOrder(
        id: 5,
        buyer: 'Baraka John',
        code: 'NK-4811',
        items: 'Ankara Shirt × 1',
        amount: 28000,
        status: OrderStatus.imewasilishwa,
        tint: 1,
        paymentStatus: 'paid',
        paymentStatusLabel: 'Imelipwa',
        rawStatus: 'delivered',
        rawStatusLabel: 'Imewasilishwa',
        sellerAmount: 27580,
        platformFee: 420,
        subtotal: 28000,
        createdAt: DateTime.now().subtract(const Duration(days: 2)),
      ),
    ]);
    payouts.addAll(const [
      Payout(amount: 45000, date: '27 Nov · M-Pesa', released: true),
      Payout(amount: 28000, date: '26 Nov · M-Pesa', released: false),
      Payout(amount: 56000, date: '25 Nov · M-Pesa', released: true),
    ]);
    shopName = 'Juma Fashions';
    sellerFirstName = 'Juma';
    shopSlug = 'juma-fashions';
    shopLink = 'nunuakwangu.com/store/juma-fashions';
    shopUrl = 'https://nunuakwangu.com/store/juma-fashions';
    shopWhatsapp = '255712345678';
    shopLocation = 'Kariakoo, Dar es Salaam';
    shopBio = 'Nguo za kisasa kwa bei nafuu.';
    lipaType = 'M-Pesa Till';
    lipaNumber = '5432100';
    lipaName = 'JUMA FASHIONS TILL';
    streakDays = 12;
    goalDone = 3;
    salesToday = 84000;
    totalSales = 1240000;
    totalOrders = 37;
    viewsCount = 1840;
    salesTrend = const [18000, 0, 42000, 26000, 0, 57000, 84000];
    protectedTotal = 214500;
    heldCount = 3;
    walletPending = 214500;
    totalWithdrawn = 980000;
    canWithdraw = true;
    unsettledTotal = 126000;
    unsettledCount = 2;
  }

  final ApiClient? _api;

  bool loading = false;
  String? error;

  String sellerFirstName = 'Mteja';
  String shopName = 'Duka langu';
  String shopSlug = 'duka-langu';
  String shopLink = 'nunuakwangu.com/store/duka-langu';
  String shopUrl = 'https://nunuakwangu.com/store/duka-langu';
  String shopExperience = 'classic';
  String shopThemeColor = '#0F172A';
  String? shopLogo;
  String shopWhatsapp = '';
  String shopPhone = '';
  String shopLocation = '';
  String shopBio = '';
  String shopInstagram = '';
  String shopTiktok = '';
  String lipaType = '';
  String lipaNumber = '';
  String lipaName = '';
  bool shopActive = true;
  int streakDays = 0;
  int goalDone = 0;
  int goalTarget = 5;
  int salesToday = 0;
  int totalSales = 0;
  int totalOrders = 0;
  int viewsCount = 0;
  List<int> salesTrend = const [];
  int protectedTotal = 0;
  int heldCount = 0;
  int walletPending = 0;
  int totalWithdrawn = 0;
  bool canWithdraw = false;
  int unsettledTotal = 0;
  int unsettledCount = 0;
  bool motionEnabled = true;

  final List<Category> categories = [];
  final List<Product> products = [];
  final List<SellerOrder> orders = [];
  final List<Payout> payouts = [];
  final List<SellerBanner> banners = [];

  int get newOrderCount =>
      orders.where((o) => o.status == OrderStatus.mpya).length;
  int get paidOrderCount =>
      orders.where((o) => o.status == OrderStatus.imelipwa).length;
  int get deliveredCount =>
      orders.where((o) => o.status == OrderStatus.imewasilishwa).length;
  int get cancelledCount =>
      orders.where((o) => o.status == OrderStatus.imeghairiwa).length;

  Future<void> load() async {
    final api = _api;
    if (api == null) return;
    loading = true;
    error = null;
    notifyListeners();
    try {
      final responses = await Future.wait([
        api.get('/api/seller/v1/overview/'),
        api.get('/api/seller/v1/products/'),
        api.get('/api/seller/v1/orders/'),
        api.get('/api/seller/v1/money/'),
        api.get('/api/seller/v1/banners/'),
      ]);
      _applyOverview(responses[0]);
      _applyProducts(responses[1]);
      _applyOrders(responses[2]);
      _applyMoney(responses[3]);
      _applyBanners(responses[4]);
    } on ApiException catch (exception) {
      error = exception.message;
      rethrow;
    } finally {
      loading = false;
      notifyListeners();
    }
  }

  void _applyStore(Map<String, dynamic> store) {
    shopName = store['name'] as String? ?? shopName;
    shopSlug = store['slug'] as String? ?? shopSlug;
    shopLink = store['link'] as String? ?? shopLink;
    shopUrl = store['url'] as String? ?? 'https://$shopLink';
    shopExperience = store['experience'] as String? ?? shopExperience;
    shopThemeColor = store['theme_color'] as String? ?? shopThemeColor;
    shopLogo = store['logo'] as String? ?? shopLogo;
    shopWhatsapp = store['whatsapp'] as String? ?? shopWhatsapp;
    shopPhone = store['phone'] as String? ?? shopPhone;
    shopLocation = store['location'] as String? ?? shopLocation;
    shopBio = store['bio'] as String? ?? shopBio;
    shopInstagram = store['instagram'] as String? ?? shopInstagram;
    shopTiktok = store['tiktok'] as String? ?? shopTiktok;
    lipaType = store['lipa_namba_type'] as String? ?? lipaType;
    lipaNumber = store['lipa_namba_number'] as String? ?? lipaNumber;
    lipaName = store['lipa_namba_name'] as String? ?? lipaName;
    shopActive = store['is_active'] != false;
    viewsCount = (store['views'] as num?)?.toInt() ?? viewsCount;
  }

  void _applyOverview(Map<String, dynamic> data) {
    final seller = data['seller'] as Map<String, dynamic>? ?? {};
    final store = data['store'] as Map<String, dynamic>? ?? {};
    final stats = data['stats'] as Map<String, dynamic>? ?? {};
    sellerFirstName = seller['first_name'] as String? ?? sellerFirstName;
    _applyStore(store);
    streakDays = (stats['streak_days'] as num?)?.toInt() ?? 0;
    goalDone = (stats['goal_done'] as num?)?.toInt() ?? 0;
    goalTarget = (stats['goal_target'] as num?)?.toInt() ?? 5;
    salesToday = (stats['sales_today'] as num?)?.toInt() ?? 0;
    totalSales = (stats['total_sales'] as num?)?.toInt() ?? 0;
    totalOrders = (stats['total_orders'] as num?)?.toInt() ?? 0;
    protectedTotal = (stats['protected_total'] as num?)?.toInt() ?? 0;
    walletPending = (stats['wallet_pending'] as num?)?.toInt() ?? 0;
    viewsCount = (stats['views_count'] as num?)?.toInt() ?? viewsCount;
    final trend = stats['sales_trend'];
    if (trend is List && trend.isNotEmpty) {
      salesTrend = [
        for (final item in trend)
          (item is Map ? (item['total'] as num?)?.toInt() : null) ?? 0,
      ];
    }
  }

  void _applyCategories(Map<String, dynamic> data) {
    final list = data['categories'] as List<dynamic>? ?? [];
    categories
      ..clear()
      ..addAll([
        for (final item in list)
          Category.fromJson(item as Map<String, dynamic>),
      ]);
  }

  void _applyProducts(Map<String, dynamic> data) {
    final list = data['products'] as List<dynamic>? ?? [];
    products
      ..clear()
      ..addAll([
        for (var i = 0; i < list.length; i++)
          Product.fromJson(
            list[i] as Map<String, dynamic>,
            art: productArts[i % productArts.length],
          ),
      ]);
    if (data['categories'] != null) _applyCategories(data);
  }

  void _applyOrders(Map<String, dynamic> data) {
    final list = data['orders'] as List<dynamic>? ?? [];
    orders
      ..clear()
      ..addAll([
        for (var i = 0; i < list.length; i++)
          SellerOrder.fromJson(list[i] as Map<String, dynamic>, tint: i % 4),
      ]);
  }

  void _applyBanners(Map<String, dynamic> data) {
    final list = data['banners'] as List<dynamic>? ?? [];
    banners
      ..clear()
      ..addAll([
        for (final item in list)
          SellerBanner.fromJson(item as Map<String, dynamic>),
      ]);
  }

  void _applyMoney(Map<String, dynamic> data) {
    protectedTotal = (data['held_total'] as num?)?.toInt() ?? protectedTotal;
    heldCount = (data['held_count'] as num?)?.toInt() ?? heldCount;
    walletPending = (data['wallet_pending'] as num?)?.toInt() ?? walletPending;
    totalWithdrawn =
        (data['total_withdrawn'] as num?)?.toInt() ?? totalWithdrawn;
    canWithdraw = data['can_withdraw'] == true;
    unsettledTotal =
        (data['unsettled_total'] as num?)?.toInt() ?? unsettledTotal;
    unsettledCount =
        (data['unsettled_count'] as num?)?.toInt() ?? unsettledCount;
    final list = data['payouts'] as List<dynamic>? ?? [];
    payouts
      ..clear()
      ..addAll([
        for (final item in list) Payout.fromJson(item as Map<String, dynamic>),
      ]);
  }

  String _nextArt() => productArts[products.length % productArts.length];

  void _upsertProduct(Product product) {
    final index = products.indexWhere((p) => p.id == product.id);
    if (index >= 0) {
      product = Product(
        id: product.id,
        name: product.name,
        price: product.price,
        discountPrice: product.discountPrice,
        stock: product.stock,
        art: products[index].art,
        imageUrl: product.imageUrl ?? products[index].imageUrl,
        slug: product.slug.isNotEmpty ? product.slug : products[index].slug,
        url: product.url.isNotEmpty ? product.url : products[index].url,
        shortUrl: product.shortUrl.isNotEmpty
            ? product.shortUrl
            : products[index].shortUrl,
        shareCode: product.shareCode.isNotEmpty
            ? product.shareCode
            : products[index].shareCode,
        active: product.active,
        featured: product.featured,
        displayOrder: product.displayOrder,
        description: product.description,
        category: product.category,
        gallery: product.gallery,
      );
      products[index] = product;
    } else {
      products.insert(0, product);
    }
  }

  Future<void> _refreshCategories() async {
    final api = _api;
    if (api == null) return;
    try {
      _applyCategories(await api.get('/api/seller/v1/categories/'));
    } on ApiException {
      // Kategoria zitaonekana baada ya kupakia upya.
    }
  }

  Future<void> _refreshMoney() async {
    final api = _api;
    if (api == null) return;
    try {
      _applyMoney(await api.get('/api/seller/v1/money/'));
    } on ApiException {
      // Salio litasaidiwa baada ya kupakia upya.
    }
  }

  Future<Product> addProduct({
    required String name,
    required int price,
    required int stock,
    int? discountPrice,
    String description = '',
    int? categoryId,
    String? categoryName,
    int? displayOrder,
  }) async {
    final api = _api;
    if (api == null) {
      final product = Product(
        name: name,
        price: price,
        discountPrice: discountPrice,
        stock: stock,
        art: _nextArt(),
        description: description,
        category: categoryName,
        displayOrder: displayOrder ?? 999,
      );
      products.insert(0, product);
      notifyListeners();
      return product;
    }
    final data = await api.post('/api/seller/v1/products/', {
      'name': name,
      'price': price,
      'stock': stock,
      'discount_price': ?discountPrice,
      'description': description,
      'category_id': ?categoryId,
      if (categoryName != null && categoryName.isNotEmpty)
        'category_name': categoryName,
      'display_order': ?displayOrder,
    });
    final product = Product.fromJson(
      data['product'] as Map<String, dynamic>,
      art: _nextArt(),
    );
    _upsertProduct(product);
    await _refreshCategories();
    notifyListeners();
    return product;
  }

  Future<void> updateProduct(
    Product product, {
    String? name,
    int? price,
    int? stock,
    int? discountPrice,
    bool clearDiscount = false,
    String? description,
    int? categoryId,
    bool clearCategory = false,
    String? categoryName,
    bool? active,
    bool? featured,
    int? displayOrder,
  }) async {
    final api = _api;
    if (api == null) return;
    final data = await api.post('/api/seller/v1/products/${product.id}/', {
      'name': ?name,
      'price': ?price,
      'stock': ?stock,
      'display_order': ?displayOrder,
      if (clearDiscount) 'discount_price': null,
      if (!clearDiscount) 'discount_price': ?discountPrice,
      'description': ?description,
      if (clearCategory) 'category': null,
      'category_id': ?categoryId,
      if (categoryName != null && categoryName.isNotEmpty)
        'category_name': categoryName,
      'is_active': ?active,
      'is_featured': ?featured,
    });
    _upsertProduct(
      Product.fromJson(
        data['product'] as Map<String, dynamic>,
        art: product.art,
      ),
    );
    await _refreshCategories();
    notifyListeners();
  }

  Future<void> deleteProduct(Product product) async {
    final api = _api;
    if (api == null) {
      products.remove(product);
      notifyListeners();
      return;
    }
    await api.post('/api/seller/v1/products/${product.id}/delete/');
    products.removeWhere((p) => p.id == product.id);
    notifyListeners();
  }

  Future<void> addCategory(String name) async {
    final api = _api;
    if (api == null) {
      categories.add(Category(id: categories.length + 1, name: name));
      notifyListeners();
      return;
    }
    final data = await api.post('/api/seller/v1/categories/', {'name': name});
    categories.add(Category.fromJson(data['category'] as Map<String, dynamic>));
    notifyListeners();
  }

  Future<void> deleteCategory(Category category) async {
    final api = _api;
    if (api == null) {
      categories.remove(category);
      notifyListeners();
      return;
    }
    await api.post('/api/seller/v1/categories/${category.id}/delete/');
    categories.removeWhere((c) => c.id == category.id);
    try {
      _applyProducts(await api.get('/api/seller/v1/products/'));
    } on ApiException {
      // Bidhaa zitasahihishwa baada ya kupakia upya.
    }
    notifyListeners();
  }

  Future<void> updateStore({
    required String name,
    required String whatsapp,
    required String phone,
    required String location,
    required String bio,
    required String instagram,
    required String tiktok,
    required String lipaType,
    required String lipaNumber,
    required String lipaName,
    String? slug,
    String? themeColor,
    String? experience,
  }) async {
    final api = _api;
    if (api == null) return;
    final data = await api.post('/api/seller/v1/store/', {
      'name': name,
      'whatsapp_number': whatsapp,
      'phone_number': phone,
      'location': location,
      'bio': bio,
      'instagram': instagram,
      'tiktok': tiktok,
      'lipa_namba_type': lipaType,
      'lipa_namba_number': lipaNumber,
      'lipa_namba_name': lipaName,
      'slug': ?slug,
      'theme_color': ?themeColor,
      'experience': ?experience,
    });
    _applyStore(data['store'] as Map<String, dynamic>? ?? {});
    notifyListeners();
  }

  Future<Product?> publishPost({
    required String caption,
    int? productId,
    UploadFile? photo,
  }) async {
    final api = _api;
    if (api == null) {
      if (productId == null) return null;
      for (final product in products) {
        if (product.id == productId) return product;
      }
      return null;
    }
    final data = await api.postMultipart(
      '/api/seller/v1/posts/',
      fields: {
        'caption': caption,
        if (productId != null) 'product_id': '$productId',
      },
      files: photo == null ? const [] : [photo],
    );
    final post = data['post'] as Map<String, dynamic>?;
    final productJson = post?['product'] as Map<String, dynamic>?;
    if (productJson == null) return null;
    final product = Product.fromJson(
      productJson,
      art: _artForId((productJson['id'] as num?)?.toInt()),
    );
    _upsertProduct(product);
    notifyListeners();
    return product;
  }

  String _artForId(int? id) {
    for (final product in products) {
      if (product.id == id) return product.art;
    }
    return _nextArt();
  }

  Future<void> uploadProductImage(Product product, UploadFile file) async {
    final api = _api;
    if (api == null) return;
    final data = await api.postMultipart(
      '/api/seller/v1/products/${product.id}/image/',
      files: [file],
    );
    _upsertProduct(
      Product.fromJson(
        data['product'] as Map<String, dynamic>,
        art: product.art,
      ),
    );
    notifyListeners();
  }

  Future<void> addGalleryImages(Product product, List<UploadFile> files) async {
    final api = _api;
    if (api == null) return;
    final data = await api.postMultipart(
      '/api/seller/v1/products/${product.id}/gallery/',
      files: files,
    );
    _upsertProduct(
      Product.fromJson(
        data['product'] as Map<String, dynamic>,
        art: product.art,
      ),
    );
    notifyListeners();
  }

  Future<void> deleteGalleryImage(Product product, GalleryImage image) async {
    final api = _api;
    if (api == null) return;
    final data = await api.post(
      '/api/seller/v1/products/${product.id}/gallery/${image.id}/delete/',
    );
    _upsertProduct(
      Product.fromJson(
        data['product'] as Map<String, dynamic>,
        art: product.art,
      ),
    );
    notifyListeners();
  }

  Future<void> uploadShopLogo(UploadFile file) async {
    final api = _api;
    if (api == null) return;
    final data = await api.postMultipart(
      '/api/seller/v1/store/logo/',
      files: [file],
    );
    _applyStore(data['store'] as Map<String, dynamic>? ?? {});
    notifyListeners();
  }

  Future<void> addBanner({
    required String title,
    required String subtitle,
    required UploadFile image,
    int? productId,
    String ctaText = 'Nunua Sasa',
  }) async {
    final api = _api;
    if (api == null) return;
    final data = await api.postMultipart(
      '/api/seller/v1/banners/',
      fields: {
        'title': title,
        'subtitle': subtitle,
        'cta_text': ctaText,
        if (productId != null) 'product_id': '$productId',
      },
      files: [image],
    );
    banners.add(SellerBanner.fromJson(data['banner'] as Map<String, dynamic>));
    notifyListeners();
  }

  Future<void> deleteBanner(SellerBanner banner) async {
    final api = _api;
    if (api == null) {
      banners.remove(banner);
      notifyListeners();
      return;
    }
    await api.post('/api/seller/v1/banners/${banner.id}/delete/');
    banners.removeWhere((b) => b.id == banner.id);
    notifyListeners();
  }

  void _replaceOrder(SellerOrder order, Map<String, dynamic> json) {
    final index = orders.indexWhere((o) => o.id == order.id);
    final updated = SellerOrder.fromJson(json, tint: order.tint);
    if (index >= 0) {
      orders[index] = updated;
    } else if (updated.open) {
      orders.insert(0, updated);
    }
  }

  Future<void> markDelivered(SellerOrder order) async {
    final api = _api;
    if (api != null && order.id > 0) {
      final data = await api.post('/api/seller/v1/orders/${order.id}/deliver/');
      _replaceOrder(order, data['order'] as Map<String, dynamic>? ?? {});
      await _refreshMoney();
    } else {
      order.status = OrderStatus.imewasilishwa;
      order.rawStatus = 'delivered';
      order.rawStatusLabel = 'Imewasilishwa';
    }
    notifyListeners();
  }

  Future<void> verifyOrderOtp(SellerOrder order, String otp) async {
    final api = _api;
    if (api != null && order.id > 0) {
      final data = await api.post('/api/seller/v1/orders/${order.id}/verify-otp/', {
        'otp': otp.trim(),
      });
      _replaceOrder(order, data['order'] as Map<String, dynamic>? ?? {});
      await _refreshMoney();
    } else {
      order.buyerConfirmed = true;
      order.otpVerified = true;
      order.otpRequired = false;
      order.protectionHolding = false;
      order.status = OrderStatus.imewasilishwa;
      order.rawStatus = 'delivered';
      order.rawStatusLabel = 'Imewasilishwa';
    }
    notifyListeners();
  }

  Future<void> markPaid(SellerOrder order) async {
    final api = _api;
    if (api == null) {
      order.paymentStatus = 'paid';
      order.paymentStatusLabel = 'Imelipwa';
      order.status = OrderStatus.imelipwa;
      notifyListeners();
      return;
    }
    final data = await api.post('/api/seller/v1/orders/${order.id}/paid/');
    _replaceOrder(order, data['order'] as Map<String, dynamic>? ?? {});
    await _refreshMoney();
    notifyListeners();
  }

  Future<void> cancelOrder(SellerOrder order) async {
    final api = _api;
    if (api == null) {
      order.status = OrderStatus.imeghairiwa;
      order.rawStatus = 'cancelled';
      order.rawStatusLabel = 'Imeghairiwa';
      notifyListeners();
      return;
    }
    final data = await api.post('/api/seller/v1/orders/${order.id}/cancel/');
    _replaceOrder(order, data['order'] as Map<String, dynamic>? ?? {});
    notifyListeners();
  }

  Future<String> requestWithdraw() async {
    final api = _api;
    if (api == null) return 'Ombi limepokelewa (demo).';
    final data = await api.post('/api/seller/v1/money/withdraw/');
    await _refreshMoney();
    notifyListeners();
    return data['message'] as String? ?? 'Ombi limetumwa.';
  }

  Future<void> logout() async {
    try {
      await _api?.post('/api/seller/v1/logout/');
    } catch (_) {}
  }

  void setMotion(bool value) {
    motionEnabled = value;
    notifyListeners();
  }
}

String numFmt(int value) {
  final digits = value.toString();
  final buffer = StringBuffer();
  for (var i = 0; i < digits.length; i++) {
    final left = digits.length - i;
    buffer.write(digits[i]);
    if (left > 1 && left % 3 == 1) buffer.write(',');
  }
  return buffer.toString();
}

String tzs(int amount) => 'TZS ${numFmt(amount)}';

String initialsOf(String name) {
  final parts = name.split(' ').where((p) => p.isNotEmpty).toList();
  if (parts.isEmpty) return '?';
  if (parts.length == 1) return parts.first[0].toUpperCase();
  return (parts.first[0] + parts.last[0]).toUpperCase();
}

const monthShort = [
  'JAN',
  'FEB',
  'MAC',
  'APR',
  'MEI',
  'JUN',
  'JUL',
  'AGO',
  'SEP',
  'OKT',
  'NOV',
  'DES',
];
const monthTitle = [
  'Jan',
  'Feb',
  'Mac',
  'Apr',
  'Mei',
  'Jun',
  'Jul',
  'Ago',
  'Sep',
  'Okt',
  'Nov',
  'Des',
];
const weekdayShort = [
  'JUMATATU',
  'JUMANNE',
  'JUMATANO',
  'ALHAMISI',
  'IJUMAA',
  'JUMAMOSI',
  'JUMAPILI',
];

String todayEyebrow(DateTime now) =>
    '${weekdayShort[now.weekday - 1]} · ${now.day} ${monthShort[now.month - 1]}';

String timeAgo(DateTime time) {
  final diff = DateTime.now().difference(time);
  if (diff.inMinutes < 1) return 'sasa hivi';
  if (diff.inMinutes < 60) return 'dakika ${diff.inMinutes} zilizopita';
  if (diff.inHours < 24) return 'saa ${diff.inHours} zilizopita';
  if (diff.inDays == 1) return 'jana';
  if (diff.inDays < 7) return 'siku ${diff.inDays} zilizopita';
  return '${time.day} ${monthTitle[time.month - 1]}';
}
