import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:image_picker/image_picker.dart';
import 'package:material_ui/material_ui.dart';

import '../data/api_client.dart';
import '../data/seller_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/nk_button.dart';
import '../widgets/responsive.dart';
import '../widgets/share_sheet.dart';

/// Instagram-style composer: capture or import a photo, apply a light edit,
/// tag a product and publish straight to the public feed.
class StudioScreen extends StatefulWidget {
  const StudioScreen({super.key, required this.state});

  final SellerState state;

  @override
  State<StudioScreen> createState() => _StudioScreenState();
}

class _StudioScreenState extends State<StudioScreen> {
  final _picker = ImagePicker();
  final _caption = TextEditingController();

  Uint8List? _photo;
  double _aspect = 4 / 5;
  int _filter = 0;
  double _brightness = 0;
  int? _productId;
  bool _busy = false;
  Product? _published;

  static const _aspects = <(double, String)>[
    (4 / 5, '4:5'),
    (1, '1:1'),
    (16 / 9, '16:9'),
  ];

  static const _filters = <String, List<double>>{
    'Original': [
      1, 0, 0, 0, 0,
      0, 1, 0, 0, 0,
      0, 0, 1, 0, 0,
      0, 0, 0, 1, 0,
    ],
    'Angaza': [
      1.08, 0.02, 0, 0, 8,
      0.02, 1.04, 0, 0, 4,
      0, 0, 1.02, 0, 0,
      0, 0, 0, 1, 0,
    ],
    'Baridi': [
      0.95, 0, 0, 0, -4,
      0, 1.0, 0.02, 0, 0,
      0.02, 0, 1.1, 0, 10,
      0, 0, 0, 1, 0,
    ],
    'Monokrom': [
      0.33, 0.33, 0.33, 0, 0,
      0.33, 0.33, 0.33, 0, 0,
      0.33, 0.33, 0.33, 0, 0,
      0, 0, 0, 1, 0,
    ],
    'Vivid': [
      1.2, -0.1, -0.1, 0, 0,
      -0.1, 1.2, -0.1, 0, 0,
      -0.1, -0.1, 1.2, 0, 0,
      0, 0, 0, 1, 0,
    ],
  };

  List<double> get _matrix {
    final base = _filters.values.elementAt(_filter);
    final shift = _brightness * 255;
    final matrix = List<double>.from(base);
    matrix[4] = matrix[4] + shift;
    matrix[9] = matrix[9] + shift;
    matrix[14] = matrix[14] + shift;
    return matrix;
  }

  @override
  void dispose() {
    _caption.dispose();
    super.dispose();
  }

  Future<void> _pick(ImageSource source) async {
    try {
      final picked = await _picker.pickImage(
        source: source,
        maxWidth: 2000,
        maxHeight: 2000,
        imageQuality: 90,
      );
      if (picked == null) return;
      final bytes = await picked.readAsBytes();
      if (!mounted) return;
      setState(() => _photo = bytes);
    } catch (_) {
      if (!mounted) return;
      showNote(context, 'Imeshindikana kufungua picha. Jaribu tena.');
    }
  }

  Future<Uint8List?> _renderEdited() async {
    final source = _photo;
    if (source == null) return null;
    final codec = await ui.instantiateImageCodec(source);
    final frame = await codec.getNextFrame();
    final image = frame.image;

    const outputWidth = 1080.0;
    final outputHeight = outputWidth / _aspect;

    final sourceAspect = image.width / image.height;
    double sourceWidth;
    double sourceHeight;
    if (sourceAspect > _aspect) {
      sourceHeight = image.height.toDouble();
      sourceWidth = sourceHeight * _aspect;
    } else {
      sourceWidth = image.width.toDouble();
      sourceHeight = sourceWidth / _aspect;
    }
    final sourceRect = Rect.fromCenter(
      center: Offset(image.width / 2, image.height / 2),
      width: sourceWidth,
      height: sourceHeight,
    );

    final recorder = ui.PictureRecorder();
    final canvas = Canvas(recorder);
    canvas.drawImageRect(
      image,
      sourceRect,
      Rect.fromLTWH(0, 0, outputWidth, outputHeight),
      Paint()
        ..filterQuality = FilterQuality.high
        ..colorFilter = ColorFilter.matrix(_matrix),
    );
    final picture = recorder.endRecording();
    final output = await picture.toImage(
      outputWidth.toInt(),
      outputHeight.toInt(),
    );
    final data = await output.toByteData(format: ui.ImageByteFormat.png);
    image.dispose();
    output.dispose();
    picture.dispose();
    return data?.buffer.asUint8List();
  }

