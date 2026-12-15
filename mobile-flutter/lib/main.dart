import 'package:flutter/material.dart';

import 'data/repositories/batch_repository.dart';
import 'data/services/api_gateway_service.dart';
import 'data/services/offline_demo_service.dart';
import 'ui/core/adaptive_scaffold.dart';
import 'ui/core/app_theme.dart';
import 'ui/core/viewport_latency_hud.dart';
import 'ui/features/agent/agent_view.dart';
import 'ui/features/agent/agent_view_model.dart';
import 'ui/features/batch_detail/batch_detail_view.dart';
import 'ui/features/batch_detail/batch_detail_view_model.dart';
import 'ui/features/catalog/hutech_catalog_view.dart';
import 'ui/features/dashboard/dashboard_view.dart';
import 'ui/features/dashboard/dashboard_view_model.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const Qt06CloApp());
}

/// Root Cross-Platform Flutter App for QT06 CLO Automation.
/// Supports optional dependency injection for deterministic widget testing.
class Qt06CloApp extends StatefulWidget {
  const Qt06CloApp({
    super.key,
    this.repository,
  });

  final BatchRepository? repository;

  @override
  State<Qt06CloApp> createState() => _Qt06CloAppState();
}

class _Qt06CloAppState extends State<Qt06CloApp> {
  late final BatchRepository _repository;
  late final bool _ownsRepository;
  late final ViewportTelemetryController _telemetryController;
  late final DashboardViewModel _dashboardVm;
  late final BatchDetailViewModel _batchDetailVm;
  late final AgentViewModel _agentVm;

  int _selectedIndex = 0;

  static const List<AdaptiveDestination> _destinations = [
    AdaptiveDestination(
      label: 'Tổng quan',
      icon: Icons.dashboard_outlined,
      selectedIcon: Icons.dashboard,
    ),
    AdaptiveDestination(
      label: 'Chi tiết CLO',
      icon: Icons.analytics_outlined,
      selectedIcon: Icons.analytics,
    ),
    AdaptiveDestination(
      label: 'AI Auditor',
      icon: Icons.auto_awesome_outlined,
      selectedIcon: Icons.auto_awesome,
    ),
    AdaptiveDestination(
      label: 'Danh mục DKC',
      icon: Icons.account_balance_outlined,
      selectedIcon: Icons.account_balance,
    ),
  ];

  @override
  void initState() {
    super.initState();
    _ownsRepository = widget.repository == null;
    _repository = widget.repository ??
        BatchRepository(
          apiGateway: ApiGatewayService(),
          offlineDemo: const OfflineDemoService(),
        );
    _telemetryController = ViewportTelemetryController(repository: _repository);
    _dashboardVm = DashboardViewModel(repository: _repository);
    _batchDetailVm = BatchDetailViewModel(repository: _repository);
    _agentVm = AgentViewModel(repository: _repository);
  }

  @override
  void dispose() {
    _agentVm.dispose();
    _batchDetailVm.dispose();
    _dashboardVm.dispose();
    _telemetryController.dispose();
    if (_ownsRepository) {
      _repository.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final titles = [
      'QT06 CLO Automation',
      'Phân tích CLO & Đối soát',
      'Trợ lý AI Auditor QT06',
      'Danh mục Ngành & HP (DKC)',
    ];

    return MaterialApp(
      title: 'QT06 CLO Mobile',
      debugShowCheckedModeBanner: false,
      theme: Qt06Theme.light(),
      home: AdaptiveScaffold(
        title: titles[_selectedIndex],
        selectedIndex: _selectedIndex,
        onSelectIndex: (idx) => setState(() => _selectedIndex = idx),
        destinations: _destinations,
        telemetryController: _telemetryController,
        repository: _repository,
        bodyBuilder: (context, sizeClass) {
          switch (_selectedIndex) {
            case 1:
              return BatchDetailView(
                viewModel: _batchDetailVm,
                sizeClass: sizeClass,
                onAskAiAboutBatch: (batch) {
                  setState(() => _selectedIndex = 2);
                  _agentVm.askQuestion(
                    'Kiểm tra lỗi công thức và mức đạt CLO của ${batch.courseCode}',
                    activeBatch: batch,
                  );
                },
              );
            case 2:
              return AgentView(
                viewModel: _agentVm,
                activeBatch: _batchDetailVm.activeBatch,
              );
            case 3:
              return HutechCatalogView(
                sizeClass: sizeClass,
                onOpenCourseInQt06: (courseCode) async {
                  final batch = await _dashboardVm.triggerDemoBatch(courseCode);
                  _batchDetailVm.setActiveBatch(batch);
                  setState(() => _selectedIndex = 1);
                },
              );
            case 0:
            default:
              return DashboardView(
                viewModel: _dashboardVm,
                sizeClass: sizeClass,
                onOpenBatch: (batch) {
                  _batchDetailVm.setActiveBatch(batch);
                  setState(() => _selectedIndex = 1);
                },
              );
          }
        },
      ),
    );
  }
}
