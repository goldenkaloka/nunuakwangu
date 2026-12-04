import 'dart:ui' as ui;

import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

import '../data/seller_state.dart';
import '../theme.dart';
import 'common.dart';
import 'responsive.dart';

// ── Android share channel ────────────────────────────────────────────────────
const _kShareChannel = MethodChannel('nunua/share');

/// Share [bytes] via the given [targetPackage] on Android.
/// Returns true on success, false if the app is not installed or sharing failed.
/// Falls back to the generic OS chooser when [targetPackage] is null.
Future<bool> _shareFileTo({
  required Uint8List bytes,
  required String fileName,
  required String mimeType,
  required String text,
  String? targetPackage,
}) async {
  try {
    await _kShareChannel.invokeMethod<String>('shareFile', {
      'bytes': bytes,
      'fileName': fileName,
      'mimeType': mimeType,
      'text': text,
      'targetPackage': ?targetPackage,
    });
    return true;
  } on PlatformException catch (e) {
    if (e.code == 'NOT_INSTALLED') return false;
    rethrow;
  }
}

// Package IDs for per-app targeting
const _kPkgWhatsApp   = 'com.whatsapp';
const _kPkgInstagram  = 'com.instagram.android';
const _kPkgTikTok     = 'com.zhiliaoapp.musically';
const _kPkgFacebook   = 'com.facebook.katana';
const _kPkgX          = 'com.twitter.android';
const _kPkgTelegram   = 'org.telegram.messenger';
const _kPkgPinterest  = 'com.pinterest';

String productPublicLink(SellerState state, Product product) {
  if (product.url.isNotEmpty) return product.url;
  final base = state.shopUrl.trim().replaceAll(RegExp(r'/+$'), '');
  final slug = product.slug.isNotEmpty
      ? product.slug
      : product.name
            .toLowerCase()
            .replaceAll(RegExp(r'[^a-z0-9]+'), '-')
            .replaceAll(RegExp(r'^-+|-+$'), '');
  return '$base/p/$slug/';
}

String productShortLink(SellerState state, Product product) {
  if (product.shortUrl.isNotEmpty) return product.shortUrl;
  final origin =
      Uri.tryParse(state.shopUrl)?.origin ?? 'https://nunuakwangu.com';
  return '$origin/l/${product.shareCodeValue}/';
}

/// Ujumbe mfupi: jina la bidhaa na link pekee, ili link igusike kwa urahisi.
/// Bei inaonekana kwenye picha (price tag), si kwenye maandishi.
String productShareCaption(SellerState state, Product product) {
  return '${product.name}\n${productShortLink(state, product)}';
}

String shopPublicLink(SellerState state) {
  if (state.shopUrl.isNotEmpty) return state.shopUrl;
  return 'https://${state.shopLink}';
}

String shopShareCaption(SellerState state) {
  return '${state.shopName}\n${shopPublicLink(state)}';
}

TextStyle _posterStyle({
  required double size,
  required Color color,
  FontWeight weight = FontWeight.w700,
  TextDecoration? decoration,
  double height = 1.08,
}) {
  return TextStyle(
    fontFamily: 'Barlow',
    fontSize: size,
    fontWeight: weight,
    color: color,
    decoration: decoration,
    height: height,
  );
}

double _posterText(
  Canvas canvas,
  String text, {
  required Offset at,
  required double maxWidth,
  required TextStyle style,
  int maxLines = 1,
  TextAlign align = TextAlign.left,
}) {
  final painter = TextPainter(
    text: TextSpan(text: text, style: style),
    textDirection: TextDirection.ltr,
    textAlign: align,
    maxLines: maxLines,
    ellipsis: '…',
  )..layout(maxWidth: maxWidth);
  painter.paint(canvas, at);
  return painter.height;
}

Future<ui.Image?> _loadImageFromUrl(String? url) async {
  if (url == null || url.isEmpty) return null;
  try {
    final response = await http
        .get(Uri.parse(url))
        .timeout(const Duration(seconds: 10));
    if (response.statusCode != 200) return null;
    final codec = await ui.instantiateImageCodec(response.bodyBytes);
    final frame = await codec.getNextFrame();
    codec.dispose();
    return frame.image;
  } catch (_) {
    return null;
  }
}

