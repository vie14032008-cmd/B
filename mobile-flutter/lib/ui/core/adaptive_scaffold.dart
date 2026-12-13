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
          titleSpacing: 16,
          title: Row(
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: Theme.of(context).colorScheme.primaryContainer,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  'QT06',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w800,
                    color: Theme.of(context).colorScheme.onPrimaryContainer,
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  title,
                  overflow: TextOverflow.ellipsis,
                  maxLines: 1,
                  style: const TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ),
          actions: [
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: ActionChip(
                key: const Key('hud_trigger_button'),
                avatar: const Icon(Icons.speed_rounded, size: 16),
                label: Text(
                  isCompact
                      ? '${allocatedWidth.toStringAsFixed(0)}dp'
                      : '${allocatedWidth.toStringAsFixed(0)}×${windowSize.height.toStringAsFixed(0)}dp • ${sizeClass.name.toUpperCase()}',
                  overflow: TextOverflow.ellipsis,
                ),
                onPressed: () => ViewportLatencyHudSheet.show(
                  context,
                  controller: telemetryController,
                  repository: repository,
                ),
              ),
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
}
