import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../data/api_client.dart';
import '../data/seller_state.dart';
import '../theme.dart';
import 'common.dart';
import 'nk_button.dart';
import 'order_card.dart';
import 'responsive.dart';
import 'share_sheet.dart';

InputDecoration nkField(String label) => InputDecoration(
  labelText: label,
  labelStyle: const TextStyle(fontSize: 12, color: NK.muted),
  filled: true,
  fillColor: Colors.white,
  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
  enabledBorder: OutlineInputBorder(
    borderRadius: BorderRadius.circular(12),
    borderSide: const BorderSide(color: NK.line),
  ),
  focusedBorder: OutlineInputBorder(
    borderRadius: BorderRadius.circular(12),
    borderSide: const BorderSide(color: NK.green, width: 1.4),
  ),
);

const _danger = Color(0xFF8A3E2F);

void _disposeControllers(List<TextEditingController> controllers) {
  Future<void>.delayed(const Duration(milliseconds: 400), () {
    for (final controller in controllers) {
      controller.dispose();
    }
  });
}

String _whatsappDigits(String raw) {
  var digits = raw.replaceAll(RegExp(r'[^0-9]'), '');
  if (digits.startsWith('0')) digits = '255${digits.substring(1)}';
  return digits;
}

Future<bool> _openUri(Uri uri) async {
  try {
    return await launchUrl(uri, mode: LaunchMode.externalApplication);
  } catch (_) {
    return false;
  }
}

final _picker = ImagePicker();

Future<UploadFile?> _pickPhoto(String field) async {
  try {
    final picked = await _picker.pickImage(
      source: ImageSource.gallery,
      maxWidth: 1600,
      maxHeight: 1600,
      imageQuality: 85,
    );
    if (picked == null) return null;
    return UploadFile(
      field: field,
      filename: picked.name,
      bytes: await picked.readAsBytes(),
    );
  } catch (_) {
    return null;
  }
}

Widget _photoPreview(
  UploadFile? pending,
  String? url, {
  double height = 132,
  VoidCallback? onTap,
}) {
  Widget content;
  if (pending != null) {
    content = Image.memory(
      Uint8List.fromList(pending.bytes),
      fit: BoxFit.cover,
      width: double.infinity,
      height: height,
    );
  } else if (url != null && url.isNotEmpty) {
    content = Image.network(
      url,
      fit: BoxFit.cover,
      width: double.infinity,
      height: height,
      errorBuilder: (_, _, _) => const _PhotoPlaceholder(),
    );
  } else {
    content = const _PhotoPlaceholder();
  }

  final hasImage = pending != null || (url != null && url.isNotEmpty);
  return GestureDetector(
    onTap: onTap,
    child: ClipRRect(
      borderRadius: BorderRadius.circular(14),
      child: Stack(
        children: [
          content,
          if (hasImage && onTap != null)
            Positioned(
              right: 8,
              bottom: 8,
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                decoration: BoxDecoration(
                  color: Colors.black.withValues(alpha: 0.65),
                  borderRadius: BorderRadius.circular(999),
                ),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.edit_outlined, size: 13, color: Colors.white),
                    SizedBox(width: 4),
                    Text(
                      'Badilisha',
                      style: TextStyle(
                        fontSize: 10.5,
                        fontWeight: FontWeight.w700,
                        color: Colors.white,
                      ),
                    ),
                  ],
                ),
              ),
            ),
        ],
      ),
    ),
  );
}

class _PhotoPlaceholder extends StatelessWidget {
  const _PhotoPlaceholder();

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 132,
      width: double.infinity,
      color: NK.soft,
      alignment: Alignment.center,
      child: const Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(Icons.add_photo_alternate_outlined, size: 26, color: NK.muted),
          SizedBox(height: 4),
          Text(
            'Chagua picha',
            style: TextStyle(fontSize: 10.5, color: NK.muted),
          ),
        ],
      ),
    );
  }
}

int? _categoryIdOf(SellerState state, String? name) {
  if (name == null) return null;
  for (final category in state.categories) {
    if (category.name == name) return category.id;
  }
  return null;
}

class _ErrorText extends StatelessWidget {
  const _ErrorText(this.message);

  final String message;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Text(
        message,
        style: const TextStyle(fontSize: 11.5, color: _danger),
      ),
    );
  }
}

class _CategoryChip extends StatelessWidget {
  const _CategoryChip({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 160),
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 6),
        decoration: BoxDecoration(
          color: selected ? NK.lime : Colors.white,
          borderRadius: BorderRadius.circular(999),
          border: Border.all(color: selected ? NK.limeDeep : NK.line),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 11,
            fontWeight: FontWeight.w700,
            color: selected ? NK.green : NK.muted,
          ),
        ),
      ),
    );
  }
}