Future<ui.Image?> _loadPosterImage(Product product) {
  final url = (product.imageUrl?.isNotEmpty ?? false)
      ? product.imageUrl!
      : (product.gallery.isNotEmpty ? product.gallery.first.url : null);
  return _loadImageFromUrl(url);
}

/// Huchunguza sehemu ya juu-kulia ya picha (ambapo tag itakaa) ili kuchagua
/// rangi ya tag inayosomeka: lime kwenye picha nyeusi, kijani kwenye nyepesi.
Future<bool> _photoCornerIsLight(ui.Image image) async {
  try {
    final data = await image.toByteData(format: ui.ImageByteFormat.rawRgba);
    if (data == null) return true;
    final bytes = data.buffer.asUint8List();
    final width = image.width;
    final height = image.height;
    final startX = (width * 0.55).round();
    final endY = (height * 0.35).round().clamp(1, height).toInt();
    final stepX = ((width - startX) ~/ 12).clamp(1, width).toInt();
    final stepY = (endY ~/ 12).clamp(1, height).toInt();

    var total = 0.0;
    var samples = 0;
    for (var y = 0; y < endY; y += stepY) {
      for (var x = startX; x < width; x += stepX) {
        final index = (y * width + x) * 4;
        if (bytes[index + 3] < 32) continue;
        total +=
            (0.299 * bytes[index] +
                0.587 * bytes[index + 1] +
                0.114 * bytes[index + 2]) /
            255;
        samples++;
      }
    }
    if (samples == 0) return true;
    return total / samples > 0.55;
  } catch (_) {
    return true;
  }
}

void _posterCover(Canvas canvas, ui.Image image, Rect rect) {
  final sourceRatio = image.width / image.height;
  final targetRatio = rect.width / rect.height;
  late final Rect source;
  if (sourceRatio > targetRatio) {
    final width = image.height * targetRatio;
    source = Rect.fromLTWH(
      (image.width - width) / 2,
      0,
      width,
      image.height.toDouble(),
    );
  } else {
    final height = image.width / targetRatio;
    source = Rect.fromLTWH(
      0,
      (image.height - height) / 2,
      image.width.toDouble(),
      height,
    );
  }
  canvas.save();
  canvas.clipRRect(RRect.fromRectAndRadius(rect, const Radius.circular(42)));
  canvas.drawImageRect(
    image,
    source,
    rect,
    Paint()..filterQuality = FilterQuality.high,
  );
  canvas.restore();
}

/// Picha ya bidhaa kama ilivyopakiwa na muuzaji — hakuna background nyeupe,
/// hakuna kupunguzwa (crop). Tunaongeza tu tag ya bei kwenye kona ya juu
/// kulia. Uwiano (aspect ratio) wa picha unahifadhiwa.
Future<Uint8List> _buildProductPoster(
  SellerState state,
  Product product,
) async {
  final photo = await _loadPosterImage(product);
  if (photo == null) {
    return _buildPlaceholderProductPoster(state, product);
  }

  // Punguza picha kubwa sana ili kusiwe na faili zito mno kwenye share.
  const maxSide = 1440.0;
  final longest = photo.width > photo.height ? photo.width : photo.height;
  final scale = longest > maxSide ? maxSide / longest : 1.0;
  final width = (photo.width * scale).roundToDouble();
  final height = (photo.height * scale).roundToDouble();

  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder, Rect.fromLTWH(0, 0, width, height));
  canvas.drawImageRect(
    photo,
    Rect.fromLTWH(0, 0, photo.width.toDouble(), photo.height.toDouble()),
    Rect.fromLTWH(0, 0, width, height),
    Paint()..filterQuality = FilterQuality.high,
  );
  final onLightPhoto = await _photoCornerIsLight(photo);
  _paintPriceTag(
    canvas,
    product,
    Size(width, height),
    onLightPhoto: onLightPhoto,
  );

  final picture = recorder.endRecording();
  final image = await picture.toImage(width.toInt(), height.toInt());
  photo.dispose();
  final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
  image.dispose();
  picture.dispose();
  if (bytes == null) throw StateError('poster_generation_failed');
  return bytes.buffer.asUint8List();
}

TextPainter _measureText(String text, TextStyle style) {
  return TextPainter(
    text: TextSpan(text: text, style: style),
    textDirection: TextDirection.ltr,
    maxLines: 1,
  )..layout();
}

