import 'package:material_ui/material_ui.dart';

import '../data/seller_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/nk_button.dart';
import '../widgets/order_card.dart';
import '../widgets/responsive.dart';
import '../widgets/share_sheet.dart';
import '../widgets/sheets.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key, required this.state});

  final SellerState state;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: state,
      builder: (context, _) {
        final remaining = state.goalTarget - state.goalDone;

        final actions = Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: NkButton(
                    label: 'Ongeza bidhaa',
                    icon: Icons.add_rounded,
                    onPressed: () => showProductSheet(context, state),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: NkButton(
                    label: 'Shiriki link',
                    icon: Icons.share_rounded,
                    primary: false,
                    onPressed: () => showShopShareSheet(context, state),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            NkButton(
              label: state.banners.isEmpty
                  ? 'Weka tangazo (Bango)'
                  : 'Matangazo ya duka (${state.banners.length})',
              icon: Icons.campaign_outlined,
              primary: false,
              height: 42,
              onPressed: () => showBannersSheet(context, state),
            ),
          ],
        );

        final recentOrders = Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SectionLabel('Oda za karibuni'),
            if (state.orders.where((o) => o.open).isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 22),
                child: Center(
                  child: Text(
                    'Oda mpya zitaonekana hapa.',
                    style: TextStyle(fontSize: 12, color: NK.muted),
                  ),
                ),
              )
            else
              for (final order
                  in state.orders.where((o) => o.open).take(2)) ...[
                OrderCard(
                  order: order,
                  compact: true,
                  onTap: () => showOrderSheet(context, state, order),
                  onContact: () => showContactSheet(context, order),
                ),
                const SizedBox(height: 9),
              ],
          ],
        );

        return RefreshIndicator(
          color: NK.green,
          onRefresh: state.load,
          child: NkContent(
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: NkResponsive.pagePadding(context),
              children: [
                ScreenHeader(
                  eyebrow: todayEyebrow(DateTime.now()),
                  title: 'Habari, ${state.sellerFirstName}',
                ),
                LayoutBuilder(
                  builder: (context, constraints) {
                    final analytics = _AnalyticsBanner(state: state);
                    final goal = _GoalCard(state: state, remaining: remaining);

                    if (constraints.maxWidth <
                        NkResponsive.twoPaneBreakpoint) {
                      return Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          analytics,
                          const SizedBox(height: 12),
                          goal,
                          const SizedBox(height: 12),
                          actions,
                          const SizedBox(height: 12),
                          recentOrders,
                        ],
                      );
                    }

                    return Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          flex: 3,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              analytics,
                              const SizedBox(height: 12),
                              goal,
                            ],
                          ),
                        ),
                        const SizedBox(width: 20),
                        Expanded(
                          flex: 2,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              actions,
                              const SizedBox(height: 8),
                              recentOrders,
                            ],
                          ),
                        ),
                      ],
                    );
                  },
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

class _AnalyticsBanner extends StatelessWidget {
  const _AnalyticsBanner({required this.state});

  final SellerState state;

  @override
  Widget build(BuildContext context) {
    final hasTrend = state.salesTrend.length == 7;
    final trend = hasTrend ? state.salesTrend : List<int>.filled(7, 0);
    final peak = trend.fold<int>(0, (max, value) => value > max ? value : max);
    final today = DateTime.now();
    final days = [
      for (var offset = 6; offset >= 0; offset--)
        today.subtract(Duration(days: offset)),
    ];

    return Container(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [NK.green, NK.green2],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(NK.radiusLg),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(
                'MUHTASARI WA LEO',
                style: NK.label(size: 9, color: const Color(0xFFB9E6A0)),
              ),
              const Spacer(),
              if (state.newOrderCount > 0)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 9,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: NK.lime,
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    'Oda ${state.newOrderCount} mpya',
                    style: const TextStyle(
                      fontSize: 9.5,
                      fontWeight: FontWeight.w800,
                      color: NK.green,
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 10),
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    FittedBox(
                      fit: BoxFit.scaleDown,
                      alignment: Alignment.centerLeft,
                      child: Text(
                        tzs(state.salesToday),
                        style: const TextStyle(
                          fontSize: 27,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.8,
                          color: Colors.white,
                          height: 1,
                        ),
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Mauzo leo',
                      style: TextStyle(
                        fontSize: 10.5,
                        color: Colors.white.withValues(alpha: 0.65),
                      ),
                    ),
                  ],
                ),
              ),
              if (hasTrend) ...[
                const SizedBox(width: 14),
                SizedBox(
                  width: 128,
                  height: 46,
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      for (var i = 0; i < 7; i++) ...[
                        if (i > 0) const SizedBox(width: 4),
                        Expanded(
                          child: _TrendBar(
                            value: trend[i],
                            max: peak,
                            active: i == 6,
                            day: days[i].day,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ],
          ),
          const SizedBox(height: 12),
          Container(height: 1, color: Colors.white.withValues(alpha: 0.12)),
          const SizedBox(height: 10),
          Row(
            children: [
              _BannerMetric(
                label: 'ODA MPYA',
                value: '${state.newOrderCount}',
              ),
              _BannerMetric(label: 'ZIARA', value: numFmt(state.viewsCount)),
              _BannerMetric(label: 'ODA ZOTE', value: '${state.totalOrders}'),
            ],
          ),
        ],
      ),
    );
  }
}