Future<void> showProductSheet(
  BuildContext context,
  SellerState state, {
  Product? product,
}) async {
  final editing = product != null;
  final name = TextEditingController(text: product?.name ?? '');
  final price = TextEditingController(
    text: product == null ? '' : '${product.price}',
  );
  final discount = TextEditingController(
    text: product == null || product.discountPrice == null
        ? ''
        : '${product.discountPrice}',
  );
  final stock = TextEditingController(
    text: product == null ? '1' : '${product.stock}',
  );
  final description = TextEditingController(text: product?.description ?? '');
  final newCategory = TextEditingController();
  final formKey = GlobalKey<FormState>();
  final displayOrder = TextEditingController(
    text: product == null ? '' : '${product.displayOrder}',
  );
  int? categoryId = _categoryIdOf(state, product?.category);
  var active = product?.active ?? true;
  var featured = product?.featured ?? false;
  var busy = false;
  String? error;
  UploadFile? pendingMain;
  final pendingGallery = <UploadFile>[];

  await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    isScrollControlled: true,
    builder: (ctx) {
      return StatefulBuilder(
        builder: (ctx, setSheetState) {
          Product? live;
          if (editing) {
            for (final item in state.products) {
              if (item.id == product.id) live = item;
            }
            live ??= product;
          }
          final galleryCount =
              (live?.gallery.length ?? 0) + pendingGallery.length;

          Future<void> chooseMain() async {
            final picked = await _pickPhoto('image');
            if (picked != null && ctx.mounted) {
              setSheetState(() => pendingMain = picked);
            }
          }

          Future<void> addGallery() async {
            if (busy) return;
            if (galleryCount >= 6) {
              setSheetState(
                () => error = 'Unaweza kuongeza picha 6 tu kwa bidhaa moja.',
              );
              return;
            }
            final picked = await _pickPhoto('images');
            if (picked == null) return;
            if (!editing) {
              if (ctx.mounted) setSheetState(() => pendingGallery.add(picked));
              return;
            }
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await state.addGalleryImages(live!, [picked]);
              if (ctx.mounted) setSheetState(() => busy = false);
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
            }
          }

          Future<void> removeGallery(GalleryImage image) async {
            if (busy) return;
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await state.deleteGalleryImage(live!, image);
              if (ctx.mounted) setSheetState(() => busy = false);
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
            }
          }

          Future<void> save() async {
            if (busy) return;
            if (!formKey.currentState!.validate()) return;
            final parsedPrice = int.parse(price.text);
            final discountText = discount.text.trim();
            final parsedDiscount = discountText.isEmpty
                ? null
                : int.parse(discountText);
            if (parsedDiscount != null && parsedDiscount >= parsedPrice) {
              setSheetState(
                () => error = 'Bei ya ofa lazima iwe chini ya bei halisi.',
              );
              return;
            }
            final orderText = displayOrder.text.trim();
            final parsedOrder = orderText.isEmpty ? null : int.parse(orderText);
            if (parsedOrder != null && parsedOrder < 1) {
              setSheetState(() => error = 'Mpangilio uwe namba 1 au zaidi.');
              return;
            }
            setSheetState(() {
              busy = true;
              error = null;
            });
            final newName = newCategory.text.trim();
            try {
              Product saved;
              if (!editing) {
                saved = await state.addProduct(
                  name: name.text.trim(),
                  price: parsedPrice,
                  stock: int.parse(stock.text),
                  discountPrice: parsedDiscount,
                  description: description.text.trim(),
                  categoryId: newName.isEmpty ? categoryId : null,
                  categoryName: newName.isEmpty ? null : newName,
                  displayOrder: parsedOrder,
                );
              } else {
                await state.updateProduct(
                  product,
                  name: name.text.trim(),
                  price: parsedPrice,
                  stock: int.parse(stock.text),
                  discountPrice: parsedDiscount,
                  clearDiscount: parsedDiscount == null,
                  description: description.text.trim(),
                  categoryId: newName.isEmpty ? categoryId : null,
                  clearCategory: newName.isEmpty && categoryId == null,
                  categoryName: newName.isEmpty ? null : newName,
                  active: active,
                  featured: featured,
                  displayOrder: parsedOrder,
                );
                saved = product;
                if (saved.id > 0) {
                  for (final item in state.products) {
                    if (item.id == saved.id) saved = item;
                  }
                }
              }
              if (pendingMain != null) {
                await state.uploadProductImage(saved, pendingMain!);
              }
              if (pendingGallery.isNotEmpty) {
                await state.addGalleryImages(saved, pendingGallery);
              }
              if (ctx.mounted) Navigator.pop(ctx);
              if (context.mounted) {
                showNote(
                  context,
                  editing
                      ? 'Bidhaa imehifadhiwa.'
                      : 'Bidhaa imeongezwa kwenye duka.',
                );
              }
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
            }
          }

          Future<void> remove() async {
            final confirmed = await showDialog<bool>(
              context: ctx,
              builder: (dialogCtx) => AlertDialog(
                title: const Text('Futa bidhaa?'),
                content: Text(
                  '"${product!.name}" itaondolewa kwenye duka lako kabisa.',
                ),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(dialogCtx, false),
                    child: const Text('Acha'),
                  ),
                  TextButton(
                    onPressed: () => Navigator.pop(dialogCtx, true),
                    child: const Text('Futa', style: TextStyle(color: _danger)),
                  ),
                ],
              ),
            );
            if (confirmed != true || busy) return;
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await state.deleteProduct(product!);
              if (ctx.mounted) Navigator.pop(ctx);
              if (context.mounted) showNote(context, 'Bidhaa imefutwa.');
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
            }
          }

          return Padding(
            padding: EdgeInsets.fromLTRB(
              20,
              4,
              20,
              MediaQuery.viewInsetsOf(ctx).bottom + 24,
            ),
            child: Form(
              key: formKey,
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      editing ? 'Hariri bidhaa' : 'Ongeza bidhaa',
                      style: NK.title(size: 22),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      editing
                          ? 'Mabadiliko yanaonekana kwenye duka mara moja.'
                          : 'Bidhaa itaonekana kwenye duka lako mara moja.',
                      style: const TextStyle(fontSize: 11.5, color: NK.muted),
                    ),
                    const SizedBox(height: 16),
                    Text('PICHA ZA BIDHAA', style: NK.label(color: NK.green2)),
                    const SizedBox(height: 8),
                    _photoPreview(
                      pendingMain,
                      editing ? live?.imageUrl : null,
                      onTap: busy ? null : chooseMain,
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        const Text(
                          'Picha za ziada',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const Spacer(),
                        Text(
                          '$galleryCount/6',
                          style: const TextStyle(
                            fontSize: 10.5,
                            color: NK.muted,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        if (editing)
                          for (final image in live!.gallery)
                            _GalleryThumb(
                              url: image.url,
                              onRemove: busy
                                  ? null
                                  : () => removeGallery(image),
                            ),
                        for (var i = 0; i < pendingGallery.length; i++)
                          _GalleryThumb(
                            pending: pendingGallery[i],
                            onRemove: () =>
                                setSheetState(() => pendingGallery.removeAt(i)),
                          ),
                        if (galleryCount < 6)
                          GestureDetector(
                            onTap: busy ? null : addGallery,
                            child: Container(
                              width: 62,
                              height: 62,
                              decoration: BoxDecoration(
                                color: Colors.white,
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(color: NK.line),
                              ),
                              child: const Icon(
                                Icons.add_photo_alternate_outlined,
                                size: 20,
                                color: NK.muted,
                              ),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    TextFormField(
                      controller: name,
                      textCapitalization: TextCapitalization.words,
                      decoration: nkField('Jina la bidhaa'),
                      validator: (v) =>
                          (v == null || v.trim().isEmpty) ? 'Weka jina' : null,
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: price,
                      keyboardType: TextInputType.number,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                      decoration: nkField('Bei (TZS)'),
                      validator: (v) {
                        final n = int.tryParse(v ?? '');
                        return (n == null || n <= 0) ? 'Weka bei sahihi' : null;
                      },
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: discount,
                      keyboardType: TextInputType.number,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                      decoration: nkField('Bei ya ofa (hiari)'),
                      validator: (v) {
                        if (v == null || v.trim().isEmpty) return null;
                        final n = int.tryParse(v);
                        return (n == null || n <= 0)
                            ? 'Bei ya ofa si sahihi'
                            : null;
                      },
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: stock,
                      keyboardType: TextInputType.number,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                      decoration: nkField('Idadi iliyopo'),
                      validator: (v) {
                        final n = int.tryParse(v ?? '');
                        return (n == null || n < 0)
                            ? 'Weka idadi sahihi'
                            : null;
                      },
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: description,
                      maxLines: 3,
                      textCapitalization: TextCapitalization.sentences,
                      decoration: nkField('Maelezo (hiari)'),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: displayOrder,
                      keyboardType: TextInputType.number,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                      decoration: nkField(
                        'Mpangilio dukani (1 = mbele, hiari)',
                      ),
                    ),
                    const SizedBox(height: 14),
                    const Text(
                      'Kategoria',
                      style: TextStyle(fontSize: 11.5, color: NK.muted),
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 7,
                      runSpacing: 7,
                      children: [
                        _CategoryChip(
                          label: 'Bila kategoria',
                          selected: categoryId == null,
                          onTap: () => setSheetState(() => categoryId = null),
                        ),
                        for (final category in state.categories)
                          _CategoryChip(
                            label: category.name,
                            selected: categoryId == category.id,
                            onTap: () =>
                                setSheetState(() => categoryId = category.id),
                          ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: newCategory,
                      textCapitalization: TextCapitalization.words,
                      decoration: nkField('Kategoria mpya (hiari)'),
                    ),
                    const SizedBox(height: 6),
                    _SwitchRow(
                      label: 'Bidhaa iko hewani',
                      value: active,
                      onChanged: (v) => setSheetState(() => active = v),
                    ),
                    _SwitchRow(
                      label: 'Bidhaa pendwa',
                      value: featured,
                      onChanged: (v) => setSheetState(() => featured = v),
                    ),
                    if (error != null) _ErrorText(error!),
                    const SizedBox(height: 16),
                    if (editing) ...[
                      NkButton(
                        label: 'Shiriki bidhaa',
                        icon: Icons.share_rounded,
                        primary: false,
                        onPressed: busy
                            ? () {}
                            : () {
                                Navigator.pop(ctx);
                                showProductShareSheet(context, state, live!);
                              },
                      ),
                      const SizedBox(height: 10),
                    ],
                    NkButton(
                      label: busy
                          ? 'Inahifadhi…'
                          : (editing ? 'Hifadhi mabadiliko' : 'Hifadhi bidhaa'),
                      icon: busy ? null : Icons.check_rounded,
                      onPressed: save,
                    ),
                    if (editing) ...[
                      const SizedBox(height: 10),
                      Center(
                        child: TextButton.icon(
                          onPressed: busy ? null : remove,
                          icon: const Icon(
                            Icons.delete_outline_rounded,
                            size: 18,
                            color: _danger,
                          ),
                          label: const Text(
                            'Futa bidhaa',
                            style: TextStyle(
                              fontSize: 12.5,
                              fontWeight: FontWeight.w700,
                              color: _danger,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          );
        },
      );
    },
  );

  _disposeControllers([
    name,
    price,
    discount,
    stock,
    description,
    newCategory,
    displayOrder,
  ]);
}

Future<void> showProductDetailSheet(
  BuildContext context,
  SellerState state,
  Product product,
) async {
  await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    isScrollControlled: true,
    builder: (sheetContext) {
      return ListenableBuilder(
        listenable: state,
        builder: (sheetContext, _) {
          Product live = product;
          for (final item in state.products) {
            if (item.id == product.id) live = item;
          }
          final soldOut = live.stock == 0;
          return SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(18, 0, 18, 18),
              child: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _ProductHero(product: live),
                    const SizedBox(height: 14),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Text(
                            live.name,
                            style: const TextStyle(
                              fontSize: 19,
                              fontWeight: FontWeight.w800,
                              letterSpacing: -0.4,
                              height: 1.15,
                            ),
                          ),
                        ),
                        const SizedBox(width: 10),
                        StatusChip(
                          label: live.active ? 'Iko hewani' : 'Imefichwa',
                          background: live.active ? NK.mint : NK.soft,
                          foreground: live.active ? NK.green : NK.muted,
                          border: live.active ? null : NK.line,
                        ),
                      ],
                    ),
                    const SizedBox(height: 5),
                    Text(
                      live.category ?? 'Bidhaa',
                      style: const TextStyle(fontSize: 11.5, color: NK.muted),
                    ),
                    const SizedBox(height: 12),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          tzs(live.finalPrice),
                          style: const TextStyle(
                            fontSize: 21,
                            fontWeight: FontWeight.w800,
                            letterSpacing: -0.5,
                          ),
                        ),
                        if (live.hasDiscount) ...[
                          const SizedBox(width: 8),
                          Padding(
                            padding: const EdgeInsets.only(bottom: 3),
                            child: Text(
                              tzs(live.price),
                              style: const TextStyle(
                                fontSize: 11,
                                color: NK.muted,
                                decoration: TextDecoration.lineThrough,
                              ),
                            ),
                          ),
                        ],
                        const Spacer(),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 4,
                          ),
                          decoration: BoxDecoration(
                            color: Colors.white,
                            borderRadius: BorderRadius.circular(999),
                            border: Border.all(color: NK.line),
                          ),
                          child: Text(
                            soldOut ? 'Hakuna' : '${live.stock} zilizopo',
                            style: const TextStyle(
                              fontSize: 10.5,
                              fontWeight: FontWeight.w700,
                              color: NK.muted,
                            ),
                          ),
                        ),
                      ],
                    ),
                    if (live.description.trim().isNotEmpty) ...[
                      const SizedBox(height: 14),
                      const SectionLabel('Maelezo'),
                      Text(
                        live.description,
                        style: const TextStyle(
                          fontSize: 12.5,
                          height: 1.5,
                          color: NK.ink,
                        ),
                      ),
                    ],
                    const SizedBox(height: 18),
                    NkButton(
                      label: 'Hariri bidhaa',
                      icon: Icons.edit_rounded,
                      onPressed: () {
                        Navigator.pop(sheetContext);
                        showProductSheet(context, state, product: live);
                      },
                    ),
                    const SizedBox(height: 10),
                    NkButton(
                      label: 'Shiriki bidhaa',
                      icon: Icons.share_rounded,
                      primary: false,
                      onPressed: () {
                        Navigator.pop(sheetContext);
                        showProductShareSheet(context, state, live);
                      },
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      );
    },
  );
}

class _ProductHero extends StatelessWidget {
  const _ProductHero({required this.product});

  final Product product;

  static const _tints = {
    'art_dress': NK.sand,
    'art_shirt': NK.blush,
    'art_kanga': Color(0xFFE8F9D2),
    'art_sandal': NK.soft,
  };

  @override
  Widget build(BuildContext context) {
    final soldOut = product.stock == 0;
    return Container(
      height: 178,
      width: double.infinity,
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: _tints[product.art] ?? NK.soft,
        borderRadius: BorderRadius.circular(NK.radiusMd),
      ),
      child: Stack(
        fit: StackFit.expand,
        children: [
          if (product.imageUrl == null)
            Center(
              child: SvgPicture.asset(
                'assets/images/${product.art}.svg',
                height: 84,
              ),
            )
          else
            Image.network(
              product.imageUrl!,
              fit: BoxFit.cover,
              errorBuilder: (_, _, _) => Center(
                child: SvgPicture.asset(
                  'assets/images/${product.art}.svg',
                  height: 84,
                ),
              ),
            ),
          if (!product.active)
            Positioned(
              top: 10,
              right: 10,
              child: _HeroBadge(
                label: 'Imefichwa',
                background: NK.soft,
                foreground: NK.muted,
                border: NK.line,
              ),
            )
          else if (product.hasDiscount)
            Positioned(
              top: 10,
              right: 10,
              child: _HeroBadge(
                label: '-${product.discountPercent}%',
                background: NK.lime,
                foreground: NK.green,
              ),
            ),
          if (soldOut)
            Positioned(
              bottom: 10,
              left: 10,
              child: _HeroBadge(
                label: 'Imeisha',
                background: NK.blush,
                foreground: _danger,
                border: const Color(0xFFEFC8BC),
              ),
            ),
        ],
      ),
    );
  }
}

