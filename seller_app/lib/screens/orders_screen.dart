import 'package:material_ui/material_ui.dart';

import '../data/api_client.dart';
import '../data/seller_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/order_card.dart';
import '../widgets/responsive.dart';
import '../widgets/sheets.dart';

class OrdersScreen extends StatefulWidget {
  const OrdersScreen({super.key, required this.state});

  final SellerState state;

  @override
  State<OrdersScreen> createState() => _OrdersScreenState();
}

class _OrdersScreenState extends State<OrdersScreen> {
  int _tab = 0;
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
        final orders = switch (_tab) {
          0 =>
            widget.state.orders
                .where((o) => o.status == OrderStatus.mpya)
                .toList(),
          1 =>
            widget.state.orders
                .where((o) => o.status == OrderStatus.imelipwa)
                .toList(),
          2 =>
            widget.state.orders
                .where((o) => o.status == OrderStatus.imewasilishwa)
                .toList(),
          _ =>
            widget.state.orders
                .where((o) => o.status == OrderStatus.imeghairiwa)
                .toList(),
        }
            .where(
              (o) =>
                  query.isEmpty ||
                  o.buyer.toLowerCase().contains(query) ||
                  o.code.toLowerCase().contains(query) ||
                  o.phone.toLowerCase().contains(query),
            )
            .toList();

        return RefreshIndicator(
          color: NK.green,
          onRefresh: widget.state.load,
          child: NkContent(
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: NkResponsive.pagePadding(context),
              children: [
                const ScreenHeader(eyebrow: 'Oda', title: 'Oda'),
                TextField(
                  controller: _search,
                  onChanged: (_) => setState(() {}),
                  style: const TextStyle(fontSize: 12.5),
                  decoration: InputDecoration(
                    hintText: 'Tafuta mteja, simu au namba ya oda...',
                    hintStyle:
                        const TextStyle(fontSize: 12.5, color: NK.muted),
                    prefixIcon: const Icon(Icons.search_rounded, size: 19),
                    prefixIconColor: NK.muted,
                    filled: true,
                    fillColor: Colors.white,
                    contentPadding: const EdgeInsets.symmetric(vertical: 12),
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
                const SizedBox(height: 12),
                _Tabs(
                  index: _tab,
                  newCount: widget.state.newOrderCount,
                  paidCount: widget.state.paidOrderCount,
                  doneCount: widget.state.deliveredCount,
                  cancelledCount: widget.state.cancelledCount,
                  onChanged: (value) => setState(() => _tab = value),
                ),
                const SizedBox(height: 12),
                if (orders.isEmpty)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 36),
                    child: Center(
                      child: Text(
                        'Hakuna oda hapa bado.',
                        style: TextStyle(fontSize: 12, color: NK.muted),
                      ),
                    ),
                  )
                else
                  LayoutBuilder(
                    builder: (context, constraints) {
                      final twoColumns = constraints.maxWidth >= 760;
                      final width = twoColumns
                          ? (constraints.maxWidth - 10) / 2
                          : constraints.maxWidth;
                      return Wrap(
                        spacing: 10,
                        runSpacing: 10,
                        children: [
                          for (final order in orders)
                            SizedBox(
                              width: width,
                              child: OrderCard(
                                order: order,
                                onDeliver: () async {
                                  try {
                                    await widget.state.markDelivered(order);
                                    if (context.mounted) {
                                      showNote(
                                        context,
                                        'Oda imewekwa kama imewasilishwa.',
                                      );
                                    }
                                  } on ApiException catch (exception) {
                                    if (context.mounted) {
                                      showNote(context, exception.message);
                                    }
                                  }
                                },
                                onView: () => showOrderSheet(
                                  context,
                                  widget.state,
                                  order,
                                ),
                                onContact: () =>
                                    showContactSheet(context, order),
                                onTap: () => showOrderSheet(
                                  context,
                                  widget.state,
                                  order,
                                ),
                              ),
                            ),
                        ],
                      );
                    },
                  ),
                if (orders.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 10),
                    child: Text(
                      'Oda zilizorudishwa pesa hazionyeshwi hapa. '
                      'Oda zilizoghairiwa ziko kwenye kichupo chao.',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 10.5,
                        color: NK.muted,
                        height: 1.5,
                      ),
                    ),
                  ),
                ],
              ],
            ),
          ),
        );
      },
    );
  }
}

class _Tabs extends StatelessWidget {
  const _Tabs({
    required this.index,
    required this.newCount,
    required this.paidCount,
    required this.doneCount,
    required this.cancelledCount,
    required this.onChanged,
  });

  final int index;
  final int newCount;
  final int paidCount;
  final int doneCount;
  final int cancelledCount;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    final tabs = [
      ('Mpya', newCount),
      ('Wamelipa', paidCount),
      ('Wamepokea', doneCount),
      ('Imeghairiwa', cancelledCount),
    ];
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: NK.soft,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Row(
        children: [
          for (var i = 0; i < tabs.length; i++)
            Expanded(
              child: GestureDetector(
                behavior: HitTestBehavior.opaque,
                onTap: () => onChanged(i),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 200),
                  curve: Curves.easeOut,
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  decoration: BoxDecoration(
                    color: i == index ? Colors.white : Colors.transparent,
                    borderRadius: BorderRadius.circular(12),
                    boxShadow: i == index
                        ? [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.06),
                              blurRadius: 8,
                              offset: const Offset(0, 2),
                            ),
                          ]
                        : null,
                  ),
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    child: Text(
                      '${tabs[i].$1} ${tabs[i].$2}',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w800,
                        color: i == index ? NK.ink : NK.muted,
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
