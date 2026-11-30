import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nunua_seller/data/seller_state.dart';
import 'package:nunua_seller/screens/shell.dart';
import 'package:nunua_seller/theme.dart';

void main() {
  Future<void> switchTab(WidgetTester tester, String key) async {
    await tester.tap(find.byKey(Key(key)));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 320));
    await tester.pump();
  }

  testWidgets('tabs switch to every screen with real content', (tester) async {
    tester.view.physicalSize = const Size(360, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(
        theme: NK.theme(),
        home: SellerShell(state: SellerState.demo(), onLogout: () {}),
      ),
    );
    await tester.pump(const Duration(milliseconds: 400));

    expect(find.text('Habari, Juma'), findsOneWidget);
    expect(find.text('MUHTASARI WA LEO'), findsOneWidget);
    expect(find.text('Mauzo leo'), findsOneWidget);
    expect(find.text('TZS 84,000'), findsOneWidget);
    expect(find.text('Oda 2 mpya'), findsOneWidget);

    await switchTab(tester, 'nav-orders');
    expect(find.text('Mpya 2'), findsOneWidget);
    expect(find.text('Wamelipa 2'), findsOneWidget);
    expect(find.text('Wamepokea 1'), findsOneWidget);
    expect(find.text('Amina Mwinyi'), findsOneWidget);

    await switchTab(tester, 'nav-money');
    expect(find.text('SALIO LAKO'), findsOneWidget);
    expect(find.text('HISTORIA'), findsOneWidget);

    await switchTab(tester, 'nav-products');
    expect(find.text('Bidhaa zako'), findsOneWidget);
    expect(find.text('Kitenge Dress'), findsOneWidget);

    await switchTab(tester, 'nav-more');
    expect(find.text('Shiriki link kwa WhatsApp'), findsOneWidget);
    expect(find.text('Miondoko'), findsOneWidget);
    expect(find.text('Mipangilio ya duka'), findsWidgets);
  });

  testWidgets('order and product sheets open with real data', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: NK.theme(),
        home: SellerShell(state: SellerState.demo(), onLogout: () {}),
      ),
    );
    await tester.pump(const Duration(milliseconds: 400));

    await switchTab(tester, 'nav-orders');

    await tester.tap(find.text('Amina Mwinyi'));
    await tester.pumpAndSettle();
    expect(find.text('Oda NK-4821'), findsOneWidget);
    expect(find.text('Nimelipwa'), findsOneWidget);
    expect(find.text('Ghairi oda'), findsOneWidget);
    Navigator.of(tester.element(find.text('Oda NK-4821'))).pop();
    await tester.pumpAndSettle();

    await switchTab(tester, 'nav-products');

    await tester.tap(find.text('Kitenge Dress'));
    await tester.pumpAndSettle();
    expect(find.text('Hariri bidhaa'), findsOneWidget);
    expect(find.text('Shiriki bidhaa'), findsOneWidget);
    await tester.tap(find.text('Hariri bidhaa'));
    await tester.pumpAndSettle();
    expect(find.text('Futa bidhaa'), findsOneWidget);
    Navigator.of(tester.element(find.text('Futa bidhaa'))).pop();
    await tester.pumpAndSettle();
  });

  testWidgets('product share sheet exposes link kit', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: NK.theme(),
        home: SellerShell(state: SellerState.demo(), onLogout: () {}),
      ),
    );
    await tester.pump(const Duration(milliseconds: 400));

    await switchTab(tester, 'nav-products');
    await tester.tap(find.text('Kitenge Dress'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Shiriki bidhaa'));
    await tester.pumpAndSettle();

    expect(find.text('Shiriki bidhaa'), findsOneWidget);
    expect(find.text('LINK YA BIDHAA'), findsOneWidget);
    expect(find.text('https://nunuakwangu.com/l/NK1/'), findsOneWidget);
    expect(find.byKey(const Key('share-wa')), findsOneWidget);
    expect(find.byKey(const Key('share-status')), findsOneWidget);
    expect(find.byKey(const Key('share-instagram')), findsOneWidget);
    expect(find.byKey(const Key('share-tiktok')), findsOneWidget);
    expect(find.text('Copy caption ya bidhaa'), findsOneWidget);
  });

  testWidgets('categories, banners and appearance settings are reachable', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: NK.theme(),
        home: SellerShell(state: SellerState.demo(), onLogout: () {}),
      ),
    );
    await tester.pump(const Duration(milliseconds: 400));

    await switchTab(tester, 'nav-products');
    await tester.tap(find.text('Kategoria (2)'));
    await tester.pumpAndSettle();
    expect(find.text('Kategoria mpya'), findsOneWidget);
    expect(find.text('Ongeza kategoria'), findsOneWidget);
    Navigator.of(tester.element(find.text('Kategoria mpya'))).pop();
    await tester.pumpAndSettle();

    await switchTab(tester, 'nav-more');
    expect(find.text('Matangazo ya duka'), findsOneWidget);
    expect(find.text('Changia Nunua Kwangu'), findsOneWidget);

    await tester.tap(find.text('Matangazo ya duka'));
    await tester.pumpAndSettle();
    expect(find.text('BANGO JIPYA'), findsOneWidget);
    expect(find.text('Chagua picha ya bango'), findsOneWidget);
    Navigator.of(tester.element(find.text('BANGO JIPYA'))).pop();
    await tester.pumpAndSettle();

    await tester.tap(find.text('Mipangilio ya duka').first);
    await tester.pumpAndSettle();
    expect(find.text('MUONEKANO WA DUKA'), findsOneWidget);
    expect(find.text('Classic'), findsOneWidget);
    expect(find.text('Brand'), findsOneWidget);
  });
}
