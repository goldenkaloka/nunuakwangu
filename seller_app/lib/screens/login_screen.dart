import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import '../data/api_client.dart';
import '../theme.dart';
import '../widgets/nk_button.dart';
import '../widgets/nunu.dart';

InputDecoration nkLoginField(String label, IconData icon) => InputDecoration(
  labelText: label,
  labelStyle: const TextStyle(fontSize: 12, color: NK.muted),
  prefixIcon: Icon(icon, size: 19),
  prefixIconColor: NK.muted,
  filled: true,
  fillColor: Colors.white,
  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
  enabledBorder: OutlineInputBorder(
    borderRadius: BorderRadius.circular(NK.radiusSm),
    borderSide: const BorderSide(color: NK.line),
  ),
  focusedBorder: OutlineInputBorder(
    borderRadius: BorderRadius.circular(NK.radiusSm),
    borderSide: const BorderSide(color: NK.green, width: 1.4),
  ),
);

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.onLoggedIn});

  final ValueChanged<LoginResult> onLoggedIn;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _phone = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  bool _obscure = true;
  String? _error;

  @override
  void dispose() {
    _phone.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_busy) return;
    final phone = _phone.text.trim();
    final password = _password.text;
    if (phone.isEmpty || password.isEmpty) {
      setState(() => _error = 'Weka namba ya simu na nenosiri.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final result = await loginSeller(phone: phone, password: password);
      if (mounted) widget.onLoggedIn(result);
    } on ApiException catch (exception) {
      if (mounted) setState(() => _error = exception.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _openRegister() async {
    final uri = Uri.parse(
      'https://nunuakwangu.mwanachuoshop.com/accounts/register/',
    );
    if (await canLaunchUrl(uri)) {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    }
  }

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 860;

    final form = SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(wide ? 40 : 24, 32, wide ? 40 : 24, 32),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 430),
        child: _formColumn(context),
      ),
    );

    return Scaffold(
      backgroundColor: NK.page,
      body: SafeArea(
        child: wide
            ? Row(
                children: [
                  Expanded(flex: 5, child: _brandPanel(context)),
                  Expanded(flex: 6, child: Center(child: form)),
                ],
              )
            : Center(child: form),
      ),
    );
  }

  Widget _formColumn(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Center(
          child: Text(
            'Karibu tena',
            style: NK.title(size: 27),
            textAlign: TextAlign.center,
          ),
        ),
        const SizedBox(height: 6),
        const Text(
          'Ingia kusimamia duka lako, oda na pesa zako.',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 12, color: NK.muted, height: 1.5),
        ),
        const SizedBox(height: 28),
        TextField(
          controller: _phone,
          keyboardType: TextInputType.phone,
          textInputAction: TextInputAction.next,
          style: const TextStyle(fontSize: 13),
          decoration: nkLoginField('Namba ya simu', Icons.phone_rounded),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _password,
          obscureText: _obscure,
          onSubmitted: (_) => _submit(),
          style: const TextStyle(fontSize: 13),
          decoration: nkLoginField('Nenosiri', Icons.lock_outline_rounded)
              .copyWith(
                suffixIcon: IconButton(
                  onPressed: () => setState(() => _obscure = !_obscure),
                  icon: Icon(
                    _obscure
                        ? Icons.visibility_off_outlined
                        : Icons.visibility_outlined,
                    size: 19,
                    color: NK.muted,
                  ),
                ),
              ),
        ),
        if (_error != null) ...[
          const SizedBox(height: 10),
          Text(
            _error!,
            style: const TextStyle(
              fontSize: 11.5,
              color: Color(0xFF8A3E2F),
            ),
          ),
        ],
        const SizedBox(height: 18),
        NkButton(
          label: 'Ingia',
          iconWidget: _busy
              ? const NkBouncingDots(color: Colors.white, size: 7)
              : null,
          icon: _busy ? null : Icons.login_rounded,
          onPressed: _submit,
        ),
        const SizedBox(height: 20),
        // ── Register prompt ──────────────────────────────────────
        Wrap(
          alignment: WrapAlignment.center,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: 6,
          children: [
            const Text(
              'Huna akaunti bado?',
              style: TextStyle(fontSize: 12, color: NK.muted),
            ),
            GestureDetector(
              onTap: _openRegister,
              child: const Text(
                'Fungua akaunti',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  color: NK.green,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),
        const Text(
          'Una tatizo la kuingia? Wasiliana na msaada@nunuakwangu.com',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 10.5, color: NK.muted, height: 1.5),
        ),
      ],
    );
  }

  Widget _brandPanel(BuildContext context) {
    return Container(
      margin: const EdgeInsets.all(16),
      padding: const EdgeInsets.all(40),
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
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            children: [
              Container(
                width: 46,
                height: 46,
                decoration: BoxDecoration(
                  color: NK.lime,
                  borderRadius: BorderRadius.circular(14),
                ),
                child: const Icon(
                  Icons.shopping_bag_rounded,
                  size: 25,
                  color: NK.green,
                ),
              ),
              const SizedBox(width: 12),
              const Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Nunua',
                    style: TextStyle(
                      fontSize: 17,
                      height: 1,
                      fontWeight: FontWeight.w800,
                      color: NK.cream,
                    ),
                  ),
                  SizedBox(height: 3),
                  Text(
                    'KWANGU',
                    style: TextStyle(
                      fontSize: 11,
                      height: 1,
                      fontWeight: FontWeight.w700,
                      letterSpacing: 2,
                      color: NK.lime,
                    ),
                  ),
                ],
              ),
            ],
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Uza zaidi.',
                style: TextStyle(
                  fontSize: 44,
                  fontWeight: FontWeight.w800,
                  letterSpacing: -1.4,
                  height: 1.02,
                  color: NK.cream,
                ),
              ),
              const Text(
                'Popote ulipo.',
                style: TextStyle(
                  fontSize: 44,
                  fontWeight: FontWeight.w800,
                  letterSpacing: -1.4,
                  height: 1.02,
                  color: NK.lime,
                ),
              ),
              const SizedBox(height: 18),
              Text(
                'Simamia duka lako, chapisha bidhaa kwenye feed, na pata '
                'malipo moja kwa moja kwenye simu yako.',
                style: TextStyle(
                  fontSize: 14,
                  height: 1.6,
                  color: Colors.white.withValues(alpha: 0.78),
                ),
              ),
            ],
          ),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: const [
              _BrandPill(icon: Icons.bolt_rounded, label: 'Mauzo papo hapo'),
              _BrandPill(
                icon: Icons.account_balance_wallet_outlined,
                label: 'Malipo ya simu',
              ),
              _BrandPill(
                icon: Icons.auto_awesome_mosaic_outlined,
                label: 'Studio ya post',
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _BrandPill extends StatelessWidget {
  const _BrandPill({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 9),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: Colors.white.withValues(alpha: 0.16)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 16, color: NK.lime),
          const SizedBox(width: 7),
          Text(
            label,
            style: const TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w700,
              color: NK.cream,
            ),
          ),
        ],
      ),
    );
  }
}
