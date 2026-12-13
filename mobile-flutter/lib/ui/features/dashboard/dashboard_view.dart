import 'package:flutter/material.dart';

import '../../../domain/models/models.dart';
import 'dashboard_view_model.dart';

/// Adaptive Dashboard showing Course Selector, Online/Offline Gateway Switch,
/// Real Dataset Demo Triggers, and Batch History.
class DashboardView extends StatefulWidget {
  const DashboardView({
    super.key,
    required this.viewModel,
    required this.sizeClass,
    required this.onOpenBatch,
  });

  final DashboardViewModel viewModel;
  final WindowSizeClass sizeClass;
  final ValueChanged<BatchDetail> onOpenBatch;

  @override
  State<DashboardView> createState() => _DashboardViewState();
}

class _DashboardViewState extends State<DashboardView> {
  late final TextEditingController _urlController;

  @override
  void initState() {
    super.initState();
    _urlController = TextEditingController(text: widget.viewModel.gatewayUrl);
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        final isCompact = widget.sizeClass == WindowSizeClass.compact;
        final cs = Theme.of(context).colorScheme;
        final selectedCourse = vm.selectedCourseConfig;

        return CustomScrollView(
          slivers: [
            SliverPadding(
              padding: EdgeInsets.all(isCompact ? 12 : 20),
              sliver: SliverList.list(
                children: [
                  _GatewayBannerCard(
                    viewModel: vm,
                    urlController: _urlController,
                    isCompact: isCompact,
                  ),
                  if (vm.notice != null) ...[
                    const SizedBox(height: 10),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 12, vertical: 10),
                      decoration: BoxDecoration(
                        color: cs.tertiaryContainer,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Row(
                        children: [
                          Icon(Icons.info_outline,
                              size: 18, color: cs.onTertiaryContainer),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              vm.notice!,
                              style: TextStyle(
                                fontSize: 12.5,
                                color: cs.onTertiaryContainer,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                  const SizedBox(height: 16),
                  Text(
                    'Chọn Học phần & Snapshot Dữ liệu thật',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: vm.courses.map((course) {
                      final selected =
                          course.courseCode == vm.selectedCourseCode;
                      return ChoiceChip(
                        key: Key('course_chip_${course.courseCode}'),
                        label: Text(course.courseCode),
                        selected: selected,
                        onSelected: (_) => vm.selectCourse(course.courseCode),
                      );
                    }).toList(),
                  ),
                  if (selectedCourse != null) ...[
                    const SizedBox(height: 12),
                    _CourseRuleCard(
                      course: selectedCourse,
                      isLoading: vm.isLoading,
                      onRunDemo: () async {
                        final batch =
                            await vm.triggerDemoBatch(selectedCourse.courseCode);
                        widget.onOpenBatch(batch);
                      },
                    ),
                  ],
                  const SizedBox(height: 20),
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          'Danh sách Lô chấm điểm (${vm.batches.length})',
                          style: Theme.of(context)
                              .textTheme
                              .titleMedium
                              ?.copyWith(fontWeight: FontWeight.w700),
                        ),
                      ),
                      if (vm.isLoading)
                        const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        ),
                    ],
                  ),
                  const SizedBox(height: 10),
                ],
              ),
            ),
            if (isCompact)
              SliverPadding(
                padding: const EdgeInsets.fromLTRB(12, 0, 12, 24),
                sliver: SliverList.separated(
                  itemCount: vm.batches.length,
                  separatorBuilder: (_, _) => const SizedBox(height: 10),
                  itemBuilder: (context, idx) => _BatchCard(
                    batch: vm.batches[idx],
                    onTap: () => widget.onOpenBatch(vm.batches[idx]),
                  ),
                ),
              )
            else
              SliverPadding(
                padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
                sliver: SliverGrid(
                  gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                    maxCrossAxisExtent: 440,
                    mainAxisExtent: 192,
                    crossAxisSpacing: 14,
                    mainAxisSpacing: 14,
                  ),
                  delegate: SliverChildBuilderDelegate(
                    (context, idx) => _BatchCard(
                      batch: vm.batches[idx],
                      onTap: () => widget.onOpenBatch(vm.batches[idx]),
                    ),
                    childCount: vm.batches.length,
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _GatewayBannerCard extends StatelessWidget {
  const _GatewayBannerCard({
    required this.viewModel,
    required this.urlController,
    required this.isCompact,
  });

  final DashboardViewModel viewModel;
  final TextEditingController urlController;
  final bool isCompact;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final live = viewModel.useLiveGateway;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  live ? Icons.cloud_sync_rounded : Icons.offline_pin_rounded,
                  color: live ? cs.primary : Colors.green.shade700,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        live
                            ? 'Live API Gateway (GZip + ETag + SSE)'
                            : 'Offline Snapshot Mode (Tức thì 0ms)',
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                      Text(
                        live
                            ? 'Endpoint: ${viewModel.gatewayUrl}'
                            : '4 học phần thực tế từ data_GV đã sẵn sàng ngoại tuyến',
                        style: Theme.of(context).textTheme.bodySmall,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ),
                ),
                Switch(
                  key: const Key('gateway_mode_switch'),
                  value: live,
                  onChanged: (val) => viewModel.toggleGateway(
                    val,
                    customUrl: urlController.text,
                  ),
                ),
              ],
            ),
            if (live || !isCompact) ...[
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: urlController,
                      decoration: const InputDecoration(
                        labelText: 'API Gateway Base URL',
                        hintText: 'http://10.0.2.2:8000 hoặc http://127.0.0.1:8000',
                        isDense: true,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.tonal(
                    onPressed: () => viewModel.toggleGateway(
                      true,
                      customUrl: urlController.text,
                    ),
                    child: const Text('Kết nối'),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _CourseRuleCard extends StatelessWidget {
  const _CourseRuleCard({
    required this.course,
    required this.isLoading,
    required this.onRunDemo,
  });

  final CourseConfig course;
  final bool isLoading;
  final VoidCallback onRunDemo;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${course.courseCode} — ${course.courseName}',
                        style: Theme.of(context).textTheme.titleSmall?.copyWith(
                              fontWeight: FontWeight.w700,
                            ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'QT ${(course.qtRatio * 100).round()}% • CK ${(course.ckRatio * 100).round()}% • ${course.cloCount} CLOs • Ngưỡng >=70%',
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                              color: cs.onSurfaceVariant,
                            ),
                      ),
                    ],
                  ),
                ),
                FilledButton.icon(
                  key: Key('demo_trigger_${course.courseCode}'),
                  onPressed: isLoading ? null : onRunDemo,
                  icon: const Icon(Icons.play_arrow_rounded, size: 18),
                  label: const Text('Mở & Audit'),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              course.notes,
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: course.cloDefinitions
                  .map(
                    (c) => Chip(
                      visualDensity: VisualDensity.compact,
                      label: Text(
                        '${c.cloCode} (${c.maxPoint}đ • ${c.ploCode})',
                        style: const TextStyle(fontSize: 11.5),
                      ),
                    ),
                  )
                  .toList(),
            ),
          ],
        ),
      ),
    );
  }
}