/// Tag ya bei yenye umbo la lebo halisi: ncha upande wa kushoto, tundu la
/// kamba, na bei kubwa. Rangi hujipanga kulingana na mwanga wa picha —
/// lime kwenye picha nyeusi, kijani kikole kwenye picha nyepesi.
void _paintPriceTag(
  Canvas canvas,
  Product product,
  Size canvasSize, {
  required bool onLightPhoto,
}) {
  var scale = (canvasSize.shortestSide / 1080).clamp(0.4, 2.0).toDouble();
  // Nafasi ya kutosha juu ili tag isifunikwe na vitufe vya Status.
  final margin = (canvasSize.shortestSide * 0.06).clamp(12.0, 56.0).toDouble();
  final maxWidth = canvasSize.width - margin * 2;

  var tag = _buildPriceTag(product, scale, canvasSize, margin, onLightPhoto);
  for (var attempt = 0; attempt < 3 && tag.width > maxWidth; attempt++) {
    scale *= maxWidth / tag.width;
    tag = _buildPriceTag(product, scale, canvasSize, margin, onLightPhoto);
  }
  tag.paint(canvas);
}

_PriceTag _buildPriceTag(
  Product product,
  double scale,
  Size canvasSize,
  double margin,
  bool onLightPhoto,
) {
  final bodyColor = onLightPhoto ? NK.green : NK.lime;
  final inkColor = onLightPhoto ? NK.lime : NK.green;

  final label = _measureText(
    'BEI',
    _posterStyle(
      size: 21 * scale,
      color: inkColor.withValues(alpha: 0.75),
      weight: FontWeight.w800,
      height: 1,
    ),
  );
  final price = _measureText(
    tzs(product.finalPrice),
    _posterStyle(
      size: 54 * scale,
      color: inkColor,
      weight: FontWeight.w800,
      height: 1,
    ),
  );
  final oldPrice = product.hasDiscount
      ? _measureText(
          tzs(product.price),
          _posterStyle(
            size: 30 * scale,
            color: inkColor.withValues(alpha: 0.65),
            weight: FontWeight.w600,
            height: 1,
            decoration: TextDecoration.lineThrough,
          ),
        )
      : null;

  final tip = 46 * scale;
  final holeRadius = 11 * scale;
  final padX = 26 * scale;
  final padY = 20 * scale;
  final lineGap = 4 * scale;

  var textWidth = price.width;
  if (label.width > textWidth) textWidth = label.width;
  if (oldPrice != null && oldPrice.width > textWidth) textWidth = oldPrice.width;

  var textHeight = label.height + lineGap + price.height;
  if (oldPrice != null) textHeight += lineGap + oldPrice.height;

  final tagWidth = tip + padX + textWidth + padX;
  final tagHeight = padY * 2 + textHeight;
  final left = canvasSize.width - tagWidth - margin;
  final top = margin;
  final midY = top + tagHeight / 2;

  // Umbo la lebo: mstatili wenye ncha (point) upande wa kushoto.
  final path = _roundedTagPath(
    [
      Offset(left + tip, top),
      Offset(left + tagWidth, top),
      Offset(left + tagWidth, top + tagHeight),
      Offset(left + tip, top + tagHeight),
      Offset(left, midY),
    ],
    tagHeight * 0.14,
  );

  return _PriceTag(
    path: path,
    holeCenter: Offset(left + tip * 0.55, midY),
    holeRadius: holeRadius,
    label: label,
    price: price,
    oldPrice: oldPrice,
    textX: left + tip + padX,
    textY: top + padY,
    lineGap: lineGap,
    strokeWidth: 3.5 * scale,
    bodyColor: bodyColor,
    inkColor: inkColor,
  );
}

