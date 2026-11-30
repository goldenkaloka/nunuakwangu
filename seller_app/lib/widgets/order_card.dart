import 'package:material_ui/material_ui.dart';

import '../data/seller_state.dart';
import '../theme.dart';
import 'common.dart';
import 'nk_button.dart';

const _avatarTints = [NK.mint, NK.blush, NK.sand, NK.soft];

String statusLabel(OrderStatus status) => switch (status) {
  OrderStatus.mpya => 'Mpya',
  OrderStatus.imelipwa => 'Imelipwa',
  OrderStatus.imewasilishwa => 'Imewasilishwa',
  OrderStatus.imeghairiwa => 'Imeghairiwa',
};

StatusChip statusChip(OrderStatus status) {
  return switch (status) {
    OrderStatus.mpya => const StatusChip(label: 'Mpya', background: NK.lime),
    OrderStatus.imelipwa => const StatusChip(
      label: 'Imelipwa',
      background: Color(0xFFEAF3E3),
      foreground: NK.green2,
    ),
    OrderStatus.imewasilishwa => const StatusChip(
      label: 'Imewasilishwa',
      foreground: NK.muted,
    ),
    OrderStatus.imeghairiwa => const StatusChip(
      label: 'Imeghairiwa',
      background: NK.blush,
      foreground: Color(0xFF8A3E2F),
      border: Color(0xFFEFC8BC),
    ),
  };
}

class OrderCard extends StatelessWidget {
  const OrderCard({
    super.key,
    required this.order,
    this.compact = false,
    this.onDeliver,
    this.onView,
    this.onContact,
    this.onTap,
  });

  final SellerOrder order;
  final bool compact;
  final VoidCallback? onDeliver;
  final VoidCallback? onView;
  final VoidCallback? onContact;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      behavior: HitTestBehavior.opaque,
      child: Container(
        padding: EdgeInsets.all(compact ? 11 : 13),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: NK.line),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                CircleAvatar(
                  radius: 18,
                  backgroundColor:
                      _avatarTints[order.tint % _avatarTints.length],
                  child: Text(
                    initialsOf(order.buyer),
                    style: const TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w800,
                      color: NK.green,
                    ),
                  ),
                ),
                const SizedBox(width: 9),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        order.buyer,
                        style: const TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Text(
                        order.timeLabel.isEmpty
                            ? order.code
                            : '${order.code} · ${order.timeLabel}',
                        style: const TextStyle(fontSize: 10, color: NK.muted),
                      ),
                    ],
                  ),
                ),
                statusChip(order.status),
              ],
            ),
            SizedBox(height: compact ? 7 : 9),
            Container(height: 1, color: NK.line.withValues(alpha: 0.7)),
            SizedBox(height: compact ? 7 : 9),
            Row(
              children: [
                Expanded(
                  child: Text(
                    order.items,
                    style: const TextStyle(fontSize: 11.5, color: NK.muted),
                  ),
                ),
                Text(
                  tzs(order.amount),
                  style: const TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ],
            ),
            if (!compact) ...[
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: NkButton(
                      label: switch (order.status) {
                        OrderStatus.imelipwa =>
                          (order.otpRequired || order.protectionHolding)
                              ? 'Weka OTP'
                              : 'Nimewasilisha',
                        OrderStatus.mpya => 'Angalia oda',
                        OrderStatus.imewasilishwa => 'Angalia oda',
                        OrderStatus.imeghairiwa => 'Angalia oda',
                      },
                      height: 38,
                      onPressed: switch (order.status) {
                        OrderStatus.imelipwa =>
                          (order.otpRequired || order.protectionHolding)
                              ? (onView ?? () {})
                              : (onDeliver ?? () {}),
                        OrderStatus.mpya => onView ?? () {},
                        OrderStatus.imewasilishwa => onView ?? () {},
                        OrderStatus.imeghairiwa => onView ?? () {},
                      },
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: NkButton(
                      label: 'Wasiliana',
                      height: 38,
                      primary: false,
                      onPressed: onContact ?? () {},
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}
