import 'package:material_ui/material_ui.dart';

import '../data/seller_state.dart';
import '../theme.dart';
import 'home_screen.dart';
import 'money_screen.dart';
import 'more_screen.dart';
import 'orders_screen.dart';
import 'products_screen.dart';

class SellerShell extends StatefulWidget {
  const SellerShell({super.key, required this.state, required this.onLogout});

  final SellerState state;
  final VoidCallback onLogout;

  @override
  State<SellerShell> createState() => _SellerShellState();
}

class _SellerShellState extends State<SellerShell> {
  int _index = 0;

  static const _items = [
    (Icons.home_rounded, 'Nyumbani', 'nav-home'),
    (Icons.inventory_2_outlined, 'Bidhaa', 'nav-products'),
    (Icons.receipt_long_outlined, 'Oda', 'nav-orders'),
    (Icons.account_balance_wallet_outlined, 'Pesa', 'nav-money'),
    (Icons.grid_view_rounded, 'Zaidi', 'nav-more'),
  ];

  @override
  Widget build(BuildContext context) {
    final screens = [
      HomeScreen(state: widget.state),
      ProductsScreen(state: widget.state),
      OrdersScreen(state: widget.state),
      MoneyScreen(state: widget.state),
      MoreScreen(state: widget.state, onLogout: widget.onLogout),
    ];

    return Scaffold(
      backgroundColor: NK.page,
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 430),
          child: ColoredBox(
            color: NK.cream,
            child: SafeArea(
              bottom: false,
              child: Column(
                children: [
                  Expanded(
                    child: AnimatedSwitcher(
                      duration: const Duration(milliseconds: 260),
                      switchInCurve: Curves.easeOutCubic,
                      switchOutCurve: Curves.easeInCubic,
                      transitionBuilder: (child, animation) {
                        return FadeTransition(
                          opacity: animation,
                          child: SlideTransition(
                            position: Tween<Offset>(
                              begin: const Offset(0, 0.015),
                              end: Offset.zero,
                            ).animate(animation),
                            child: child,
                          ),
                        );
                      },
                      child: KeyedSubtree(
                        key: ValueKey(_index),
                        child: screens[_index],
                      ),
                    ),
                  ),
                  _BottomNav(
                    index: _index,
                    state: widget.state,
                    onChanged: (value) => setState(() => _index = value),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _BottomNav extends StatelessWidget {
  const _BottomNav({
    required this.index,
    required this.state,
    required this.onChanged,
  });

  final int index;
  final SellerState state;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    final bottomInset = MediaQuery.paddingOf(context).bottom;
    return ListenableBuilder(
      listenable: state,
      builder: (context, _) => Container(
      decoration: BoxDecoration(
        color: NK.cream.withValues(alpha: 0.98),
        border: const Border(top: BorderSide(color: NK.line)),
      ),
      padding: EdgeInsets.fromLTRB(6, 8, 6, 10 + bottomInset),
      child: Row(
        children: [
          for (var i = 0; i < _SellerShellState._items.length; i++)
            Expanded(
              child: GestureDetector(
                key: Key(_SellerShellState._items[i].$3),
                behavior: HitTestBehavior.opaque,
                onTap: () => onChanged(i),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    AnimatedContainer(
                      duration: const Duration(milliseconds: 180),
                      curve: Curves.easeOut,
                      padding: const EdgeInsets.symmetric(
                        horizontal: 11,
                        vertical: 5,
                      ),
                      transform: Matrix4.translationValues(
                        0,
                        i == index ? -2 : 0,
                        0,
                      ),
                      decoration: BoxDecoration(
                        color: i == index ? NK.lime : Colors.transparent,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Stack(
                        clipBehavior: Clip.none,
                        children: [
                          Icon(
                            _SellerShellState._items[i].$1,
                            size: 20,
                            color: i == index
                                ? NK.green
                                : const Color(0xFF7E8C85),
                          ),
                          if (i == 2 && state.newOrderCount > 0)
                            Positioned(
                              right: -8,
                              top: -5,
                              child: Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 4,
                                  vertical: 1,
                                ),
                                decoration: BoxDecoration(
                                  color: const Color(0xFFB33F2A),
                                  borderRadius: BorderRadius.circular(99),
                                ),
                                child: Text(
                                  state.newOrderCount > 9
                                      ? '9+'
                                      : '${state.newOrderCount}',
                                  style: const TextStyle(
                                    fontSize: 8.5,
                                    fontWeight: FontWeight.w800,
                                    color: Colors.white,
                                  ),
                                ),
                              ),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 3),
                    AnimatedDefaultTextStyle(
                      duration: const Duration(milliseconds: 180),
                      style: TextStyle(
                        fontSize: 9.5,
                        fontWeight: FontWeight.w800,
                        color: i == index ? NK.green : const Color(0xFF7E8C85),
                      ),
                      child: Text(_SellerShellState._items[i].$2),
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
}