class _BatchCard extends StatelessWidget {
  const _BatchCard({required this.batch, required this.onTap});

  final BatchDetail batch;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final hasCritical = batch.anomalies.any((a) => a.isCritical);

    return Card(
      child: InkWell(
        key: Key('batch_card_${batch.courseCode}'),
        borderRadius: BorderRadius.circular(14),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: cs.primaryContainer,
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      batch.courseCode,
                      style: TextStyle(
                        fontWeight: FontWeight.w800,
                        fontSize: 12,
                        color: cs.onPrimaryContainer,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      '${batch.classCode} • ${batch.totalStudents} SV',
                      style: const TextStyle(fontWeight: FontWeight.w700),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  Icon(
                    batch.isFinalized
                        ? Icons.verified_rounded
                        : Icons.chevron_right_rounded,
                    color: batch.isFinalized ? Colors.green.shade700 : cs.outline,
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                batch.courseName,
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
              const SizedBox(height: 2),
              Text(
                batch.sourceFilename,
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: cs.onSurfaceVariant,
                    ),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  _StatusBadge(
                    label: '${batch.discrepancyCount} chênh lệch',
                    color: batch.discrepancyCount > 0
                        ? Colors.orange.shade800
                        : Colors.green.shade700,
                  ),
                  if (batch.anomalies.isNotEmpty)
                    _StatusBadge(
                      label: hasCritical
                          ? '${batch.anomalies.length} lỗi công thức!'
                          : '${batch.anomalies.length} lưu ý file',
                      color: hasCritical
                          ? Colors.red.shade700
                          : Colors.amber.shade800,
                    ),
                  if (batch.absentCount > 0)
                    _StatusBadge(
                      label: '${batch.absentCount} vắng (V)',
                      color: Colors.grey.shade700,
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _StatusBadge extends StatelessWidget {
  const _StatusBadge({required this.label, required this.color});

  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 11.5,
          fontWeight: FontWeight.w600,
          color: color,
        ),
      ),
    );
  }
}
