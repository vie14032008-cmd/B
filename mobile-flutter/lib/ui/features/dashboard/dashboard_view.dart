import 'package:flutter/material.dart';

import '../../../domain/models/models.dart';
import '../../core/app_theme.dart';
import '../auth/auth_sheet.dart';
import 'dashboard_view_model.dart';

/// Adaptive Dashboard showing HUTECH User & Role Scope Card,
/// Course Selector, Real Dataset Demo Triggers, and Role-Scoped Batch History.
class DashboardView extends StatelessWidget {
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
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final vm = viewModel;
        final isCompact = sizeClass == WindowSizeClass.compact;
        final cs = Theme.of(context).colorScheme;
        final selectedCourse = vm.selectedCourseConfig;
        final user = vm.currentUser;

        return CustomScrollView(
          slivers: [
            SliverPadding(
              padding: EdgeInsets.all(isCompact ? 12 : 20),
              sliver: SliverList.list(
                children: [
                  _HutechUserScopeCard(
                    user: user,
                    isCompact: isCompact,
                    onOpenAuth: () => AuthSheet.show(
                      context,
                      repository: vm.repository,
                    ),
                  ),
                  if (vm.notice != null) ...[
                    const SizedBox(height: 10),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 10,
                      ),
                      decoration: BoxDecoration(
                        color: cs.tertiaryContainer,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Row(
                        children: [
                          Icon(
                            Icons.info_outline,
                            size: 18,
                            color: cs.onTertiaryContainer,
                          ),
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
                  if (user != null) ...[
                    const SizedBox(height: 16),
                    Text(
                      'Chọn Học phần & Đánh giá CĐR (QT06)',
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
                          final batch = await vm.triggerDemoBatch(
                            selectedCourse.courseCode,
                          );
                          onOpenBatch(batch);
                        },
                      ),
                    ],
                    const SizedBox(height: 20),
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            'Lịch sử Lớp học phần (${vm.batches.length})',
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
                    if (vm.batches.isEmpty)
                      Card(
                        key: const Key('empty_batches_card'),
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Row(
                            children: [
                              Icon(Icons.folder_open_rounded, color: cs.primary),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Text(
                                  'Chưa có lớp học phần nào trong phạm vi của bạn. Chọn học phần phía trên để bắt đầu đánh giá QT06.',
                                  style: Theme.of(context).textTheme.bodyMedium,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                  ],
                ],
              ),
            ),
            if (user != null && vm.batches.isNotEmpty)
              if (isCompact)
                SliverPadding(
                  padding: const EdgeInsets.fromLTRB(12, 0, 12, 24),
                  sliver: SliverList.separated(
                    itemCount: vm.batches.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 10),
                    itemBuilder: (context, idx) => _BatchCard(
                      batch: vm.batches[idx],
                      showOwner: user.role != UserRole.lecturer,
                      onTap: () => onOpenBatch(vm.batches[idx]),
                    ),
                  ),
                )
              else
                SliverPadding(
                  padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
                  sliver: SliverGrid(
                    gridDelegate:
                        const SliverGridDelegateWithMaxCrossAxisExtent(
                      maxCrossAxisExtent: 440,
                      mainAxisExtent: 196,
                      crossAxisSpacing: 14,
                      mainAxisSpacing: 14,
                    ),
                    delegate: SliverChildBuilderDelegate(
                      (context, idx) => _BatchCard(
                        batch: vm.batches[idx],
                        showOwner: user.role != UserRole.lecturer,
                        onTap: () => onOpenBatch(vm.batches[idx]),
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

class _HutechUserScopeCard extends StatelessWidget {
  const _HutechUserScopeCard({
    required this.user,
    required this.isCompact,
    required this.onOpenAuth,
  });

  final AuthUser? user;
  final bool isCompact;
  final VoidCallback onOpenAuth;

  @override
  Widget build(BuildContext context) {
    return Container(
      key: const Key('dashboard_hutech_banner'),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(14),
        gradient: const LinearGradient(
          colors: [Qt06Theme.hutechBlueDark, Qt06Theme.primarySeed],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        border: const Border(
          top: BorderSide(color: Qt06Theme.hutechGold, width: 3),
        ),
      ),
      padding: EdgeInsets.all(isCompact ? 12 : 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(6),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: ConstrainedBox(
                  constraints: BoxConstraints(
                    maxWidth: isCompact ? 38 : 46,
                    maxHeight: isCompact ? 38 : 46,
                  ),
                  child: Image.asset(
                    'assets/images/hutech_logo.png',
                    key: const Key('dashboard_hutech_logo'),
                    height: isCompact ? 34 : 42,
                    fit: BoxFit.contain,
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      user != null
                          ? user!.fullName
                          : 'HUTECH (DKC) — Cổng ĐBCL & QT06',
                      style: TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w800,
                        fontSize: isCompact ? 14 : 16,
                      ),
                    ),
                    const SizedBox(height: 3),
                    Wrap(
                      spacing: 6,
                      runSpacing: 4,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 8,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: Qt06Theme.hutechGold,
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Text(
                            user != null
                                ? user!.role.displayLabel
                                : 'Chưa đăng nhập',
                            style: const TextStyle(
                              color: Color(0xFF1F1F1F),
                              fontWeight: FontWeight.w800,
                              fontSize: 11,
                            ),
                          ),
                        ),
                        if (user != null)
                          Text(
                            '${user!.facultyCode} • ${user!.departmentCode}',
                            style: TextStyle(
                              color: Colors.white.withValues(alpha: 0.9),
                              fontSize: 11.5,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            user != null
                ? user!.scopeExplanation
                : 'Đăng nhập hoặc đăng ký tài khoản HUTECH để xem & quản lý hồ sơ QT06.',
            style: TextStyle(
              color: Colors.white.withValues(alpha: 0.92),
              fontSize: isCompact ? 12 : 12.5,
            ),
          ),
          const SizedBox(height: 10),
          FilledButton.tonalIcon(
            key: const Key('open_auth_sheet_button'),
            style: FilledButton.styleFrom(
              backgroundColor: Colors.white.withValues(alpha: 0.16),
              foregroundColor: Colors.white,
              visualDensity: VisualDensity.compact,
            ),
            onPressed: onOpenAuth,
            icon: const Icon(Icons.manage_accounts_outlined, size: 17),
            label: Text(
              user != null
                  ? 'Đổi vai trò / Đăng xuất'
                  : 'Đăng nhập / Đăng ký HUTECH',
            ),
          ),
        ],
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
  const _BatchCard({
    required this.batch,
    required this.onTap,
    this.showOwner = false,
  });

  final BatchDetail batch;
  final VoidCallback onTap;
  final bool showOwner;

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
                showOwner
                    ? '${batch.sourceFilename} • GV: ${batch.ownerUsername}'
                    : batch.sourceFilename,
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
