import 'package:material_ui/material_ui.dart';

import 'data/api_client.dart';
import 'data/seller_state.dart';
import 'screens/login_screen.dart';
import 'screens/shell.dart';
import 'theme.dart';
import 'widgets/nk_button.dart';
import 'widgets/nunu.dart';

void main() {
  runApp(const NunuaSellerApp());
}

class NunuaSellerApp extends StatelessWidget {
  const NunuaSellerApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Nunua Kwangu Seller',
      debugShowCheckedModeBanner: false,
      theme: NK.theme(),
      home: const AppRoot(),
    );
  }
}

class AppRoot extends StatefulWidget {
  const AppRoot({super.key});

  @override
  State<AppRoot> createState() => _AppRootState();
}

class _AppRootState extends State<AppRoot> {
  SellerState? _state;
  bool _restoring = true;

  @override
  void initState() {
    super.initState();
    _restoreSession();
  }

  Future<void> _restoreSession() async {
    final token = await readSessionToken();
    if (!mounted) return;
    if (token == null || token.isEmpty) {
      setState(() => _restoring = false);
      return;
    }
    final state = SellerState(ApiClient(token: token));
    setState(() {
      _state = state;
      _restoring = false;
    });
    try {
      await state.load();
    } on ApiException catch (exception) {
      if (exception.isUnauthorized) {
        await clearSessionToken();
        await state.logout();
        if (mounted) setState(() => _state = null);
      }
    }
  }

  Future<void> _start(LoginResult result) async {
    await saveSessionToken(result.token);
    final state = SellerState(ApiClient(token: result.token));
    setState(() => _state = state);
    try {
      await state.load();
    } on ApiException catch (exception) {
      if (!mounted) return;
      if (exception.isUnauthorized) {
        await clearSessionToken();
        await state.logout();
        if (mounted) setState(() => _state = null);
      }
    }
  }

  Future<void> _retry() async {
    final state = _state;
    if (state == null) return;
    try {
      await state.load(); 
    } on ApiException catch (exception) {
      if (mounted && exception.isUnauthorized) {
        await clearSessionToken();
        setState(() => _state = null);
      }
    }
  }

  Future<void> _logout() async {
    final state = _state;
    setState(() => _state = null);
    await clearSessionToken();
    await state?.logout();
  }

  @override
  Widget build(BuildContext context) {
    final state = _state;
    if (_restoring) {
      return const _BootScreen(message: 'Inapakia…');
    }
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 260),
      child: state == null
          ? LoginScreen(key: const ValueKey('login'), onLoggedIn: _start)
          : ListenableBuilder(
              key: const ValueKey('shell'),
              listenable: state,
              builder: (context, _) {
                if (state.loading && state.orders.isEmpty) {
                  return const _BootScreen(message: 'Inapakia duka lako…');
                }
                if (state.error != null) {
                  return _BootScreen(
                    message: state.error!,
                    onRetry: _retry,
                    onLogout: _logout,
                  );
                }
                return SellerShell(state: state, onLogout: _logout);
              },
            ),
    );
  }
}

class _BootScreen extends StatelessWidget {
  const _BootScreen({required this.message, this.onRetry, this.onLogout});

  final String message;
  final VoidCallback? onRetry;
  final VoidCallback? onLogout;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: NK.cream,
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 430),
          child: Padding(
            padding: const EdgeInsets.all(28),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const NkBouncingDots(size: 12),
                const SizedBox(height: 20),
                Text(
                  message,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 12.5,
                    color: NK.muted,
                    height: 1.5,
                  ),
                ),
                if (onRetry != null) ...[
                  const SizedBox(height: 18),
                  NkButton(
                    label: 'Jaribu tena',
                    icon: Icons.refresh_rounded,
                    onPressed: onRetry!,
                  ),
                ],
                if (onLogout != null) ...[
                  const SizedBox(height: 10),
                  NkButton(label: 'Toka', primary: false, onPressed: onLogout!),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
