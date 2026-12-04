import 'package:material_ui/material_ui.dart';

import '../data/seller_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/nk_button.dart';
import '../widgets/responsive.dart';
import '../widgets/sheets.dart';

class MoneyScreen extends StatelessWidget {
  const MoneyScreen({super.key, required this.state});

  final SellerState state;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: state,
      builder: (context, _) {
        return RefreshIndicator(
          color: NK.green,
          onRefresh: state.load,
          child: NkContent(
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: NkResponsive.pagePadding(context),
              children: [
                const ScreenHeader(eyebrow: 'Pesa', title: 'Pesa'),
                NkTwoPane(
                  first: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _BalanceCard(state: state),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: _MiniStat(
                              label: 'INATUNZWA',
                              value: tzs(state.protectedTotal),
                              note: state.heldCount > 0
                                  ? 'Oda ${state.heldCount}'
                                  : 'Hakuna',
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: _MiniStat(
                              label: 'ILIYOTOLEWA',
                              value: tzs(state.totalWithdrawn),
                              note: 'Jumla',
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      NkButton(
                        label: state.canWithdraw
                            ? 'Toa pesa kwenda '
                                '${state.lipaType.isEmpty ? 'M-Pesa' : state.lipaType}'
                            : 'Angalia salio',
                        icon: Icons.download_rounded,
                        onPressed: () => showWithdrawSheet(context, state),
                      ),
                      const SizedBox(height: 6),
                      const Text(
                        'Pesa ya oda iliyolindwa inatunzwa kwa muda hadi '
                        'mteja athibitishe kupokea bidhaa.',
                        style: TextStyle(
                          fontSize: 10.5,
                          color: NK.muted,
                          height: 1.5,
                        ),
                      ),
                    ],
                  ),
                  second: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const SectionLabel('Historia'),
                      if (state.payouts.isEmpty)
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 22),
                          child: Center(
                            child: Text(
                              'Hakuna utoaji wa pesa bado.',
                              style: TextStyle(
                                fontSize: 11.5,
                                color: NK.muted,
                              ),
                            ),
                          ),
                        )
                      else
                        for (final payout in state.payouts) ...[
                          _PayoutRow(payout: payout),
                          const SizedBox(height: 8),
                        ],
                    ],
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

class _BalanceCard extends StatelessWidget {
  const _BalanceCard({required this.state});

  final SellerState state;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(16, 15, 16, 14),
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
          Text('SALIO LAKO', style: NK.label(color: const Color(0xFFB9E6A0))),
          const SizedBox(height: 6),
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              tzs(state.walletPending),
              style: const TextStyle(
                fontSize: 29,
                fontWeight: FontWeight.w800,
                color: NK.cream,
                letterSpacing: -1,
              ),
            ),
          ),
          const SizedBox(height: 3),
          Text(
            state.canWithdraw
                ? 'Tayari kuhamishwa kwenda namba yako ya malipo.'
                : 'Pesa mpya zinaonekana hapa oda zikikamilika.',
            style: const TextStyle(fontSize: 11, color: Color(0xFFCFE3D8)),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              const Icon(
                Icons.shield_outlined,
                size: 15,
                color: Color(0xFFCFF3A8),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  state.heldCount > 0
                      ? '${tzs(state.protectedTotal)} inatunzwa kwa muda '
                            'kwenye oda ${state.heldCount}.'
                      : 'Hakuna malipo yanayotunzwa kwa sasa.',
                  style: const TextStyle(
                    fontSize: 10.5,
                    color: Color(0xFFCFF3A8),
                    height: 1.4,
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _MiniStat extends StatelessWidget {
  const _MiniStat({
    required this.label,
    required this.value,
    required this.note,
  });

  final String label;
  final String value;
  final String note;

  @override
  Widget build(BuildContext context) {
    return NkCard(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: NK.label(size: 9)),
          const SizedBox(height: 5),
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              value,
              style: const TextStyle(
                fontSize: 15.5,
                fontWeight: FontWeight.w800,
                letterSpacing: -0.3,
              ),
            ),
          ),
          const SizedBox(height: 2),
          Text(note, style: const TextStyle(fontSize: 9.5, color: NK.muted)),
        ],
      ),
    );
  }
}

class _PayoutRow extends StatelessWidget {
  const _PayoutRow({required this.payout});

  final Payout payout;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 11),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(13),
        border: Border.all(color: NK.line),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  tzs(payout.amount),
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  payout.date,
                  style: const TextStyle(fontSize: 10, color: NK.muted),
                ),
              ],
            ),
          ),
          payout.released
              ? const StatusChip(
                  label: 'Imelipwa',
                  background: NK.mint,
                  foreground: NK.green2,
                )
              : const StatusChip(label: 'Inasubiri'),
        ],
      ),
    );
  }
}