/// Hujenga umbo la poligoni lenye pembe zilizoviringika (rounded).
Path _roundedTagPath(List<Offset> points, double radius) {
  final path = Path();
  final count = points.length;
  for (var i = 0; i < count; i++) {
    final current = points[i];
    final previous = points[(i - 1 + count) % count];
    final next = points[(i + 1) % count];
    final toPrevious = previous - current;
    final toNext = next - current;
    final lengthPrevious = toPrevious.distance;
    final lengthNext = toNext.distance;
    final maxRadius = (lengthPrevious < lengthNext
            ? lengthPrevious
            : lengthNext) /
        2;
    final r = radius < maxRadius ? radius : maxRadius;
    final start = current + toPrevious / lengthPrevious * r;
    final end = current + toNext / lengthNext * r;
    if (i == 0) {
      path.moveTo(start.dx, start.dy);
    } else {
      path.lineTo(start.dx, start.dy);
    }
    path.quadraticBezierTo(current.dx, current.dy, end.dx, end.dy);
  }
  path.close();
  return path;
}

class _PriceTag {
  const _PriceTag({
    required this.path,
    required this.holeCenter,
    required this.holeRadius,
    required this.label,
    required this.price,
    required this.oldPrice,
    required this.textX,
    required this.textY,
    required this.lineGap,
    required this.strokeWidth,
    required this.bodyColor,
    required this.inkColor,
  });

  final Path path;
  final Offset holeCenter;
  final double holeRadius;
  final TextPainter label;
  final TextPainter price;
  final TextPainter? oldPrice;
  final double textX;
  final double textY;
  final double lineGap;
  final double strokeWidth;
  final Color bodyColor;
  final Color inkColor;

  double get width => path.getBounds().width;

  void paint(Canvas canvas) {
    canvas.drawShadow(
      path,
      Colors.black.withValues(alpha: 0.42),
      strokeWidth * 3,
      false,
    );
    canvas.drawPath(path, Paint()..color = bodyColor);
    canvas.drawPath(
      path,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth
        ..strokeJoin = StrokeJoin.round
        ..color = inkColor,
    );

    // Tundu la kamba (eyelet).
    canvas.drawCircle(holeCenter, holeRadius, Paint()..color = Colors.white);
    canvas.drawCircle(
      holeCenter,
      holeRadius,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth * 0.7
        ..color = inkColor,
    );

    var y = textY;
    label.paint(canvas, Offset(textX, y));
    y += label.height + lineGap;
    price.paint(canvas, Offset(textX, y));
    y += price.height + lineGap;
    oldPrice?.paint(canvas, Offset(textX, y));
  }
}

Future<Uint8List> _buildPlaceholderProductPoster(
  SellerState state,
  Product product,
) async {
  const width = 1080.0;
  const height = 1920.0;
  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder, const Rect.fromLTWH(0, 0, width, height));

  canvas.drawRect(
    const Rect.fromLTWH(0, 0, width, height),
    Paint()..color = Colors.white,
  );

  const imageRect = Rect.fromLTWH(56, 80, 968, 1140);
  canvas.drawRRect(
    RRect.fromRectAndRadius(imageRect, const Radius.circular(36)),
    Paint()..color = const Color(0xFFF7F7F5),
  );
  _posterText(
    canvas,
    initialsOf(product.name),
    at: const Offset(56, 510),
    maxWidth: 968,
    style: _posterStyle(
      size: 240,
      color: NK.green.withValues(alpha: 0.14),
      weight: FontWeight.w800,
    ),
    align: TextAlign.center,
  );
  canvas.drawRRect(
    RRect.fromRectAndRadius(imageRect, const Radius.circular(36)),
    Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..color = const Color(0xFFECECE7),
  );

  if (product.hasDiscount) {
    const badge = Rect.fromLTWH(824, 116, 164, 64);
    canvas.drawRRect(
      RRect.fromRectAndRadius(badge, const Radius.circular(32)),
      Paint()..color = NK.green,
    );
    _posterText(
      canvas,
      '-${product.discountPercent}%',
      at: const Offset(824, 130),
      maxWidth: 164,
      style: _posterStyle(size: 32, color: Colors.white, weight: FontWeight.w700),
      align: TextAlign.center,
    );
  }

  var y = 1280.0;
  final nameHeight = _posterText(
    canvas,
    product.name,
    at: Offset(64, y),
    maxWidth: 952,
    maxLines: 2,
    style: _posterStyle(size: 56, color: NK.ink, weight: FontWeight.w800),
  );
  y += nameHeight + 20;

  final desc = product.description.trim();
  if (desc.isNotEmpty) {
    final descHeight = _posterText(
      canvas,
      desc,
      at: Offset(64, y),
      maxWidth: 952,
      maxLines: 3,
      style: _posterStyle(
        size: 34,
        color: NK.muted,
        weight: FontWeight.w500,
        height: 1.3,
      ),
    );
    y += descHeight + 28;
  }

  _posterText(
    canvas,
    tzs(product.finalPrice),
    at: Offset(64, y),
    maxWidth: 560,
    style: _posterStyle(size: 64, color: NK.green, weight: FontWeight.w800),
  );
  if (product.hasDiscount) {
    _posterText(
      canvas,
      tzs(product.price),
      at: Offset(650, y + 20),
      maxWidth: 366,
      style: _posterStyle(
        size: 36,
        color: NK.muted,
        decoration: TextDecoration.lineThrough,
      ),
      align: TextAlign.right,
    );
  }
  y += 108;

  final linkBox = Rect.fromLTWH(64, y, 952, 88);
  canvas.drawRRect(
    RRect.fromRectAndRadius(linkBox, const Radius.circular(44)),
    Paint()..color = const Color(0xFFF7F7F5),
  );
  _posterText(
    canvas,
    productShortLink(state, product),
    at: Offset(96, y + 24),
    maxWidth: 888,
    style: _posterStyle(size: 31, color: NK.green, weight: FontWeight.w600),
  );

  final picture = recorder.endRecording();
  final image = await picture.toImage(width.toInt(), height.toInt());
  final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
  image.dispose();
  picture.dispose();
  if (bytes == null) throw StateError('poster_generation_failed');
  return bytes.buffer.asUint8List();
}

