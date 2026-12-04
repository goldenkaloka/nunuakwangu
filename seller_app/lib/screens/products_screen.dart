import 'package:material_ui/material_ui.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../data/seller_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/nk_button.dart';
import '../widgets/responsive.dart';
import '../widgets/sheets.dart';

class ProductsScreen extends StatefulWidget {
  const ProductsScreen({super.key, required this.state});

  final SellerState state;

  @override
  State<ProductsScreen> createState() => _ProductsScreenState();
}

class _ProductsScreenState extends State<ProductsScreen> {
  final _search = TextEditingController();

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.state,
      builder: (context, _) {
        final query = _search.text.trim().toLowerCase();
        final products = widget.state.products
            .where((p) => p.name.toLowerCase().contains(query))
            .toList();
        final hidden = widget.state.products.where((p) => !p.active).length;

        return RefreshIndicator(
          color: NK.green,
          onRefresh: widget.state.load,
          child: NkContent(
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: NkResponsive.pagePadding(context),
              children: [
                ScreenHeader(
                  eyebrow: 'Bidhaa',
                  title: 'Bidhaa zako',
                  trailing: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      NkRoundButton(
                        icon: Icons.campaign_outlined,
                        onPressed: () =>
                            showBannersSheet(context, widget.state),
                      ),
                      const SizedBox(width: 8),
                      NkRoundButton(
                        icon: Icons.add_rounded,
                        onPressed: () =>
                            showProductSheet(context, widget.state),
                      ),
                    ],
                  ),
                ),
                TextField(
                  controller: _search,
                  onChanged: (_) => setState(() {}),
                  style: const TextStyle(fontSize: 12.5),
                  decoration: InputDecoration(
                    hintText: 'Tafuta bidhaa...',
                    hintStyle:
                        const TextStyle(fontSize: 12.5, color: NK.muted),
                    prefixIcon: const Icon(Icons.search_rounded, size: 19),
                    prefixIconColor: NK.muted,
                    filled: true,
                    fillColor: Colors.white,
                    contentPadding: const EdgeInsets.symmetric(vertical: 13),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(NK.radiusSm),
                      borderSide: const BorderSide(color: NK.line),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(NK.radiusSm),
                      borderSide:
                          const BorderSide(color: NK.green, width: 1.4),
                    ),
                  ),
                ),
                const SizedBox(height: 4),
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton.icon(
                    onPressed: () =>
                        showCategoriesSheet(context, widget.state),
                    icon: const Icon(
                      Icons.sell_outlined,
                      size: 16,
                      color: NK.green2,
                    ),
                    label: Text(
                      'Kategoria (${widget.state.categories.length})',
                      style: const TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.w700,
                        color: NK.green2,
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 4),
                if (products.isEmpty)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 40),
                    child: Center(
                      child: Text(
                        'Hakuna bidhaa inayolingana.',
                        style: TextStyle(fontSize: 12, color: NK.muted),
                      ),
                    ),
                  )
                else
                  GridView.builder(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    itemCount: products.length,
                    gridDelegate:
                        const SliverGridDelegateWithMaxCrossAxisExtent(
                      maxCrossAxisExtent: 210,
                      mainAxisSpacing: 10,
                      crossAxisSpacing: 10,
                      childAspectRatio: 0.84,
                    ),
                    itemBuilder: (context, index) => _ProductCard(
                      product: products[index],
                      onTap: () => showProductDetailSheet(
                        context,
                        widget.state,
                        products[index],
                      ),
                    ),
                  ),
                const SizedBox(height: 12),
                Center(
                  child: Text(
                    '${widget.state.products.length} bidhaa · '
                    '$hidden zimezimwa',
                    style:
                        const TextStyle(fontSize: 10.5, color: NK.muted),
                  ),
                ),
                const SizedBox(height: 4),
                const Center(
                  child: Text(
                    'Gusa bidhaa kuona maelezo, kuhariri au kushiriki.',
                    style: TextStyle(fontSize: 10.5, color: NK.muted),
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

class _ProductCard extends StatelessWidget {
  const _ProductCard({required this.product, required this.onTap});

  final Product product;
  final VoidCallback onTap;

  static const _tints = {
    'art_dress': NK.sand,
    'art_shirt': NK.blush,
    'art_kanga': Color(0xFFE8F9D2),
    'art_sandal': NK.soft,
  };

  @override
  Widget build(BuildContext context) {
    final soldOut = product.stock == 0;
    return GestureDetector(
      onTap: onTap,
      behavior: HitTestBehavior.opaque,
      child: Container(
        clipBehavior: Clip.antiAlias,
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: NK.line),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              height: 92,
              width: double.infinity,
              color: _tints[product.art] ?? NK.soft,
              child: Stack(
                children: [
                  Center(
                    child: product.imageUrl == null
                        ? SvgPicture.asset(
                            'assets/images/${product.art}.svg',
                            height: 52,
                          )
                        : Image.network(
                            product.imageUrl!,
                            fit: BoxFit.cover,
                            width: double.infinity,
                            height: double.infinity,
                            errorBuilder: (_, _, _) => SvgPicture.asset(
                              'assets/images/${product.art}.svg',
                              height: 52,
                            ),
                          ),
                  ),
                  if (!product.active)
                    Positioned(
                      top: 8,
                      right: 8,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: NK.soft,
                          borderRadius: BorderRadius.circular(999),
                          border: Border.all(color: NK.line),
                        ),
                        child: const Text(
                          'Imefichwa',
                          style: TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: NK.muted,
                          ),
                        ),
                      ),
                    )
                  else if (product.hasDiscount)
                    Positioned(
                      top: 8,
                      right: 8,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: NK.lime,
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Text(
                          '-${product.discountPercent}%',
                          style: const TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: NK.green,
                          ),
                        ),
                      ),
                    ),
                  if (soldOut)
                    Positioned(
                      bottom: 8,
                      left: 8,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: NK.blush,
                          borderRadius: BorderRadius.circular(999),
                          border: Border.all(color: const Color(0xFFEFC8BC)),
                        ),
                        child: const Text(
                          'Imeisha',
                          style: TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: Color(0xFF8A3E2F),
                          ),
                        ),
                      ),
                    ),
                  Positioned(
                    bottom: 8,
                    right: 8,
                    child: Container(
                      width: 28,
                      height: 28,
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.94),
                        shape: BoxShape.circle,
                        border: Border.all(color: NK.line),
                      ),
                      child: const Icon(
                        Icons.chevron_right_rounded,
                        size: 17,
                        color: NK.green,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(10, 8, 10, 10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    product.name,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 1),
                  Text(
                    product.category == null
                        ? (soldOut ? 'Hakuna' : 'Zilizopo ${product.stock}')
                        : '${product.category} · '
                              '${soldOut ? 'Hakuna' : '${product.stock} zilizopo'}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 9.5, color: NK.muted),
                  ),
                  const SizedBox(height: 3),
                  if (product.hasDiscount)
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Flexible(
                          child: FittedBox(
                            fit: BoxFit.scaleDown,
                            alignment: Alignment.centerLeft,
                            child: Text(
                              tzs(product.finalPrice),
                              style: const TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.w800,
                                letterSpacing: -0.2,
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(width: 5),
                        Flexible(
                          child: Text(
                            tzs(product.price),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 9,
                              color: NK.muted,
                              decoration: TextDecoration.lineThrough,
                            ),
                          ),
                        ),
                      ],
                    )
                  else
                    Text(
                      tzs(product.price),
                      style: const TextStyle(
                        fontSize: 13.5,
                        fontWeight: FontWeight.w800,
                        letterSpacing: -0.2,
                      ),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