class _TrendBar extends StatelessWidget {
  const _TrendBar({
    required this.value,
    required this.max,
    required this.active,
    required this.day,
  });

  final int value;
  final int max;
  final bool active;
  final int day;

  @override
  Widget build(BuildContext context) {
    final factor = max == 0 ? 0.1 : (0.12 + 0.88 * value / max);
    return Column(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
        Expanded(
          child: Align(
            alignment: Alignment.bottomCenter,
            child: FractionallySizedBox(
              heightFactor: factor,
              widthFactor: 1,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: active
                      ? NK.lime
                      : Colors.white.withValues(alpha: 0.22),
                  borderRadius: BorderRadius.circular(3),
                ),
              ),
            ),
          ),
        ),
        const SizedBox(height: 3),
        Text(
          '$day',
          style: TextStyle(
            fontSize: 7.5,
            fontWeight: FontWeight.w700,
            color: active ? NK.lime : Colors.white.withValues(alpha: 0.45),
          ),
        ),
      ],
    );
  }
}

class _BannerMetric extends StatelessWidget {
  const _BannerMetric({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Padding(
        padding: const EdgeInsets.only(right: 8),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              label,
              style: TextStyle(
                fontSize: 8,
                fontWeight: FontWeight.w800,
                letterSpacing: 1,
                color: Colors.white.withValues(alpha: 0.5),
              ),
            ),
            const SizedBox(height: 3),
            FittedBox(
              fit: BoxFit.scaleDown,
              alignment: Alignment.centerLeft,
              child: Text(
                value,
                style: const TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w800,
                  letterSpacing: -0.3,
                  color: Colors.white,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _GoalCard extends StatelessWidget {
  const _GoalCard({required this.state, required this.remaining});

  final SellerState state;
  final int remaining;

  @override
  Widget build(BuildContext context) {
    final ratio = (state.goalDone / state.goalTarget).clamp(0.0, 1.0);
    return NkCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Text(
                'Lengo la leo',
                style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w800),
              ),
              const Spacer(),
              const Icon(
                Icons.local_fire_department_rounded,
                size: 17,
                color: NK.tangerine,
              ),
              const SizedBox(width: 4),
              Text(
                'Siku ${state.streakDays}',
                style: const TextStyle(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w800,
                  color: NK.tangerine,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: ratio),
            duration: const Duration(milliseconds: 900),
            curve: Curves.easeOutCubic,
            builder: (context, value, _) {
              return LayoutBuilder(
                builder: (context, constraints) {
                  final width = constraints.maxWidth * value;
                  return Stack(
                    clipBehavior: Clip.none,
                    children: [
                      Container(
                        height: 10,
                        decoration: BoxDecoration(
                          color: NK.soft,
                          borderRadius: BorderRadius.circular(999),
                        ),
                      ),
                      Container(
                        height: 10,
                        width: width,
                        decoration: BoxDecoration(
                          color: NK.lime,
                          borderRadius: BorderRadius.circular(999),
                        ),
                      ),
                      if (width > 4)
                        Positioned(
                          left: width - 5,
                          top: -1,
                          child: Container(
                            width: 12,
                            height: 12,
                            decoration: BoxDecoration(
                              color: Colors.white,
                              shape: BoxShape.circle,
                              border: Border.all(color: NK.limeDeep, width: 3),
                            ),
                          ),
                        ),
                    ],
                  );
                },
              );
            },
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: Text(
                  'Oda ${state.goalDone} kati ya ${state.goalTarget}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 11, color: NK.muted),
                ),
              ),
              const SizedBox(width: 10),
              Text(
                'Umebakiza $remaining',
                style: const TextStyle(fontSize: 11, color: NK.muted),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