Future<Uint8List> _buildShopPoster(SellerState state) async {
  const width = 1080.0;
  const height = 1920.0;
  final logo = await _loadImageFromUrl(state.shopLogo);
  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder, const Rect.fromLTWH(0, 0, width, height));

  canvas.drawRect(
    const Rect.fromLTWH(0, 0, width, height),
    Paint()..color = Colors.white,
  );

  const imageRect = Rect.fromLTWH(140, 260, 800, 800);
  if (logo != null) {
    _posterCover(canvas, logo, imageRect);
  } else {
    canvas.drawRRect(
      RRect.fromRectAndRadius(imageRect, const Radius.circular(64)),
      Paint()..color = const Color(0xFFF7F7F5),
    );
    _posterText(
      canvas,
      initialsOf(state.shopName),
      at: const Offset(140, 485),
      maxWidth: 800,
      style: _posterStyle(
        size: 260,
        color: NK.green,
        weight: FontWeight.w800,
      ),
      align: TextAlign.center,
    );
  }

  var y = 1140.0;
  final nameHeight = _posterText(
    canvas,
    state.shopName,
    at: Offset(64, y),
    maxWidth: 952,
    maxLines: 2,
    style: _posterStyle(size: 64, color: NK.ink, weight: FontWeight.w800),
    align: TextAlign.center,
  );
  y += nameHeight + 36;

  final linkBox = Rect.fromLTWH(64, y, 952, 92);
  canvas.drawRRect(
    RRect.fromRectAndRadius(linkBox, const Radius.circular(46)),
    Paint()..color = const Color(0xFFF7F7F5),
  );
  _posterText(
    canvas,
    shopPublicLink(state),
    at: Offset(96, y + 26),
    maxWidth: 888,
    maxLines: 1,
    style: _posterStyle(size: 33, color: NK.green, weight: FontWeight.w600),
    align: TextAlign.center,
  );

  final picture = recorder.endRecording();
  final image = await picture.toImage(width.toInt(), height.toInt());
  logo?.dispose();
  final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
  image.dispose();
  picture.dispose();
  if (bytes == null) throw StateError('poster_generation_failed');
  return bytes.buffer.asUint8List();
}

