import 'package:material_ui/material_ui.dart';

import '../data/seller_state.dart';
import '../theme.dart';
import '../widgets/responsive.dart';
import 'home_screen.dart';
import 'money_screen.dart';
import 'more_screen.dart';
import 'orders_screen.dart';
import 'products_screen.dart';
import 'studio_screen.dart';

class SellerShell extends StatefulWidget {
  const SellerShell({super.key, required this.state, required this.onLogout});

  final SellerState state;
  final VoidCallback onLogout;

  @override
  State<SellerShell> createState() => _SellerShellState();
}

class _SellerShellState extends State<SellerShell> {
  int _index = 0;

  static const ordersIndex = 3;

  static const _items = [
    (Icons.home_rounded, 'Nyumbani', 'nav-home'),
    (Icons.inventory_2_outlined, 'Bidhaa', 'nav-products'),
    (Icons.auto_awesome_mosaic_outlined, 'Studio', 'nav-studio'),
    (Icons.receipt_long_outlined, 'Oda', 'nav-orders'),
    (Icons.account_balance_wallet_outlined, 'Pesa', 'nav-money'),
    (Icons.grid_view_rounded, 'Zaidi', 'nav-more'),
  ];

  void _select(int value) => setState(() => _index = value);

  @override
  Widget build(BuildContext context) {
    final screens = [
      HomeScreen(state: widget.state),
      ProductsScreen(state: widget.state),
      StudioScreen(state: widget.state),
      OrdersScreen(state: widget.state),
      MoneyScreen(state: widget.state),
      MoreScreen(state: widget.state, onLogout: widget.onLogout),
    ];

    final size = NkResponsive.sizeOf(context);
    final wide = size != NkSize.compact;

    final content = AnimatedSwitcher(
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
    );

    if (wide) {
      return Scaffold(
        backgroundColor: NK.page,
        body: Row(
          children: [
            _SideNav(
              index: _index,
              state: widget.state,
              extended: size == NkSize.expanded,
              onChanged: _select,
            ),
            Expanded(
              child: ColoredBox(
                color: NK.cream,
                child: SafeArea(bottom: false, child: content),
              ),
            ),
          ],
        ),
      );
    }

    return Scaffold(
      backgroundColor: NK.page,
      body: ColoredBox(
        color: NK.cream,
        child: SafeArea(
          bottom: false,
          child: Column(
            children: [
              Expanded(child: content),
              _BottomNav(
                index: _index,
                state: widget.state,
                onChanged: _select,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SideNav extends StatelessWidget {
  const _SideNav({
    required this.index,
    required this.state,
    required this.extended,
    required this.onChanged,
  });

  final int index;
  final SellerState state;
  final bool extended;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: extended ? 238 : 84,
      decoration: const BoxDecoration(color: NK.green),
      child: SafeArea(
        right: false,
        child: Column(
          children: [
            Padding(
              padding: EdgeInsets.fromLTRB(
                extended ? 18 : 0,
                extended ? 20 : 16,
                extended ? 18 : 0,
                8,
              ),
              child: Row(
                mainAxisAlignment: extended
                    ? MainAxisAlignment.start
                    : MainAxisAlignment.center,
                children: [
                  Container(
                    width: 40,
                    height: 40,
                    decoration: BoxDecoration(
                      color: NK.lime,
                      borderRadius: BorderRadius.circular(13),
                    ),
                    child: const Icon(
                      Icons.shopping_bag_rounded,
                      size: 22,
                      color: NK.green,
                    ),
                  ),
                  if (extended) ...[
                    const SizedBox(width: 11),
                    const Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Nunua',
                          style: TextStyle(
                            fontSize: 15,
                            height: 1,
                            fontWeight: FontWeight.w800,
                            color: NK.cream,
                          ),
                        ),
                        SizedBox(height: 2),
                        Text(
                          'Kwangu',
                          style: TextStyle(
                            fontSize: 11,
                            height: 1,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.4,
                            color: NK.lime,
                          ),
                        ),
                      ],
                    ),
                  ],
                ],
              ),
            ),
            const SizedBox(height: 6),
            Expanded(
              child: ListView(
                padding: EdgeInsets.symmetric(
                  horizontal: extended ? 12 : 10,
                  vertical: 8,
                ),
                children: [
                  for (var i = 0; i < _SellerShellState._items.length; i++)
                    _SideNavItem(
                      icon: _SellerShellState._items[i].$1,
                      label: _SellerShellState._items[i].$2,
                      selected: i == index,
                      extended: extended,
                      badge: i == _SellerShellState.ordersIndex
                          ? state.newOrderCount
                          : 0,
                      onTap: () => onChanged(i),
                    ),
                ],
              ),
            ),
            if (extended)
              Padding(
                padding: const EdgeInsets.fromLTRB(18, 0, 18, 18),
                child: Row(
                  children: [
                    const Icon(
                      Icons.storefront_outlined,
                      size: 15,
                      color: Color(0xFF9FBDB2),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        state.shopName,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.w600,
                          color: Color(0xFF9FBDB2),
                        ),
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

class _SideNavItem extends StatelessWidget {
  const _SideNavItem({
    required this.icon,
    required this.label,
    required this.selected,
    required this.extended,
    required this.badge,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final bool extended;
  final int badge;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final foreground = selected ? NK.green : const Color(0xFFBFD4CB);

    final content = AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      curve: Curves.easeOut,
      margin: const EdgeInsets.only(bottom: 4),
      padding: EdgeInsets.symmetric(
        horizontal: extended ? 12 : 0,
        vertical: 11,
      ),
      decoration: BoxDecoration(
        color: selected ? NK.lime : Colors.transparent,
        borderRadius: BorderRadius.circular(13),
      ),
      child: Row(
        mainAxisAlignment:
            extended ? MainAxisAlignment.start : MainAxisAlignment.center,
        children: [
          Stack(
            clipBehavior: Clip.none,
            children: [
              Icon(icon, size: 20, color: foreground),
              if (badge > 0)
                Positioned(
                  right: -7,
                  top: -5,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 4,
                      vertical: 1,
                    ),
                    decoration: BoxDecoration(
                      color: NK.coral,
                      borderRadius: BorderRadius.circular(99),
                      border: Border.all(color: NK.green, width: 1.2),
                    ),
                    child: Text(
                      badge > 9 ? '9+' : '$badge',
                      style: const TextStyle(
                        fontSize: 8,
                        fontWeight: FontWeight.w800,
                        color: Colors.white,
                      ),
                    ),
                  ),
                ),
            ],
          ),
          if (extended) ...[
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.w700,
                  color: foreground,
                ),
              ),
            ),
          ],
        ],
      ),
    );

    return Tooltip(
      message: extended ? '' : label,
      waitDuration: const Duration(milliseconds: 400),
      child: InkWell(
        key: Key(_SellerShellState._items.firstWhere((i) => i.$2 == label).$3),
        onTap: onTap,
        borderRadius: BorderRadius.circular(13),
        child: content,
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
                            if (i == _SellerShellState.ordersIndex &&
                                state.newOrderCount > 0)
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
                          color: index == i
                              ? NK.green
                              : const Color(0xFF7E8C85),
                        ),
                        child: FittedBox(
                          fit: BoxFit.scaleDown,
                          child: Text(
                            _SellerShellState._items[i].$2,
                            maxLines: 1,
                          ),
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
}
