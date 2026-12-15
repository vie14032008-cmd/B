import 'package:flutter/material.dart';

import '../../data/repositories/batch_repository.dart';
import '../../domain/models/viewport_telemetry.dart';
import 'viewport_latency_hud.dart';

/// Destination metadata for adaptive navigation.
@immutable
class AdaptiveDestination {
  const AdaptiveDestination({
    required this.label,
    required this.icon,
    required this.selectedIcon,
  });

  final String label;
  final IconData icon;
  final IconData selectedIcon;
}

/// Material 3 Adaptive Scaffold driven strictly by `LayoutBuilder` + `MediaQuery.sizeOf`,
/// `MediaQuery.paddingOf`, and `MediaQuery.devicePixelRatioOf`.
///
/// Breakpoints:
/// - Compact (`< 600 dp`): Bottom `NavigationBar`
/// - Medium (`600..839 dp`): `NavigationRail`
/// - Expanded (`>= 840 dp`): Persistent extended `NavigationRail(extended: true)` + `ConstrainedBox(maxWidth: 1200)`
class AdaptiveScaffold extends StatelessWidget {
  const AdaptiveScaffold({
    super.key,
    required this.title,
    required this.selectedIndex,
    required this.onSelectIndex,
    required this.destinations,
    required this.telemetryController,
    required this.repository,
    required this.bodyBuilder,
  });

  final String title;
  final int selectedIndex;
  final ValueChanged<int> onSelectIndex;
  final List<AdaptiveDestination> destinations;
  final ViewportTelemetryController telemetryController;
  final BatchRepository repository;
  final Widget Function(BuildContext context, WindowSizeClass sizeClass) bodyBuilder;

