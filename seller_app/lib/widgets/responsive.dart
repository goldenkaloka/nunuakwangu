import 'package:material_ui/material_ui.dart';

/// Window-size classes used across the seller app.
///
/// The breakpoints follow Material 3 window size classes closely enough for
/// phones, foldables (folded/unfolded), tablets and desktop windows:
/// - compact  : phones, folded foldables, narrow split-screen
/// - medium   : tablets portrait, unfolded foldables, small windows
/// - expanded : tablets landscape, desktop
enum NkSize { compact, medium, expanded }

class NkResponsive {
  const NkResponsive._();

  static const double mediumBreakpoint = 600;
  static const double expandedBreakpoint = 1000;

  /// Breakpoint for switching a screen from one column to two panes.
  static const double twoPaneBreakpoint = 760;

  static NkSize sizeOf(BuildContext context) =>
      sizeFromWidth(MediaQuery.sizeOf(context).width);

  static NkSize sizeFromWidth(double width) {
    if (width < mediumBreakpoint) return NkSize.compact;
    if (width < expandedBreakpoint) return NkSize.medium;
    return NkSize.expanded;
  }

  static bool isCompact(BuildContext context) =>
      sizeOf(context) == NkSize.compact;

  static bool isExpanded(BuildContext context) =>
      sizeOf(context) == NkSize.expanded;

  static bool isTwoPane(double width) => width >= twoPaneBreakpoint;

  /// Max width of the readable content column. The shell centres the content
  /// inside this, so desktop windows do not stretch forms and cards edge to
  /// edge while tablets still get room for grids.
  static double contentMaxWidth(BuildContext context) {
    return switch (sizeOf(context)) {
      NkSize.compact => 620,
      NkSize.medium => 900,
      NkSize.expanded => 1180,
    };
  }

  static EdgeInsets pagePadding(BuildContext context) {
    return switch (sizeOf(context)) {
      NkSize.compact => const EdgeInsets.fromLTRB(20, 10, 20, 28),
      NkSize.medium => const EdgeInsets.fromLTRB(26, 16, 26, 34),
      NkSize.expanded => const EdgeInsets.fromLTRB(32, 20, 32, 40),
    };
  }

  /// Number of product tiles that fit comfortably in [width].
  static int gridColumns(double width, {double minTile = 168, int max = 6}) {
    final columns = (width / minTile).floor();
    return columns.clamp(1, max);
  }

  /// Constrain bottom sheets so they keep a comfortable reading width on
  /// tablets and desktop instead of stretching across the whole window.
  static BoxConstraints sheetConstraints(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    return BoxConstraints(maxWidth: width < 700 ? width : 620);
  }
}

/// Centres [child] in a readable, responsive column.
class NkContent extends StatelessWidget {
  const NkContent({super.key, required this.child, this.maxWidth});

  final Widget child;
  final double? maxWidth;

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.topCenter,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: maxWidth ?? NkResponsive.contentMaxWidth(context),
        ),
        child: child,
      ),
    );
  }
}

/// Simple two-pane layout: side-by-side on wide windows, stacked otherwise.
class NkTwoPane extends StatelessWidget {
  const NkTwoPane({
    super.key,
    required this.first,
    required this.second,
    this.breakpoint = NkResponsive.twoPaneBreakpoint,
    this.gap = 20,
    this.firstFlex = 1,
    this.secondFlex = 1,
  });

  final Widget first;
  final Widget second;
  final double breakpoint;
  final double gap;
  final int firstFlex;
  final int secondFlex;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        if (constraints.maxWidth < breakpoint) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [first, SizedBox(height: gap), second],
          );
        }
        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(flex: firstFlex, child: first),
            SizedBox(width: gap),
            Expanded(flex: secondFlex, child: second),
          ],
        );
      },
    );
  }
}
