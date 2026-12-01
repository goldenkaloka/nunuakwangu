import 'package:material_ui/material_ui.dart';

import '../theme.dart';

/// Bouncing three-dot loader. Drop-in replacement for the old Nunu mascot.
class NkBouncingDots extends StatefulWidget {
  const NkBouncingDots({super.key, this.color = NK.green, this.size = 10.0});

  final Color color;
  final double size;

  @override
  State<NkBouncingDots> createState() => _NkBouncingDotsState();
}

class _NkBouncingDotsState extends State<NkBouncingDots>
    with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 900),
  )..repeat();

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.of(context).disableAnimations) {
      return _row(List.filled(3, 0.0));
    }
    return AnimatedBuilder(
      animation: _ctrl,
      builder: (context, _) {
        // Each dot is offset by 1/3 of the cycle so they ripple in sequence.
        final offsets = List.generate(3, (i) {
          final phase = (_ctrl.value - i / 3.0) % 1.0;
          // Rise for the first half, fall for the second.
          final t = phase < 0.5 ? phase * 2 : (1.0 - phase) * 2;
          return Curves.easeInOut.transform(t);
        });
        return _row(offsets);
      },
    );
  }

  Widget _row(List<double> offsets) {
    final gap = widget.size * 0.9;
    return SizedBox(
      height: widget.size * 2.4,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          for (var i = 0; i < 3; i++) ...[
            if (i > 0) SizedBox(width: gap),
            Transform.translate(
              offset: Offset(0, -widget.size * 0.9 * offsets[i]),
              child: Container(
                width: widget.size,
                height: widget.size,
                decoration: BoxDecoration(
                  color: widget.color,
                  shape: BoxShape.circle,
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
