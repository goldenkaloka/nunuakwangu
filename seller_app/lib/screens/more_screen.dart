import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../data/seller_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/nk_button.dart';
import '../widgets/responsive.dart';
import '../widgets/sheets.dart';

class MoreScreen extends StatelessWidget {
  const MoreScreen({super.key, required this.state, this.onLogout});

  final SellerState state;
  final VoidCallback? onLogout;

  Future<void> _shareOnWhatsApp(BuildContext context) async {
    final text = 'Angalia duka langu: ${state.shopUrl}';
    final uri = Uri.parse('https://wa.me/?text=${Uri.encodeComponent(text)}');
    var opened = false;
    try {
      opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      opened = false;
    }
    if (!opened && context.mounted) {
      await Clipboard.setData(ClipboardData(text: text));
      if (context.mounted) {
        showNote(context, 'Link imecopy. Fungua WhatsApp na uipaste.');
      }
    }
  }

  Future<void> _donate(BuildContext context) async {
    const link = 'https://app.malipopay.co.tz/pay/donatenunuakwangu';
    var opened = false;
    try {
      opened = await launchUrl(
        Uri.parse(link),
        mode: LaunchMode.externalApplication,
      );
    } catch (_) {
      opened = false;
    }
    if (!opened && context.mounted) {
      await Clipboard.setData(const ClipboardData(text: link));
      if (context.mounted) {
        showNote(context, 'Link imecopy. Fungua kwenye browser.');
      }
    }
  }