Future<void> showProductShareSheet(
  BuildContext context,
  SellerState state,
  Product product,
) {
  final link = productShortLink(state, product);
  final caption = productShareCaption(state, product);
  return _showShareSheet(
    context,
    sheetTitle: 'Shiriki bidhaa',
    sheetSubtitle:
        'Mteja abonyeze link moja moja kwa moja kwenye ukurasa '
        'wa bidhaa na kununua.',
    previewIcon: Icons.inventory_2_outlined,
    previewTitle: product.name,
    previewSubtitle: tzs(product.finalPrice),
    previewTrailing: product.shareCodeValue,
    linkLabel: 'LINK YA BIDHAA',
    link: link,
    caption: caption,
    copyCaptionLabel: 'Copy caption ya bidhaa',
    posterFileName:
        'nunua-bidhaa-${product.id > 0 ? product.id : product.shareCodeValue}.png',
    posterBuilder: () => _buildProductPoster(state, product),
    posterHint:
        'Picha ni ile uliyopakia; tumeongeza tag ya bei kwenye kona ya juu '
        'kulia. Chagua app yoyote (WhatsApp, Status, Instagram, Facebook, X, '
        'Telegram) — picha na link ya bidhaa zitaenda pamoja.',
  );
}

Future<void> showShopShareSheet(
  BuildContext context,
  SellerState state,
) {
  final link = shopPublicLink(state);
  final caption = shopShareCaption(state);
  return _showShareSheet(
    context,
    sheetTitle: 'Shiriki duka',
    sheetSubtitle:
        'Mteja abonyeze link moja moja kwa moja kwenye duka lako '
        'na kuona bidhaa zote.',
    previewIcon: Icons.storefront_outlined,
    previewTitle: state.shopName,
    previewSubtitle: state.shopLink,
    linkLabel: 'LINK YA DUKA',
    link: link,
    caption: caption,
    copyCaptionLabel: 'Copy caption ya duka',
    posterFileName: 'nunua-duka-${state.shopSlug}.png',
    posterBuilder: () => _buildShopPoster(state),
    posterHint:
        'Chagua app yoyote kwenye share sheet — picha na link ya duka lako '
        'zitaenda pamoja. Kwa Status: chagua WhatsApp → Status.',
  );
}