class _HeroBadge extends StatelessWidget {
  const _HeroBadge({
    required this.label,
    required this.background,
    required this.foreground,
    this.border,
  });

  final String label;
  final Color background;
  final Color foreground;
  final Color? border;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(999),
        border: border == null ? null : Border.all(color: border!),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 9.5,
          fontWeight: FontWeight.w800,
          color: foreground,
        ),
      ),
    );
  }
}

class _GalleryThumb extends StatelessWidget {
  const _GalleryThumb({this.url, this.pending, this.onRemove});

  final String? url;
  final UploadFile? pending;
  final VoidCallback? onRemove;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 62,
      height: 62,
      child: Stack(
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(12),
            child: pending != null
                ? Image.memory(
                    Uint8List.fromList(pending!.bytes),
                    width: 62,
                    height: 62,
                    fit: BoxFit.cover,
                  )
                : Image.network(
                    url ?? '',
                    width: 62,
                    height: 62,
                    fit: BoxFit.cover,
                    errorBuilder: (_, _, _) => Container(
                      color: NK.soft,
                      alignment: Alignment.center,
                      child: const Icon(
                        Icons.image_outlined,
                        size: 20,
                        color: NK.muted,
                      ),
                    ),
                  ),
          ),
          if (onRemove != null)
            Positioned(
              top: 2,
              right: 2,
              child: GestureDetector(
                onTap: onRemove,
                child: Container(
                  padding: const EdgeInsets.all(3),
                  decoration: const BoxDecoration(
                    color: Colors.white,
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(
                    Icons.close_rounded,
                    size: 12,
                    color: _danger,
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _SwitchRow extends StatelessWidget {
  const _SwitchRow({
    required this.label,
    required this.value,
    required this.onChanged,
  });

  final String label;
  final bool value;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: Text(
            label,
            style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
          ),
        ),
        Switch(
          value: value,
          onChanged: onChanged,
          thumbColor: WidgetStateProperty.resolveWith(
            (states) =>
                states.contains(WidgetState.selected) ? NK.green : Colors.white,
          ),
          trackColor: WidgetStateProperty.resolveWith(
            (states) =>
                states.contains(WidgetState.selected) ? NK.lime : NK.soft,
          ),
          trackOutlineColor: WidgetStateProperty.resolveWith((_) => NK.line),
        ),
      ],
    );
  }
}

Future<void> showOrderSheet(
  BuildContext context,
  SellerState state,
  SellerOrder order,
) async {
  final otpController = TextEditingController();
  var busy = false;
  String? error;

  try {
    await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    isScrollControlled: true,
    builder: (ctx) {
      return StatefulBuilder(
        builder: (ctx, setSheetState) {
          Future<void> run(Future<void> Function() action, String note) async {
            if (busy) return;
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await action();
              if (ctx.mounted) Navigator.pop(ctx);
              if (context.mounted) showNote(context, note);
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
            }
          }

          Future<void> cancel() async {
            final confirmed = await showDialog<bool>(
              context: ctx,
              builder: (dialogCtx) => AlertDialog(
                title: const Text('Ghairi oda?'),
                content: Text(
                  'Oda ${order.code} ya ${order.buyer} itaghairiwa. '
                  'Huwezi kughairi oda iliyolipwa.',
                ),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(dialogCtx, false),
                    child: const Text('Acha'),
                  ),
                  TextButton(
                    onPressed: () => Navigator.pop(dialogCtx, true),
                    child: const Text(
                      'Ghairi oda',
                      style: TextStyle(color: _danger),
                    ),
                  ),
                ],
              ),
            );
            if (confirmed == true) {
              await run(() => state.cancelOrder(order), 'Oda imeghairiwa.');
            }
          }

          final address = [
            order.region,
            order.address,
          ].where((part) => part.isNotEmpty).join(' · ');
          final subtotal = order.subtotal > 0 ? order.subtotal : order.amount;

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
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          'Oda ${order.code}',
                          style: NK.title(size: 22),
                        ),
                      ),
                      statusChip(order.status),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    order.timeLabel.isEmpty
                        ? order.rawStatusLabel
                        : '${order.rawStatusLabel} · ${order.timeLabel}',
                    style: const TextStyle(fontSize: 11, color: NK.muted),
                  ),
                  const SizedBox(height: 14),
                  NkCard(
                    child: Column(
                      children: [
                        _DetailRow('Mteja', order.buyer),
                        const SizedBox(height: 8),
                        _DetailRow(
                          'Simu',
                          order.phone.isEmpty ? '—' : order.phone,
                        ),
                        if (address.isNotEmpty) ...[
                          const SizedBox(height: 8),
                          _DetailRow('Anwani', address),
                        ],
                        const SizedBox(height: 8),
                        _DetailRow('Malipo', order.paymentMethodLabel),
                        const SizedBox(height: 8),
                        _DetailRow('Hali ya malipo', order.paymentStatusLabel),
                      ],
                    ),
                  ),
                  const SizedBox(height: 10),
                  NkCard(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (final line in order.lines) ...[
                          Row(
                            children: [
                              Expanded(
                                child: Text(
                                  '${line.quantity} × ${line.name}',
                                  style: const TextStyle(
                                    fontSize: 11.5,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                              Text(
                                tzs(line.subtotal),
                                style: const TextStyle(
                                  fontSize: 11.5,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                        ],
                        if (order.lines.isEmpty)
                          Text(
                            order.items,
                            style: const TextStyle(fontSize: 11.5),
                          ),
                        const Divider(height: 18, color: NK.line),
                        _DetailRow('Jumla ndogo', tzs(subtotal)),
                        if (order.platformFee > 0) ...[
                          const SizedBox(height: 6),
                          _DetailRow('Tozo ya mfumo', tzs(order.platformFee)),
                        ],
                        const SizedBox(height: 8),
                        _DetailRow('Jumla', tzs(order.amount), bold: true),
                        if (order.sellerAmount > 0) ...[
                          const SizedBox(height: 6),
                          _DetailRow('Utapokea', tzs(order.sellerAmount)),
                        ],
                      ],
                    ),
                  ),
                  if (order.notes.isNotEmpty) ...[
                    const SizedBox(height: 10),
                    NkCard(
                      color: NK.cream,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Maelezo ya mteja', style: NK.label()),
                          const SizedBox(height: 5),
                          Text(
                            order.notes,
                            style: const TextStyle(fontSize: 11.5, height: 1.5),
                          ),
                        ],
                      ),
                    ),
                  ],
                  if (order.protectionHolding) ...[
                    const SizedBox(height: 10),
                    Container(
                      padding: const EdgeInsets.all(11),
                      decoration: BoxDecoration(
                        color: NK.mint,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Row(
                        children: [
                          Icon(
                            Icons.shield_outlined,
                            size: 17,
                            color: NK.green2,
                          ),
                          SizedBox(width: 7),
                          Expanded(
                            child: Text(
                              'Malipo yanatunzwa kwa muda hadi mteja athibitishe kupokea.',
                              style: TextStyle(fontSize: 11, color: NK.green2),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ] else if (order.buyerConfirmed) ...[
                    const SizedBox(height: 10),
                    Container(
                      padding: const EdgeInsets.all(11),
                      decoration: BoxDecoration(
                        color: NK.mint,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Row(
                        children: [
                          Icon(
                            Icons.verified_outlined,
                            size: 17,
                            color: NK.green2,
                          ),
                          SizedBox(width: 7),
                          Expanded(
                            child: Text(
                              'Mteja amethibitisha kupokea bidhaa.',
                              style: TextStyle(fontSize: 11, color: NK.green2),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                  const SizedBox(height: 14),
                  Row(
                    children: [
                      Expanded(
                        child: NkButton(
                          label: 'WhatsApp',
                          iconWidget: const FaIcon(
                            FontAwesomeIcons.whatsapp,
                            size: 17,
                            color: NK.green,
                          ),
                          height: 42,
                          onPressed: () async {
                            final digits = _whatsappDigits(order.phone);
                            final opened =
                                digits.isNotEmpty &&
                                await _openUri(
                                  Uri.parse('https://wa.me/$digits'),
                                );
                            if (!opened && context.mounted) {
                              if (order.phone.isNotEmpty) {
                                await Clipboard.setData(
                                  ClipboardData(text: order.phone),
                                );
                              }
                              if (context.mounted) {
                                showNote(
                                  context,
                                  order.phone.isEmpty
                                      ? 'Namba ya simu haijawekwa.'
                                      : 'Namba imecopy. Fungua WhatsApp na uipaste.',
                                );
                              }
                            }
                          },
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: NkButton(
                          label: 'Piga simu',
                          icon: Icons.call_outlined,
                          primary: false,
                          height: 42,
                          onPressed: () async {
                            if (order.phone.isEmpty) {
                              showNote(context, 'Namba ya simu haijawekwa.');
                              return;
                            }
                            final opened = await _openUri(
                              Uri.parse('tel:${order.phone}'),
                            );
                            if (!opened && context.mounted) {
                              showNote(context, 'Imeshindikana kupiga simu.');
                            }
                          },
                        ),
                      ),
                    ],
                  ),
                  if (error != null) _ErrorText(error!),
                  const SizedBox(height: 12),
                  if (order.open && !order.paid) ...[
                    Container(
                      padding: const EdgeInsets.all(11),
                      decoration: BoxDecoration(
                        color: const Color(0xFFFFF8E1),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Row(
                        children: [
                          Icon(
                            Icons.hourglass_top_rounded,
                            size: 17,
                            color: Color(0xFF92400E),
                          ),
                          SizedBox(width: 7),
                          Expanded(
                            child: Text(
                              'Inasubiri mteja akamilishe malipo kupitia mtandao (Admin).',
                              style: TextStyle(
                                fontSize: 11,
                                color: Color(0xFF92400E),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 8),
                    NkButton(
                      label: 'Ghairi oda',
                      primary: false,
                      onPressed: busy ? () {} : cancel,
                    ),
                  ] else if (order.paid &&
                      !order.cancelled &&
                      !order.buyerConfirmed &&
                      (order.otpRequired || order.protectionHolding)) ...[
                    TextField(
                      controller: otpController,
                      keyboardType: TextInputType.number,
                      inputFormatters: [
                        FilteringTextInputFormatter.digitsOnly,
                        LengthLimitingTextInputFormatter(6),
                      ],
                      style: const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 4,
                      ),
                      decoration: nkField('OTP ya mteja').copyWith(
                        hintText: 'Ingiza tarakimu 6 (mfano 482910)',
                      ),
                    ),
                    const SizedBox(height: 10),
                    NkButton(
                      label: busy
                          ? 'Inathibitisha…'
                          : 'Thibitisha OTP & Fungua Pesa',
                      icon: busy ? null : Icons.verified_outlined,
                      onPressed: () {
                        final code = otpController.text.trim();
                        if (code.length < 4) {
                          setSheetState(
                            () => error = 'Weka OTP sahihi aliyokupa mteja.',
                          );
                          return;
                        }
                        run(
                          () => state.verifyOrderOtp(order, code),
                          'OTP imethibitishwa! Malipo yako yamefunguliwa.',
                        );
                      },
                    ),
                    if (order.open) ...[
                      const SizedBox(height: 8),
                      NkButton(
                        label: busy ? 'Inatuma…' : 'Nimewasilisha mzigo',
                        icon: busy ? null : Icons.local_shipping_outlined,
                        primary: false,
                        onPressed: () => run(
                          () => state.markDelivered(order),
                          'Oda imewekwa kama imewasilishwa.',
                        ),
                      ),
                    ],
                  ] else if (order.open && order.paid) ...[
                    NkButton(
                      label: busy ? 'Inatuma…' : 'Nimewasilisha',
                      icon: busy ? null : Icons.local_shipping_outlined,
                      onPressed: () => run(
                        () => state.markDelivered(order),
                        'Oda imewekwa kama imewasilishwa.',
                      ),
                    ),
                  ] else ...[
                    NkButton(
                      label: 'Funga',
                      primary: false,
                      onPressed: () => Navigator.pop(ctx),
                    ),
                  ],
                ],
              ),
            ),
          );
        },
      );
    },
  );
  } finally {
    _disposeControllers([otpController]);
  }
}

Future<void> showContactSheet(BuildContext context, SellerOrder order) async {
  final phone = order.phone;
  await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    builder: (ctx) {
      return Padding(
        padding: const EdgeInsets.fromLTRB(20, 4, 20, 24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(order.buyer, style: NK.title(size: 22)),
            const SizedBox(height: 4),
            Text(
              phone.isEmpty ? 'Namba ya simu haijawekwa.' : phone,
              style: const TextStyle(fontSize: 11.5, color: NK.muted),
            ),
            const SizedBox(height: 16),
            NkButton(
              label: 'Wasiliana kupitia WhatsApp',
              iconWidget: const FaIcon(
                FontAwesomeIcons.whatsapp,
                size: 18,
                color: NK.green,
              ),
              onPressed: () async {
                if (phone.isEmpty) return;
                final opened = await _openUri(
                  Uri.parse('https://wa.me/${_whatsappDigits(phone)}'),
                );
                if (!opened && context.mounted) {
                  await Clipboard.setData(ClipboardData(text: phone));
                  if (context.mounted) {
                    showNote(
                      context,
                      'Namba imecopy. Fungua WhatsApp na uipaste.',
                    );
                  }
                }
              },
            ),
            const SizedBox(height: 8),
            NkButton(
              label: 'Piga simu',
              icon: Icons.call_outlined,
              primary: false,
              onPressed: () async {
                if (phone.isEmpty) return;
                final opened = await _openUri(Uri.parse('tel:$phone'));
                if (!opened && context.mounted) {
                  showNote(context, 'Imeshindikana kupiga simu.');
                }
              },
            ),
            const SizedBox(height: 8),
            NkButton(
              label: 'Copy namba',
              icon: Icons.copy_rounded,
              primary: false,
              onPressed: () async {
                if (phone.isEmpty) return;
                await Clipboard.setData(ClipboardData(text: phone));
                if (ctx.mounted) {
                  Navigator.pop(ctx);
                  showNote(context, 'Namba imecopy.');
                }
              },
            ),
          ],
        ),
      );
    },
  );
}

Future<void> showWithdrawSheet(BuildContext context, SellerState state) async {
  var busy = false;
  String? error;
  final destination = state.lipaNumber.isNotEmpty
      ? '${state.lipaType.isEmpty ? 'Lipa Namba' : state.lipaType} '
            '${state.lipaNumber}'
      : (state.shopWhatsapp.isEmpty
            ? 'Namba ya simu ya duka'
            : state.shopWhatsapp);

  await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    builder: (ctx) {
      return StatefulBuilder(
        builder: (ctx, setSheetState) {
          Future<void> submit() async {
            if (busy || !state.canWithdraw) return;
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              final message = await state.requestWithdraw();
              if (ctx.mounted) Navigator.pop(ctx);
              if (context.mounted) showNote(context, message);
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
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
                  Text('Toa pesa', style: NK.title(size: 22)),
                  const SizedBox(height: 12),
                  NkCard(
                    child: Column(
                      children: [
                        _DetailRow(
                          'Tayari kutolewa',
                          tzs(state.unsettledTotal),
                          bold: true,
                        ),
                        const SizedBox(height: 8),
                        _DetailRow('Kinakwenda', destination),
                        if (state.heldCount > 0) ...[
                          const SizedBox(height: 8),
                          _DetailRow(
                            'Inatunzwa kwa muda',
                            tzs(state.protectedTotal),
                          ),
                        ],
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  NkCard(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Jinsi inavyofanya kazi',
                          style: TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          '1. Mteja anathibitisha kuwa amepokea bidhaa.\n'
                          '2. Malipo yanaachiliwa kwenda salio lako.\n'
                          '3. Unatoa hapa kwenda Lipa Namba au simu yako.',
                          style: TextStyle(
                            fontSize: 11.5,
                            color: NK.muted,
                            height: 1.6,
                          ),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          state.heldCount > 0
                              ? 'Malipo yanayotunzwa kwa muda yanatolewa '
                                    'baada ya mteja kuthibitisha au saa 48 '
                                    'baada ya kuwasilisha.'
                              : 'Pesa mpya zinaonekana hapa baada ya oda '
                                    'kuthibitishwa.',
                          style: const TextStyle(
                            fontSize: 10.5,
                            color: NK.muted,
                            height: 1.5,
                          ),
                        ),
                      ],
                    ),
                  ),
                  if (error != null) _ErrorText(error!),
                  const SizedBox(height: 16),
                  NkButton(
                    label: !state.canWithdraw
                        ? 'Hakuna kinachosubiri kutoa'
                        : (busy ? 'Inatuma…' : 'Tuma ombi la utoaji'),
                    icon: !state.canWithdraw
                        ? null
                        : (busy ? null : Icons.download_rounded),
                    primary: state.canWithdraw,
                    onPressed: state.canWithdraw
                        ? submit
                        : () => showNote(
                            context,
                            state.heldCount > 0
                                ? 'Malipo yanayotunzwa yanatolewa baada ya mteja kuthibitisha kupokea.'
                                : 'Hakuna mauzo yanayosubiri kulipwa kwa sasa.',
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

Future<void> showShopSettingsSheet(
  BuildContext context,
  SellerState state,
) async {
  final name = TextEditingController(text: state.shopName);
  final whatsapp = TextEditingController(text: state.shopWhatsapp);
  final phone = TextEditingController(text: state.shopPhone);
  final location = TextEditingController(text: state.shopLocation);
  final bio = TextEditingController(text: state.shopBio);
  final instagram = TextEditingController(text: state.shopInstagram);
  final tiktok = TextEditingController(text: state.shopTiktok);
  final lipaType = TextEditingController(text: state.lipaType);
  final lipaNumber = TextEditingController(text: state.lipaNumber);
  final lipaName = TextEditingController(text: state.lipaName);
  final slug = TextEditingController(text: state.shopSlug);
  final themeColor = TextEditingController(text: state.shopThemeColor);
  final formKey = GlobalKey<FormState>();
  var experience = state.shopExperience;
  UploadFile? pendingLogo;
  var busy = false;
  String? error;

  await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    isScrollControlled: true,
    builder: (ctx) {
      return StatefulBuilder(
        builder: (ctx, setSheetState) {
          Future<void> chooseLogo() async {
            final picked = await _pickPhoto('logo');
            if (picked != null && ctx.mounted) {
              setSheetState(() => pendingLogo = picked);
            }
          }

          Future<void> save() async {
            if (busy) return;
            if (!formKey.currentState!.validate()) return;
            final colorText = themeColor.text.trim();
            if (colorText.isNotEmpty &&
                !RegExp(r'^#[0-9a-fA-F]{6}$').hasMatch(colorText)) {
              setSheetState(
                () => error = 'Rangi iwe mfano #0F172A (herufi 6 baada ya #).',
              );
              return;
            }
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await state.updateStore(
                name: name.text.trim(),
                whatsapp: whatsapp.text.trim(),
                phone: phone.text.trim(),
                location: location.text.trim(),
                bio: bio.text.trim(),
                instagram: instagram.text.trim(),
                tiktok: tiktok.text.trim(),
                lipaType: lipaType.text.trim(),
                lipaNumber: lipaNumber.text.trim(),
                lipaName: lipaName.text.trim(),
                slug: slug.text.trim().isEmpty ? null : slug.text.trim(),
                themeColor: colorText.isEmpty ? null : colorText,
                experience: experience,
              );
              if (pendingLogo != null) {
                await state.uploadShopLogo(pendingLogo!);
              }
              if (ctx.mounted) {
                Navigator.pop(ctx);
              }
              if (context.mounted) {
                showNote(context, 'Mipangilio ya duka imehifadhiwa.');
              }
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
            }
          }

          return Padding(
            padding: EdgeInsets.fromLTRB(
              20,
              4,
              20,
              MediaQuery.viewInsetsOf(ctx).bottom + 24,
            ),
            child: Form(
              key: formKey,
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Mipangilio ya duka', style: NK.title(size: 22)),
                    const SizedBox(height: 4),
                    const Text(
                      'Taarifa hizi zinaonekana kwa wateja kwenye duka lako.',
                      style: TextStyle(fontSize: 11.5, color: NK.muted),
                    ),
                    const SizedBox(height: 16),
                    Row(
                      children: [
                        ClipRRect(
                          borderRadius: BorderRadius.circular(14),
                          child: SizedBox(
                            width: 58,
                            height: 58,
                            child: pendingLogo != null
                                ? Image.memory(
                                    Uint8List.fromList(pendingLogo!.bytes),
                                    fit: BoxFit.cover,
                                  )
                                : (state.shopLogo == null
                                      ? Container(
                                          color: NK.soft,
                                          alignment: Alignment.center,
                                          child: const Icon(
                                            Icons.storefront_outlined,
                                            size: 22,
                                            color: NK.muted,
                                          ),
                                        )
                                      : Image.network(
                                          state.shopLogo!,
                                          fit: BoxFit.cover,
                                          errorBuilder: (_, _, _) => Container(
                                            color: NK.soft,
                                            alignment: Alignment.center,
                                            child: const Icon(
                                              Icons.storefront_outlined,
                                              size: 22,
                                              color: NK.muted,
                                            ),
                                          ),
                                        )),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: NkButton(
                            label: state.shopLogo == null && pendingLogo == null
                                ? 'Pakia nembo ya duka'
                                : 'Badilisha nembo',
                            icon: Icons.photo_camera_outlined,
                            primary: false,
                            height: 40,
                            onPressed: busy ? () {} : chooseLogo,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    const SizedBox(height: 14),
                    TextFormField(
                      controller: name,
                      textCapitalization: TextCapitalization.words,
                      decoration: nkField('Jina la duka'),
                      validator: (v) => (v == null || v.trim().isEmpty)
                          ? 'Weka jina la duka'
                          : null,
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: slug,
                      keyboardType: TextInputType.url,
                      onChanged: (_) => setSheetState(() {}),
                      decoration: nkField('Link ya duka (herufi na - tu)'),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Link: nunuakwangu.com/store/'
                      '${slug.text.trim().isEmpty ? '...' : slug.text.trim()}',
                      style: const TextStyle(fontSize: 10.5, color: NK.muted),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: themeColor,
                      textCapitalization: TextCapitalization.characters,
                      decoration: nkField('Rangi ya duka (mfano #0F172A)'),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: whatsapp,
                      keyboardType: TextInputType.phone,
                      decoration: nkField('WhatsApp ya oda'),
                      validator: (v) {
                        final digits = (v ?? '').replaceAll(
                          RegExp(r'[^0-9]'),
                          '',
                        );
                        return digits.length < 9 ? 'Weka namba sahihi' : null;
                      },
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: phone,
                      keyboardType: TextInputType.phone,
                      decoration: nkField('Namba nyingine ya simu (hiari)'),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: location,
                      textCapitalization: TextCapitalization.words,
                      decoration: nkField('Mahali lilipo duka'),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: bio,
                      maxLines: 3,
                      textCapitalization: TextCapitalization.sentences,
                      decoration: nkField('Maelezo mafupi (bio)'),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: instagram,
                      decoration: nkField('Instagram (hiari)'),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: tiktok,
                      decoration: nkField('TikTok (hiari)'),
                    ),
                    const SizedBox(height: 14),
                    Text(
                      'AKAUNTI YA KUPOKEA MALIPO (PAYOUT)',
                      style: NK.label(color: NK.green2),
                    ),
                    const SizedBox(height: 8),
                    TextFormField(
                      controller: lipaType,
                      decoration: nkField('Mtandao / Aina ya akaunti'),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: lipaNumber,
                      keyboardType: TextInputType.number,
                      decoration: nkField('Namba ya malipo'),
                    ),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: lipaName,
                      textCapitalization: TextCapitalization.characters,
                      decoration: nkField('Jina lililosajiliwa'),
                    ),
                    if (error != null) _ErrorText(error!),
                    const SizedBox(height: 16),
                    NkButton(
                      label: busy ? 'Inahifadhi…' : 'Hifadhi mabadiliko',
                      icon: busy ? null : Icons.check_rounded,
                      onPressed: save,
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      );
    },
  );

  _disposeControllers([
    name,
    whatsapp,
    phone,
    location,
    bio,
    instagram,
    tiktok,
    lipaType,
    lipaNumber,
    lipaName,
    slug,
    themeColor,
  ]);
}

Future<void> showCategoriesSheet(
  BuildContext context,
  SellerState state,
) async {
  final name = TextEditingController();
  var busy = false;
  String? error;

  await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    isScrollControlled: true,
    builder: (ctx) {
      return StatefulBuilder(
        builder: (ctx, setSheetState) {
          Future<void> add() async {
            if (busy) return;
            final value = name.text.trim();
            if (value.isEmpty) {
              setSheetState(() => error = 'Weka jina la kategoria.');
              return;
            }
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await state.addCategory(value);
              name.clear();
              if (ctx.mounted) setSheetState(() => busy = false);
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
            }
          }

          Future<void> remove(Category category) async {
            final confirmed = await showDialog<bool>(
              context: ctx,
              builder: (dialogCtx) => AlertDialog(
                title: const Text('Futa kategoria?'),
                content: Text(
                  'Bidhaa zilizo kwenye "${category.name}" zitabaki, '
                  'lakini hazitakuwa na kategoria.',
                ),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(dialogCtx, false),
                    child: const Text('Acha'),
                  ),
                  TextButton(
                    onPressed: () => Navigator.pop(dialogCtx, true),
                    child: const Text('Futa', style: TextStyle(color: _danger)),
                  ),
                ],
              ),
            );
            if (confirmed != true || busy) return;
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await state.deleteCategory(category);
              if (ctx.mounted) setSheetState(() => busy = false);
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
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
                  Text('Kategoria', style: NK.title(size: 22)),
                  const SizedBox(height: 4),
                  const Text(
                    'Panga bidhaa zako kwenye makundi ili wateja '
                    'wapate kuchagua kwa urahisi.',
                    style: TextStyle(fontSize: 11.5, color: NK.muted),
                  ),
                  const SizedBox(height: 14),
                  if (state.categories.isEmpty)
                    const Padding(
                      padding: EdgeInsets.symmetric(vertical: 18),
                      child: Center(
                        child: Text(
                          'Hakuna kategoria bado. Ongeza moja hapa chini.',
                          style: TextStyle(fontSize: 11.5, color: NK.muted),
                        ),
                      ),
                    )
                  else
                    Container(
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: NK.line),
                      ),
                      child: Column(
                        children: [
                          for (var i = 0; i < state.categories.length; i++) ...[
                            if (i > 0)
                              const Divider(
                                height: 1,
                                indent: 13,
                                endIndent: 13,
                                color: NK.line,
                              ),
                            Padding(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 13,
                                vertical: 9,
                              ),
                              child: Row(
                                children: [
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          state.categories[i].name,
                                          style: const TextStyle(
                                            fontSize: 12.5,
                                            fontWeight: FontWeight.w700,
                                          ),
                                        ),
                                        Text(
                                          '${state.categories[i].products} '
                                          'bidhaa',
                                          style: const TextStyle(
                                            fontSize: 10,
                                            color: NK.muted,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  IconButton(
                                    onPressed: busy
                                        ? null
                                        : () => remove(state.categories[i]),
                                    icon: const Icon(
                                      Icons.delete_outline_rounded,
                                      size: 18,
                                      color: _danger,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  const SizedBox(height: 14),
                  TextFormField(
                    controller: name,
                    textCapitalization: TextCapitalization.words,
                    decoration: nkField('Kategoria mpya'),
                  ),
                  if (error != null) _ErrorText(error!),
                  const SizedBox(height: 14),
                  NkButton(
                    label: busy ? 'Inaongeza…' : 'Ongeza kategoria',
                    icon: busy ? null : Icons.add_rounded,
                    onPressed: add,
                  ),
                ],
              ),
            ),
          );
        },
      );
    },
  );

  _disposeControllers([name]);
}

Future<void> showBannersSheet(BuildContext context, SellerState state) async {
  final title = TextEditingController();
  final subtitle = TextEditingController();
  final cta = TextEditingController(text: 'Nunua Sasa');
  int? productId;
  UploadFile? image;
  var busy = false;
  String? error;

  await showModalBottomSheet<void>(
    context: context,
    constraints: NkResponsive.sheetConstraints(context),
    isScrollControlled: true,
    builder: (ctx) {
      return StatefulBuilder(
        builder: (ctx, setSheetState) {
          Future<void> chooseImage() async {
            final picked = await _pickPhoto('image');
            if (picked != null && ctx.mounted) {
              setSheetState(() => image = picked);
            }
          }

          Future<void> create() async {
            if (busy) return;
            final value = title.text.trim();
            if (value.isEmpty) {
              setSheetState(() => error = 'Weka kichwa cha bango.');
              return;
            }
            if (image == null) {
              setSheetState(() => error = 'Chagua picha ya bango.');
              return;
            }
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await state.addBanner(
                title: value,
                subtitle: subtitle.text.trim(),
                image: image!,
                productId: productId,
                ctaText: cta.text.trim().isEmpty
                    ? 'Nunua Sasa'
                    : cta.text.trim(),
              );
              title.clear();
              subtitle.clear();
              cta.text = 'Nunua Sasa';
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  image = null;
                });
              }
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
            }
          }

          Future<void> remove(SellerBanner banner) async {
            final confirmed = await showDialog<bool>(
              context: ctx,
              builder: (dialogCtx) => AlertDialog(
                title: const Text('Futa bango?'),
                content: Text(
                  '"${banner.title}" litaondolewa kwenye duka lako.',
                ),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(dialogCtx, false),
                    child: const Text('Acha'),
                  ),
                  TextButton(
                    onPressed: () => Navigator.pop(dialogCtx, true),
                    child: const Text('Futa', style: TextStyle(color: _danger)),
                  ),
                ],
              ),
            );
            if (confirmed != true || busy) return;
            setSheetState(() {
              busy = true;
              error = null;
            });
            try {
              await state.deleteBanner(banner);
              if (ctx.mounted) setSheetState(() => busy = false);
            } on ApiException catch (exception) {
              if (ctx.mounted) {
                setSheetState(() {
                  busy = false;
                  error = exception.message;
                });
              }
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
                  Text('Matangazo ya duka', style: NK.title(size: 22)),
                  const SizedBox(height: 4),
                  const Text(
                    'Bango la ofa linaonekana juu ya duka lako '
                    'na kuvutia wateja.',
                    style: TextStyle(fontSize: 11.5, color: NK.muted),
                  ),
                  const SizedBox(height: 14),
                  if (state.banners.isEmpty)
                    const Padding(
                      padding: EdgeInsets.symmetric(vertical: 14),
                      child: Center(
                        child: Text(
                          'Hakuna bango bado. Ongeza la kwanza hapa chini.',
                          style: TextStyle(fontSize: 11.5, color: NK.muted),
                        ),
                      ),
                    )
                  else
                    Container(
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: NK.line),
                      ),
                      child: Column(
                        children: [
                          for (var i = 0; i < state.banners.length; i++) ...[
                            if (i > 0)
                              const Divider(
                                height: 1,
                                indent: 13,
                                endIndent: 13,
                                color: NK.line,
                              ),
                            Padding(
                              padding: const EdgeInsets.all(10),
                              child: Row(
                                children: [
                                  ClipRRect(
                                    borderRadius: BorderRadius.circular(9),
                                    child: SizedBox(
                                      width: 66,
                                      height: 44,
                                      child: state.banners[i].imageUrl == null
                                          ? Container(
                                              color: NK.soft,
                                              alignment: Alignment.center,
                                              child: const Icon(
                                                Icons.image_outlined,
                                                size: 18,
                                                color: NK.muted,
                                              ),
                                            )
                                          : Image.network(
                                              state.banners[i].imageUrl!,
                                              fit: BoxFit.cover,
                                              errorBuilder: (_, _, _) =>
                                                  Container(color: NK.soft),
                                            ),
                                    ),
                                  ),
                                  const SizedBox(width: 10),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          state.banners[i].title,
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                          style: const TextStyle(
                                            fontSize: 12,
                                            fontWeight: FontWeight.w700,
                                          ),
                                        ),
                                        const SizedBox(height: 2),
                                        Text(
                                          state.banners[i].productName ??
                                              (state.banners[i].subtitle.isEmpty
                                                  ? 'Bango la duka'
                                                  : state.banners[i].subtitle),
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                          style: const TextStyle(
                                            fontSize: 10,
                                            color: NK.muted,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  IconButton(
                                    onPressed: busy
                                        ? null
                                        : () => remove(state.banners[i]),
                                    icon: const Icon(
                                      Icons.delete_outline_rounded,
                                      size: 18,
                                      color: _danger,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  const SizedBox(height: 16),
                  Text('BANGO JIPYA', style: NK.label(color: NK.green2)),
                  const SizedBox(height: 8),
                  TextFormField(
                    controller: title,
                    textCapitalization: TextCapitalization.words,
                    decoration: nkField('Kichwa cha bango'),
                  ),
                  const SizedBox(height: 10),
                  TextFormField(
                    controller: subtitle,
                    textCapitalization: TextCapitalization.sentences,
                    decoration: nkField('Maelezo madogo (hiari)'),
                  ),
                  const SizedBox(height: 10),
                  TextFormField(
                    controller: cta,
                    textCapitalization: TextCapitalization.words,
                    decoration: nkField('Maneno ya kitufe'),
                  ),
                  const SizedBox(height: 10),
                  DropdownButtonFormField<int?>(
                    initialValue: productId,
                    isExpanded: true,
                    decoration: nkField('Unganisha na bidhaa (hiari)'),
                    items: [
                      const DropdownMenuItem<int?>(
                        value: null,
                        child: Text(
                          'Bila bidhaa',
                          style: TextStyle(fontSize: 12),
                        ),
                      ),
                      for (final product in state.products)
                        DropdownMenuItem<int?>(
                          value: product.id,
                          child: Text(
                            product.name,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 12),
                          ),
                        ),
                    ],
                    onChanged: (value) =>
                        setSheetState(() => productId = value),
                  ),
                    const SizedBox(height: 10),
                    _photoPreview(
                      image,
                      null,
                      onTap: busy ? null : chooseImage,
                    ),
                    if (error != null) _ErrorText(error!),
                  const SizedBox(height: 14),
                  NkButton(
                    label: busy ? 'Inatuma…' : 'Weka bango',
                    icon: busy ? null : Icons.campaign_outlined,
                    onPressed: create,
                  ),
                ],
              ),
            ),
          );
        },
      );
    },
  );

  _disposeControllers([title, subtitle, cta]);
}

class _DetailRow extends StatelessWidget {
  const _DetailRow(this.label, this.value, {this.bold = false});

  final String label;
  final String value;
  final bool bold;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Text(label, style: const TextStyle(fontSize: 11.5, color: NK.muted)),
        const Spacer(),
        Flexible(
          child: Text(
            value,
            textAlign: TextAlign.right,
            style: TextStyle(
              fontSize: 12,
              fontWeight: bold ? FontWeight.w800 : FontWeight.w600,
            ),
          ),
        ),
      ],
    );
  }
}