  Future<void> _publish() async {
    if (_photo == null) {
      showNote(context, 'Chagua picha ya bidhaa kwanza.');
      return;
    }
    if (_productId == null) {
      showNote(context, 'Chagua bidhaa ili post iwe na link ya kununua.');
      return;
    }
    setState(() => _busy = true);
    try {
      final bytes = await _renderEdited();
      if (bytes == null) throw StateError('render_failed');
      final product = await widget.state.publishPost(
        caption: _caption.text.trim(),
        productId: _productId,
        photo: UploadFile(
          field: 'image',
          filename: 'studio_${DateTime.now().millisecondsSinceEpoch}.png',
          bytes: bytes,
        ),
      );
      if (!mounted) return;
      setState(() {
        _published = product;
        _busy = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _busy = false);
      showNote(context, '$error');
    }
  }

  void _reset() {
    setState(() {
      _photo = null;
      _caption.clear();
      _filter = 0;
      _brightness = 0;
      _aspect = 4 / 5;
      _published = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.state,
      builder: (context, _) {
        return NkContent(
          child: ListView(
            padding: NkResponsive.pagePadding(context),
            children: [
              const ScreenHeader(
                eyebrow: 'Studio',
                title: 'Tengeneza post',
              ),
              if (_published != null)
                _SuccessPanel(
                  product: _published!,
                  onShare: () => showProductShareSheet(
                    context,
                    widget.state,
                    _published!,
                  ),
                  onNew: _reset,
                )
              else
                LayoutBuilder(
                  builder: (context, constraints) {
                    final wide = constraints.maxWidth >=
                        NkResponsive.twoPaneBreakpoint;

                    final editor = Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        _photoPanel(),
                        if (_photo != null) ...[
                          const SizedBox(height: 14),
                          _aspectPicker(),
                          const SizedBox(height: 12),
                          _filterPicker(),
                          const SizedBox(height: 4),
                          Row(
                            children: [
                              const Icon(
                                Icons.brightness_6_outlined,
                                size: 17,
                                color: NK.muted,
                              ),
                              Expanded(
                                child: Slider(
                                  value: _brightness,
                                  min: -0.35,
                                  max: 0.35,
                                  divisions: 28,
                                  activeColor: NK.green,
                                  onChanged: (value) =>
                                      setState(() => _brightness = value),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ],
                    );

                    final details = Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        _productPicker(),
                        const SizedBox(height: 16),
                        TextField(
                          controller: _caption,
                          maxLines: 4,
                          maxLength: 2200,
                          style: const TextStyle(
                            fontSize: 14,
                            color: NK.ink,
                          ),
                          decoration: InputDecoration(
                            hintText:
                                'Andika maelezo ya post... (bei, ukubwa, rangi)',
                            hintStyle: const TextStyle(
                              fontSize: 13,
                              color: NK.muted,
                            ),
                            filled: true,
                            fillColor: Colors.white,
                            counterStyle: const TextStyle(
                              fontSize: 10,
                              color: NK.muted,
                            ),
                            contentPadding: const EdgeInsets.all(14),
                            enabledBorder: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(14),
                              borderSide:
                                  const BorderSide(color: NK.line),
                            ),
                            focusedBorder: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(14),
                              borderSide: const BorderSide(
                                color: NK.green,
                                width: 1.4,
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(height: 6),
                        NkButton(
                          label: _busy
                              ? 'Inachapisha...'
                              : 'Chapisha kwenye feed',
                          icon: _busy ? null : Icons.publish_rounded,
                          onPressed: _busy ? () {} : _publish,
                        ),
                        const SizedBox(height: 10),
                        const Text(
                          'Post itaonekana kwenye ukurasa wa mwanzo wa '
                          'Nunua Kwangu na itaunganishwa moja kwa moja na '
                          'bidhaa uliyochagua.',
                          style: TextStyle(
                            fontSize: 11,
                            color: NK.muted,
                            height: 1.4,
                          ),
                        ),
                      ],
                    );

                    if (!wide) {
                      return Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          editor,
                          const SizedBox(height: 16),
                          details,
                        ],
                      );
                    }

                    return Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(flex: 3, child: editor),
                        const SizedBox(width: 24),
                        Expanded(flex: 2, child: details),
                      ],
                    );
                  },
                ),
            ],
          ),
        );
      },
    );
  }

  Widget _photoPanel() {
    final photo = _photo;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 460),
        child: AspectRatio(
          aspectRatio: _aspect,
          child: Container(
        decoration: BoxDecoration(
          color: NK.soft,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: NK.line),
        ),
        clipBehavior: Clip.antiAlias,
        child: photo == null
            ? Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Container(
                    width: 62,
                    height: 62,
                    decoration: const BoxDecoration(
                      color: NK.lime,
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(
                      Icons.add_a_photo_outlined,
                      color: NK.green,
                      size: 28,
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Text(
                    'Chagua au piga picha',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w800,
                      color: NK.ink,
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'Picha ndiyo inayoongoza post yako',
                    style: TextStyle(fontSize: 11.5, color: NK.muted),
                  ),
                  const SizedBox(height: 18),
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      NkButton(
                        label: 'Galeri',
                        icon: Icons.photo_library_outlined,
                        height: 42,
                        onPressed: () => _pick(ImageSource.gallery),
                      ),
                      const SizedBox(width: 10),
                      NkButton(
                        label: 'Kamera',
                        icon: Icons.photo_camera_outlined,
                        primary: false,
                        height: 42,
                        onPressed: () => _pick(ImageSource.camera),
                      ),
                    ],
                  ),
                ],
              )
            : Stack(
                fit: StackFit.expand,
                children: [
                  ColorFiltered(
                    colorFilter: ColorFilter.matrix(_matrix),
                    child: Image.memory(photo, fit: BoxFit.cover),
                  ),
                  Positioned(
                    top: 10,
                    right: 10,
                    child: Row(
                      children: [
                        _photoAction(
                          Icons.photo_library_outlined,
                          () => _pick(ImageSource.gallery),
                        ),
                        const SizedBox(width: 8),
                        _photoAction(
                          Icons.photo_camera_outlined,
                          () => _pick(ImageSource.camera),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
          ),
        ),
      ),
    );
  }

  Widget _photoAction(IconData icon, VoidCallback onTap) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        width: 36,
        height: 36,
        decoration: BoxDecoration(
          color: Colors.black.withValues(alpha: 0.55),
          shape: BoxShape.circle,
        ),
        child: Icon(icon, size: 18, color: Colors.white),
      ),
    );
  }

  Widget _aspectPicker() {
    return Wrap(
      spacing: 8,
      children: [
        for (final entry in _aspects)
          _chip(
            entry.$2,
            selected: _aspect == entry.$1,
            onTap: () => setState(() => _aspect = entry.$1),
          ),
      ],
    );
  }

  Widget _filterPicker() {
    return SizedBox(
      height: 38,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        itemCount: _filters.length,
        separatorBuilder: (_, _) => const SizedBox(width: 8),
        itemBuilder: (context, index) => _chip(
          _filters.keys.elementAt(index),
          selected: _filter == index,
          onTap: () => setState(() => _filter = index),
        ),
      ),
    );
  }

  Widget _chip(String label,
      {required bool selected, required VoidCallback onTap}) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        decoration: BoxDecoration(
          color: selected ? NK.green : Colors.white,
          borderRadius: BorderRadius.circular(999),
          border: Border.all(color: selected ? NK.green : NK.line),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 12,
            fontWeight: FontWeight.w700,
            color: selected ? NK.cream : NK.ink,
          ),
        ),
      ),
    );
  }

  Widget _productPicker() {
    final products = widget.state.products.where((p) => p.active).toList();
    if (products.isEmpty) {
      return NkCard(
        child: Row(
          children: [
            const Icon(Icons.inventory_2_outlined,
                size: 20, color: NK.muted),
            const SizedBox(width: 10),
            const Expanded(
              child: Text(
                'Ongeza bidhaa kwanza ili post iwe na link ya kununua.',
                style: TextStyle(fontSize: 12, color: NK.muted),
              ),
            ),
          ],
        ),
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SectionLabel('Bidhaa ya post'),
        SizedBox(
          height: 92,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: products.length,
            separatorBuilder: (_, _) => const SizedBox(width: 10),
            itemBuilder: (context, index) {
              final product = products[index];
              final selected = product.id == _productId;
              return GestureDetector(
                onTap: () => setState(() => _productId = product.id),
                child: Container(
                  width: 92,
                  padding: const EdgeInsets.all(6),
                  decoration: BoxDecoration(
                    color: selected ? NK.mint : Colors.white,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(
                      color: selected ? NK.green : NK.line,
                      width: selected ? 1.6 : 1,
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: ClipRRect(
                          borderRadius: BorderRadius.circular(9),
                          child: product.imageUrl == null
                              ? Container(
                                  color: NK.soft,
                                  alignment: Alignment.center,
                                  child: Text(
                                    product.name.isEmpty
                                        ? '?'
                                        : product.name[0].toUpperCase(),
                                    style: const TextStyle(
                                      fontWeight: FontWeight.w800,
                                      color: NK.green,
                                    ),
                                  ),
                                )
                              : Image.network(
                                  product.imageUrl!,
                                  width: double.infinity,
                                  fit: BoxFit.cover,
                                  errorBuilder: (_, _, _) => Container(
                                    color: NK.soft,
                                  ),
                                ),
                        ),
                      ),
                      const SizedBox(height: 5),
                      Text(
                        product.name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.w700,
                          color: NK.ink,
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}

class _SuccessPanel extends StatelessWidget {
  const _SuccessPanel({
    required this.product,
    required this.onShare,
    required this.onNew,
  });

  final Product product;
  final VoidCallback onShare;
  final VoidCallback onNew;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const SizedBox(height: 10),
        Container(
          width: 74,
          height: 74,
          decoration: const BoxDecoration(
            color: NK.lime,
            shape: BoxShape.circle,
          ),
          child: const Icon(Icons.check_rounded, size: 40, color: NK.green),
        ),
        const SizedBox(height: 16),
        const Text(
          'Post imechapishwa!',
          style: TextStyle(
            fontSize: 22,
            fontWeight: FontWeight.w800,
            color: NK.ink,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          '${product.name} sasa inaonekana kwenye feed na ina link ya '
          'kununua.',
          textAlign: TextAlign.center,
          style: const TextStyle(fontSize: 12.5, color: NK.muted, height: 1.4),
        ),
        const SizedBox(height: 20),
        NkButton(
          label: 'Shiriki kwa wateja',
          icon: Icons.share_rounded,
          onPressed: onShare,
        ),
        const SizedBox(height: 10),
        NkButton(
          label: 'Chapisha post nyingine',
          icon: Icons.add_rounded,
          primary: false,
          onPressed: onNew,
        ),
      ],
    );
  }
}