Future<void> _showShareSheet(
  BuildContext context, {
  required String sheetTitle,
  required String sheetSubtitle,
  required IconData previewIcon,
  required String previewTitle,
  required String previewSubtitle,
  String? previewTrailing,
  required String linkLabel,
  required String link,
  required String caption,
  required String copyCaptionLabel,
  required String posterFileName,
  required Future<Uint8List> Function() posterBuilder,
  required String posterHint,
}) async {
  Future<void> copyThenClose(
    BuildContext sheetContext,
    String text,
    String note,
  ) async {
    await Clipboard.setData(ClipboardData(text: text));
    if (sheetContext.mounted) Navigator.pop(sheetContext);
    if (context.mounted) showNote(context, note);
  }

  String? busyTileId;

  await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    isScrollControlled: true,
    builder: (ctx) {
      return StatefulBuilder(
        builder: (ctx, setSheetState) {
          Future<void> sharePosterFor(String tileId) async {
            if (busyTileId != null) return;
            setSheetState(() => busyTileId = tileId);

            // Map tile ID → Android package (null = generic chooser).
            const pkgMap = {
              'share-wa':        _kPkgWhatsApp,
              'share-status':    _kPkgWhatsApp,
              'share-instagram': _kPkgInstagram,
              'share-tiktok':    _kPkgTikTok,
              'share-facebook':  _kPkgFacebook,
              'share-x':         _kPkgX,
              'share-telegram':  _kPkgTelegram,
              'share-pinterest': _kPkgPinterest,
            };
            final targetPkg = pkgMap[tileId];

            try {
              final png = await posterBuilder();
              final ok = await _shareFileTo(
                bytes: png,
                fileName: posterFileName,
                mimeType: 'image/png',
                text: caption,
                targetPackage: targetPkg,
              );
              if (!ok) {
                // App not installed — fall back to generic chooser.
                await _shareFileTo(
                  bytes: png,
                  fileName: posterFileName,
                  mimeType: 'image/png',
                  text: caption,
                );
              }
              if (ctx.mounted) Navigator.pop(ctx);
            } catch (_) {
              if (!ctx.mounted) return;
              setSheetState(() => busyTileId = null);
              await copyThenClose(
                ctx,
                caption,
                'Imeshindikana kushiriki. Caption imecopy; ipaste kwenye app unayotaka.',
              );
            }
          }

          return Padding(
            padding: EdgeInsets.fromLTRB(
              20,
              4,
              20,
              MediaQuery.viewInsetsOf(ctx).bottom + 24,
            ),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(sheetTitle, style: NK.title(size: 22)),
                  const SizedBox(height: 4),
                  Text(
                    sheetSubtitle,
                    style: const TextStyle(fontSize: 11.5, color: NK.muted),
                  ),
                  const SizedBox(height: 14),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: NK.line),
                    ),
                    child: Row(
                      children: [
                        Container(
                          width: 42,
                          height: 42,
                          decoration: BoxDecoration(
                            color: NK.mint,
                            borderRadius: BorderRadius.circular(11),
                          ),
                          child: Icon(
                            previewIcon,
                            size: 20,
                            color: NK.green,
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                previewTitle,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.w800,
                                ),
                              ),
                              const SizedBox(height: 2),
                              Text(
                                previewSubtitle,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontSize: 11,
                                  color: NK.muted,
                                ),
                              ),
                            ],
                          ),
                        ),
                        if (previewTrailing != null)
                          Text(
                            previewTrailing,
                            style: NK.label(size: 9, color: NK.green2),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    linkLabel,
                    style: const TextStyle(
                      fontSize: 9.5,
                      fontWeight: FontWeight.w800,
                      letterSpacing: 1.3,
                      color: NK.muted,
                    ),
                  ),
                  const SizedBox(height: 6),
                  GestureDetector(
                    onTap: () => copyThenClose(
                      ctx,
                      link,
                      'Link imecopy. Ipaste popote unapotaka.',
                    ),
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 11,
                      ),
                      decoration: BoxDecoration(
                        color: NK.cream,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: NK.line),
                      ),
                      child: Row(
                        children: [
                          Expanded(
                            child: Text(
                              link,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontSize: 11.5,
                                fontWeight: FontWeight.w600,
                                color: NK.green2,
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          const Icon(
                            Icons.copy_rounded,
                            size: 16,
                            color: NK.green,
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),
                  GridView.count(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    crossAxisCount: 3,
                    mainAxisSpacing: 10,
                    crossAxisSpacing: 8,
                    childAspectRatio: 1.35,
                    children: [
                      _ShareTile(
                        tileKey: const Key('share-wa'),
                        label: 'WhatsApp',
                        iconWidget: const FaIcon(
                          FontAwesomeIcons.whatsapp,
                          size: 22,
                          color: Colors.white,
                        ),
                        color: const Color(0xFF25D366),
                        busy: busyTileId == 'share-wa',
                        onTap: busyTileId == null ? () => sharePosterFor('share-wa') : () {},
                      ),
                      _ShareTile(
                        tileKey: const Key('share-status'),
                        label: 'Status',
                        iconWidget: const _StatusGlyph(),
                        color: const Color(0xFF128C7E),
                        busy: busyTileId == 'share-status',
                        onTap: busyTileId == null ? () => sharePosterFor('share-status') : () {},
                      ),
                      _ShareTile(
                        tileKey: const Key('share-instagram'),
                        label: 'Instagram',
                        iconWidget: const FaIcon(
                          FontAwesomeIcons.instagram,
                          size: 22,
                          color: Colors.white,
                        ),
                        color: const Color(0xFFE1306C),
                        busy: busyTileId == 'share-instagram',
                        onTap: busyTileId == null ? () => sharePosterFor('share-instagram') : () {},
                      ),
                      _ShareTile(
                        tileKey: const Key('share-tiktok'),
                        label: 'TikTok',
                        iconWidget: const FaIcon(
                          FontAwesomeIcons.tiktok,
                          size: 22,
                          color: Colors.white,
                        ),
                        color: const Color(0xFF111111),
                        busy: busyTileId == 'share-tiktok',
                        onTap: busyTileId == null ? () => sharePosterFor('share-tiktok') : () {},
                      ),
                      _ShareTile(
                        tileKey: const Key('share-facebook'),
                        label: 'Facebook',
                        iconWidget: const FaIcon(
                          FontAwesomeIcons.facebookF,
                          size: 22,
                          color: Colors.white,
                        ),
                        color: const Color(0xFF1877F2),
                        busy: busyTileId == 'share-facebook',
                        onTap: busyTileId == null ? () => sharePosterFor('share-facebook') : () {},
                      ),
                      _ShareTile(
                        tileKey: const Key('share-x'),
                        label: 'X',
                        iconWidget: const FaIcon(
                          FontAwesomeIcons.xTwitter,
                          size: 22,
                          color: Colors.white,
                        ),
                        color: const Color(0xFF111111),
                        busy: busyTileId == 'share-x',
                        onTap: busyTileId == null ? () => sharePosterFor('share-x') : () {},
                      ),
                      _ShareTile(
                        tileKey: const Key('share-telegram'),
                        label: 'Telegram',
                        iconWidget: const FaIcon(
                          FontAwesomeIcons.telegram,
                          size: 22,
                          color: Colors.white,
                        ),
                        color: const Color(0xFF229ED9),
                        busy: busyTileId == 'share-telegram',
                        onTap: busyTileId == null ? () => sharePosterFor('share-telegram') : () {},
                      ),
                      _ShareTile(
                        tileKey: const Key('share-pinterest'),
                        label: 'Pinterest',
                        iconWidget: const FaIcon(
                          FontAwesomeIcons.pinterestP,
                          size: 22,
                          color: Colors.white,
                        ),
                        color: const Color(0xFFE60023),
                        busy: busyTileId == 'share-pinterest',
                        onTap: busyTileId == null ? () => sharePosterFor('share-pinterest') : () {},
                      ),
                      _ShareTile(
                        tileKey: const Key('share-copy-link'),
                        label: 'Copy link',
                        iconWidget: const FaIcon(
                          FontAwesomeIcons.link,
                          size: 22,
                          color: Colors.white,
                        ),
                        color: NK.green,
                        onTap: () => copyThenClose(ctx, link, 'Link imecopy.'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      key: const Key('share-copy-caption'),
                      onPressed: () => copyThenClose(
                        ctx,
                        caption,
                        'Caption imecopy. Ipaste kwenye mtandao wowote.',
                      ),
                      icon: const Icon(Icons.notes_rounded, size: 17),
                      label: Text(
                        copyCaptionLabel,
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: NK.green,
                        side: const BorderSide(color: NK.line),
                        padding: const EdgeInsets.symmetric(vertical: 12),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    posterHint,
                    style: const TextStyle(
                      fontSize: 10,
                      color: NK.muted,
                      height: 1.5,
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'Kwenye Instagram, TikTok na Facebook Stories, weka link '
                    'kwenye link sticker au bio — picha inaenda na tag ya bei.',
                    style: TextStyle(
                      fontSize: 10,
                      color: NK.muted,
                      height: 1.5,
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      );
    },
  );
}

class _ShareTile extends StatelessWidget {
  const _ShareTile({
    required this.tileKey,
    required this.label,
    required this.iconWidget,
    required this.color,
    required this.onTap,
    this.busy = false,
  });

  final Key tileKey;
  final String label;
  final Widget iconWidget;
  final Color color;
  final VoidCallback onTap;
  final bool busy;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      key: tileKey,
      behavior: HitTestBehavior.opaque,
      onTap: busy ? null : onTap,
      child: Column(
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: color,
              borderRadius: BorderRadius.circular(13),
            ),
            child: busy
                ? const Padding(
                    padding: EdgeInsets.all(13),
                    child: CircularProgressIndicator(
                      strokeWidth: 2.2,
                      color: Colors.white,
                    ),
                  )
                : Center(child: iconWidget),
          ),
          const SizedBox(height: 5),
          FittedBox(
            fit: BoxFit.scaleDown,
            child: Text(
              label,
              maxLines: 1,
              style: const TextStyle(
                fontSize: 9.5,
                fontWeight: FontWeight.w700,
                color: NK.ink,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// WhatsApp glyph with a small "+" badge — the familiar "add to Status" cue.
class _StatusGlyph extends StatelessWidget {
  const _StatusGlyph();

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 24,
      height: 24,
      child: Stack(
        clipBehavior: Clip.none,
        alignment: Alignment.center,
        children: [
          const FaIcon(
            FontAwesomeIcons.whatsapp,
            size: 21,
            color: Colors.white,
          ),
          Positioned(
            right: 0,
            bottom: 0,
            child: Container(
              width: 10,
              height: 10,
              decoration: const BoxDecoration(
                color: NK.lime,
                shape: BoxShape.circle,
              ),
              child: const Center(
                child: FaIcon(
                  FontAwesomeIcons.plus,
                  size: 6,
                  color: NK.green,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
