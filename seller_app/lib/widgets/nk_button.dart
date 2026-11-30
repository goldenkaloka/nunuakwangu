import 'package:material_ui/material_ui.dart';

import '../theme.dart';

class NkButton extends StatefulWidget {
  const NkButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.iconWidget,
    this.primary = true,
    this.height = 48,
  });

  final String label;
  final VoidCallback onPressed;
  final IconData? icon;
  final Widget? iconWidget;
  final bool primary;
  final double height;

  @override
  State<NkButton> createState() => _NkButtonState();
}

class _NkButtonState extends State<NkButton> {
  bool _down = false;

  @override
  Widget build(BuildContext context) {
    final bg = widget.primary ? NK.lime : NK.cream;
    final bump = widget.primary ? NK.limeDeep : const Color(0xFFD8DCCB);
    final fg = widget.primary ? NK.green : NK.ink;
    return GestureDetector(
      onTapDown: (_) => setState(() => _down = true),
      onTapUp: (_) => setState(() => _down = false),
      onTapCancel: () => setState(() => _down = false),
      onTap: widget.onPressed,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 90),
        curve: Curves.easeOut,
        height: widget.height,
        transform: Matrix4.translationValues(0, _down ? 3 : 0, 0),
        decoration: BoxDecoration(
          color: bg,
          borderRadius: BorderRadius.circular(NK.radiusSm),
          border: widget.primary
              ? null
              : Border.all(color: NK.line, width: 1.2),
          boxShadow: [
            BoxShadow(
              color: bump,
              offset: Offset(0, _down ? 1 : 4),
              blurRadius: 0,
            ),
          ],
        ),
        child: Center(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 8),
            child: FittedBox(
              fit: BoxFit.scaleDown,
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (widget.icon != null || widget.iconWidget != null) ...[
                    widget.iconWidget ??
                        Icon(widget.icon, size: 18, color: fg),
                    const SizedBox(width: 7),
                  ],
                  Text(
                    widget.label,
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w800,
                      color: fg,
                      letterSpacing: 0.1,
                    ),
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

class NkRoundButton extends StatelessWidget {
  const NkRoundButton({
    super.key,
    required this.icon,
    required this.onPressed,
    this.size = 42,
    this.background = NK.lime,
    this.foreground = NK.green,
  });

  final IconData icon;
  final VoidCallback onPressed;
  final double size;
  final Color background;
  final Color foreground;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onPressed,
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          color: background,
          borderRadius: BorderRadius.circular(13),
          border: Border.all(color: NK.line),
        ),
        child: Icon(icon, size: 20, color: foreground),
      ),
    );
  }
}

class NkIconButton extends StatelessWidget {
  const NkIconButton({
    super.key,
    required this.icon,
    required this.onPressed,
    this.badge = false,
  });

  final IconData icon;
  final VoidCallback onPressed;
  final bool badge;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onPressed,
      child: Container(
        width: 40,
        height: 40,
        decoration: BoxDecoration(
          color: Colors.white,
          shape: BoxShape.circle,
          border: Border.all(color: NK.line),
        ),
        child: Stack(
          alignment: Alignment.center,
          children: [
            Icon(icon, size: 19, color: NK.ink),
            if (badge)
              Positioned(
                right: 9,
                top: 9,
                child: Container(
                  width: 7,
                  height: 7,
                  decoration: BoxDecoration(
                    color: NK.coral,
                    shape: BoxShape.circle,
                    border: Border.all(color: Colors.white, width: 1.2),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