  Future<void> _reportProblem(BuildContext context) async {
    final uri = Uri.parse('https://nunuakwangu.mwanachuoshop.com/ripoti/');
    var opened = false;
    try {
      opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      opened = false;
    }
    if (!opened && context.mounted) {
      await Clipboard.setData(
        const ClipboardData(text: 'msaada@nunuakwangu.com'),
      );
      if (context.mounted) {
        showNote(
          context,
          'Imeshindikana kufungua ukurasa. Barua pepe imecopy.',
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: state,
      builder: (context, _) {
        return NkContent(
          maxWidth: 760,
          child: ListView(
            padding: NkResponsive.pagePadding(context),
            children: [
              const ScreenHeader(eyebrow: 'Zaidi', title: 'Zaidi'),
            NkCard(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      color: NK.green,
                      borderRadius: BorderRadius.circular(13),
                    ),
                    alignment: Alignment.center,
                    clipBehavior: Clip.antiAlias,
                    child: state.shopLogo == null
                        ? Text(
                            initialsOf(state.shopName),
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w800,
                              color: NK.cream,
                            ),
                          )
                        : Image.network(
                            state.shopLogo!,
                            width: 44,
                            height: 44,
                            fit: BoxFit.cover,
                            errorBuilder: (_, _, _) => Text(
                              initialsOf(state.shopName),
                              style: const TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.w800,
                                color: NK.cream,
                              ),
                            ),
                          ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          state.shopName,
                          style: const TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          state.shopActive
                              ? 'Duka limewashwa · ${state.viewsCount} waliotembelea'
                              : 'Duka limezimwa',
                          style: const TextStyle(fontSize: 10, color: NK.muted),
                        ),
                      ],
                    ),
                  ),
                  StatusChip(
                    label: state.shopActive ? 'Live' : 'Imefungwa',
                    background: state.shopActive ? NK.mint : NK.soft,
                    foreground: state.shopActive ? NK.green2 : NK.muted,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),
            Container(
              padding: const EdgeInsets.fromLTRB(13, 4, 4, 4),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: NK.line),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      state.shopUrl,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 11, color: NK.muted),
                    ),
                  ),
                  IconButton(
                    tooltip: 'Fungua duka',
                    onPressed: () async {
                      final uri = Uri.tryParse(state.shopUrl);
                      var opened = false;
                      if (uri != null) {
                        try {
                          opened = await launchUrl(
                            uri,
                            mode: LaunchMode.externalApplication,
                          );
                        } catch (_) {
                          opened = false;
                        }
                      }
                      if (!opened && context.mounted) {
                        await Clipboard.setData(
                          ClipboardData(text: state.shopUrl),
                        );
                        if (context.mounted) {
                          showNote(context, 'Link imecopy. Fungua kwenye browser.');
                        }
                      }
                    },
                    icon: const Icon(Icons.open_in_new_rounded, size: 17),
                    color: NK.green2,
                  ),
                  IconButton(
                    tooltip: 'Copy link',
                    onPressed: () async {
                      await Clipboard.setData(
                        ClipboardData(text: state.shopUrl),
                      );
                      if (context.mounted) {
                        showNote(context, 'Link imecopy.');
                      }
                    },
                    icon: const Icon(Icons.copy_rounded, size: 17),
                    color: NK.green2,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),
            NkButton(
              label: 'Shiriki link kwa WhatsApp',
              iconWidget: const FaIcon(
                FontAwesomeIcons.whatsapp,
                size: 18,
                color: NK.green,
              ),
              onPressed: () => _shareOnWhatsApp(context),
            ),
            const SectionLabel('Mipangilio ya duka'),
            Container(
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: NK.line),
              ),
              child: Column(
                children: [
                  _SettingRow(
                    label: 'Mipangilio ya duka',
                    onTap: () => showShopSettingsSheet(context, state),
                  ),
                  const _Divider(),
                  _SettingRow(
                    label: 'Kategoria za bidhaa',
                    onTap: () => showCategoriesSheet(context, state),
                  ),
                  const _Divider(),
                  _SettingRow(
                    label: 'Matangazo ya duka',
                    onTap: () => showBannersSheet(context, state),
                  ),
                  const _Divider(),
                  _SettingRow(
                    label: 'Miondoko',
                    trailing: Switch(
                      value: state.motionEnabled,
                      onChanged: state.setMotion,
                      thumbColor: WidgetStateProperty.resolveWith(
                        (states) => states.contains(WidgetState.selected)
                            ? NK.green
                            : Colors.white,
                      ),
                      trackColor: WidgetStateProperty.resolveWith(
                        (states) => states.contains(WidgetState.selected)
                            ? NK.lime
                            : NK.soft,
                      ),
                      trackOutlineColor: WidgetStateProperty.resolveWith(
                        (states) => NK.line,
                      ),
                    ),
                  ),
                  const _Divider(),
                  _SettingRow(
                    label: 'Msaada',
                    onTap: () async {
                      await Clipboard.setData(
                        const ClipboardData(text: 'msaada@nunuakwangu.com'),
                      );
                      if (context.mounted) {
                        showNote(
                          context,
                          'Barua pepe imecopy: msaada@nunuakwangu.com',
                        );
                      }
                    },
                  ),
                  const _Divider(),
                  _SettingRow(
                    label: 'Ripoti tatizo',
                    onTap: () => _reportProblem(context),
                  ),
                  const _Divider(),
                  _SettingRow(
                    label: 'Changia Nunua Kwangu',
                    onTap: () => _donate(context),
                  ),
                  if (onLogout != null) ...[
                    const _Divider(),
                    _SettingRow(
                      label: 'Toka kwenye akaunti',
                      trailing: const Icon(
                        Icons.logout_rounded,
                        size: 17,
                        color: Color(0xFF8A3E2F),
                      ),
                      onTap: onLogout,
                    ),
                  ],
                ],
              ),
            ),
            const SizedBox(height: 18),
            const Center(
              child: Text(
                'Nunua Kwangu Seller · 1.0',
                style: TextStyle(fontSize: 10.5, color: NK.muted),
              ),
            ),
          ],
          ),
        );
      },
    );
  }
}

class _SettingRow extends StatelessWidget {
  const _SettingRow({required this.label, this.onTap, this.trailing});

  final String label;
  final VoidCallback? onTap;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 12),
        child: Row(
          children: [
            Expanded(
              child: Text(
                label,
                style: const TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
            trailing ??
                const Icon(
                  Icons.chevron_right_rounded,
                  size: 18,
                  color: NK.muted,
                ),
          ],
        ),
      ),
    );
  }
}

class _Divider extends StatelessWidget {
  const _Divider();

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 1,
      margin: const EdgeInsets.symmetric(horizontal: 13),
      color: NK.line,
    );
  }
}
