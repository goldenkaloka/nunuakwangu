import 'package:material_ui/material_ui.dart';

class NK {
  static const green = Color(0xFF073B35);
  static const green2 = Color(0xFF0C4B41);
  static const lime = Color(0xFFB4F078);
  static const limeDeep = Color(0xFF7FB84F);
  static const cream = Color(0xFFF7F7EF);
  static const page = Color(0xFFF1F2E7);
  static const ink = Color(0xFF102F2B);
  static const muted = Color(0xFF687A73);
  static const line = Color(0xFFE4E8DF);
  static const mint = Color(0xFFE7FFC2);
  static const soft = Color(0xFFEDEFE3);
  static const tangerine = Color(0xFFFF9F45);
  static const coral = Color(0xFFFF6B57);
  static const mustard = Color(0xFFF2C14E);
  static const sand = Color(0xFFFCE7CF);
  static const blush = Color(0xFFFBE0DC);

  static const radiusSm = 14.0;
  static const radiusMd = 18.0;
  static const radiusLg = 24.0;

  static TextStyle label({double size = 9.5, Color color = NK.muted}) =>
      TextStyle(
        fontSize: size,
        fontWeight: FontWeight.w800,
        letterSpacing: 1.3,
        color: color,
      );

  static TextStyle title({double size = 28, Color color = NK.ink}) => TextStyle(
    fontSize: size,
    fontWeight: FontWeight.w800,
    letterSpacing: -0.8,
    color: color,
    height: 1.05,
  );

  static ThemeData theme() {
    final base = ThemeData(
      useMaterial3: true,
      fontFamily: 'Barlow',
      scaffoldBackgroundColor: NK.cream,
      colorScheme: ColorScheme.fromSeed(seedColor: NK.green)
          .copyWith(primary: NK.green, secondary: NK.lime, surface: NK.cream),
      splashFactory: NoSplash.splashFactory,
      highlightColor: Colors.transparent,
    );
    return base.copyWith(
      textTheme: base.textTheme.apply(
        bodyColor: NK.ink,
        displayColor: NK.ink,
        fontFamily: 'Barlow',
      ),
      snackBarTheme: const SnackBarThemeData(
        backgroundColor: NK.green,
        contentTextStyle: TextStyle(fontFamily: 'Barlow', color: NK.cream),
        behavior: SnackBarBehavior.floating,
      ),
      bottomSheetTheme: const BottomSheetThemeData(
        backgroundColor: NK.cream,
        surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        dragHandleColor: NK.line,
      ),
    );
  }
}
