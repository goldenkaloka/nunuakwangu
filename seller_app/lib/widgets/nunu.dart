import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';
import 'package:flutter_svg/flutter_svg.dart';

class Nunu extends StatefulWidget {
  const Nunu({super.key, this.width = 120, this.animated = true});

  final double width;
  final bool animated;

  @override
  State<Nunu> createState() => _NunuState();
}

class _NunuState extends State<Nunu> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 3600),
  );

  @override
  void initState() {
    super.initState();
    _controller.repeat(reverse: true);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final still = !widget.animated || MediaQuery.of(context).disableAnimations;
    final image = SvgPicture.asset(
      'assets/images/nunu.svg',
      width: widget.width,
      excludeFromSemantics: true,
    );
    if (still) return image;
    return AnimatedBuilder(
      animation: _controller,
      builder: (context, child) {
        final t = _controller.value;
        return Transform.translate(
          offset: Offset(0, -5 + 10 * t),
          child: Transform.rotate(
            angle: (-0.02 + 0.04 * t) * math.pi / 8,
            child: child,
          ),
        );
      },
      child: image,
    );
  }
}