  @override
  Widget build(BuildContext context) {
    final windowSize = MediaQuery.sizeOf(context);
    final safePadding = MediaQuery.paddingOf(context);
    final dpr = MediaQuery.devicePixelRatioOf(context);

    return LayoutBuilder(
      builder: (context, constraints) {
        final allocatedWidth = constraints.maxWidth.isFinite
            ? constraints.maxWidth
            : windowSize.width;

        telemetryController.updateGeometry(
          windowSize: windowSize,
          devicePixelRatio: dpr,
          padding: safePadding,
          allocatedWidth: allocatedWidth,
        );

        final sizeClass = WindowSizeClassX.fromWidth(allocatedWidth);
        final isCompact = sizeClass == WindowSizeClass.compact;
        final isExpanded = sizeClass == WindowSizeClass.expanded;

        final appBar = AppBar(
          titleSpacing: isCompact ? 12 : 16,
          title: Row(
            children: [
              ConstrainedBox(
                constraints: BoxConstraints(
                  maxHeight: isCompact ? 26 : 30,
                  maxWidth: isCompact ? 28 : 34,
                ),
                child: Image.asset(
                  'assets/images/hutech_logo.png',
                  key: const Key('scaffold_hutech_logo'),
                  height: isCompact ? 24 : 28,
                  fit: BoxFit.contain,
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                decoration: BoxDecoration(
                  color: Theme.of(context).colorScheme.primaryContainer,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  'DKC',
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w800,
                    color: Theme.of(context).colorScheme.onPrimaryContainer,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  title,
                  overflow: TextOverflow.ellipsis,
                  maxLines: 1,
                  style: TextStyle(
                    fontSize: isCompact ? 15.5 : 17,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ),
          actions: [
            IconButton(
              key: const Key('hud_trigger_button'),
              icon: const Icon(Icons.speed_outlined),
              tooltip: 'Kiểm tra Màn hình & Độ trễ',
              onPressed: () => ViewportLatencyHudSheet.show(
                context,
                controller: telemetryController,
                repository: repository,
              ),
            ),
            IconButton(
              key: const Key('gateway_settings_button'),
              icon: const Icon(Icons.tune_rounded),
              tooltip: 'Cài đặt Kết nối & Máy chủ',
              onPressed: () => _showGatewaySettingsSheet(context, repository),
            ),
          ],
        );

        if (isCompact) {
          return Scaffold(
            appBar: appBar,
            body: SafeArea(
              top: false,
              child: bodyBuilder(context, sizeClass),
            ),
            bottomNavigationBar: NavigationBar(
              key: const Key('compact_navigation_bar'),
              selectedIndex: selectedIndex,
              onDestinationSelected: onSelectIndex,
              destinations: destinations
                  .map(
                    (d) => NavigationDestination(
                      icon: Icon(d.icon),
                      selectedIcon: Icon(d.selectedIcon),
                      label: d.label,
                    ),
                  )
                  .toList(),
            ),
          );
        }

        final railDestinations = destinations
            .map(
              (d) => NavigationRailDestination(
                icon: Icon(d.icon),
                selectedIcon: Icon(d.selectedIcon),
                label: Text(d.label),
              ),
            )
            .toList();

        return Scaffold(
          appBar: appBar,
          body: SafeArea(
            top: false,
            child: Row(
              children: [
                NavigationRail(
                  key: Key(
                    isExpanded
                        ? 'expanded_navigation_rail'
                        : 'medium_navigation_rail',
                  ),
                  extended: isExpanded,
                  labelType: isExpanded
                      ? NavigationRailLabelType.none
                      : NavigationRailLabelType.all,
                  leading: Padding(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 8,
                    ),
                    child: isExpanded
                        ? Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Image.asset(
                                'assets/images/hutech_logo.png',
                                key: const Key('rail_hutech_logo'),
                                height: 28,
                                fit: BoxFit.contain,
                              ),
                              const SizedBox(width: 8),
                              const Text(
                                'HUTECH • QT06',
                                style: TextStyle(
                                  fontWeight: FontWeight.w800,
                                  fontSize: 13,
                                ),
                              ),
                            ],
                          )
                        : Image.asset(
                            'assets/images/hutech_logo.png',
                            key: const Key('rail_hutech_logo'),
                            height: 28,
                            fit: BoxFit.contain,
                          ),
                  ),
                  selectedIndex: selectedIndex,
                  onDestinationSelected: onSelectIndex,
                  destinations: railDestinations,
                ),
                const VerticalDivider(width: 1),
                Expanded(
                  child: Center(
                    child: ConstrainedBox(
                      key: isExpanded
                          ? const Key('expanded_max_width_box')
                          : null,
                      constraints: BoxConstraints(
                        maxWidth: isExpanded ? 1200.0 : double.infinity,
                      ),
                      child: bodyBuilder(context, sizeClass),
                    ),
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  static Future<void> _showGatewaySettingsSheet(
    BuildContext context,
    BatchRepository repository,
  ) {
    final urlCtrl = TextEditingController(text: repository.gatewayUrl);
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) {
          final live = repository.useLiveGateway;
          return Padding(
            padding: EdgeInsets.fromLTRB(
              20,
              16,
              20,
              24 + MediaQuery.viewInsetsOf(ctx).bottom,
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.tune_rounded),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Cài đặt Kết nối Máy chủ QT06',
                        style: Theme.of(ctx).textTheme.titleMedium?.copyWith(
                              fontWeight: FontWeight.w700,
                            ),
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.close),
                      onPressed: () => Navigator.of(ctx).pop(),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                SwitchListTile(
                  key: const Key('gateway_mode_switch'),
                  contentPadding: EdgeInsets.zero,
                  title: Text(
                    live
                        ? 'Chế độ Online (API Gateway)'
                        : 'Chế độ Offline (Dữ liệu mẫu tức thì)',
                  ),
                  subtitle: Text(repository.gatewayUrl),
                  value: live,
                  onChanged: (val) async {
                    await repository.setGatewayMode(
                      live: val,
                      customUrl: urlCtrl.text,
                    );
                    setModalState(() {});
                  },
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: urlCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Địa chỉ API Gateway',
                          hintText: 'http://10.0.2.2:8000',
                          isDense: true,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    FilledButton.tonal(
                      onPressed: () async {
                        await repository.setGatewayMode(
                          live: true,
                          customUrl: urlCtrl.text,
                        );
                        setModalState(() {});
                      },
                      child: const Text('Áp dụng'),
                    ),
                  ],
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}
