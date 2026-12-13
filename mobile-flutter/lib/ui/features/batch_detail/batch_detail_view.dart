import 'package:flutter/material.dart';

import '../../../domain/models/models.dart';
import '../reconciliation/reconciliation_sheet.dart';
import 'batch_detail_view_model.dart';

/// Adaptive Batch Detail View:
/// - Compact (< 600 dp): Single-column header + lazy `ListView.builder` student cards
/// - Medium (600..839 dp): 2-col CLO `GridView` (`SliverGridDelegateWithMaxCrossAxisExtent`) + `DataTable`
/// - Expanded (>= 840 dp): Master-Detail split with inline `ReconciliationSheet`
class BatchDetailView extends StatelessWidget {
  const BatchDetailView({
    super.key,
    required this.viewModel,
    required this.sizeClass,
    required this.onAskAiAboutBatch,
  });

  final BatchDetailViewModel viewModel;
  final WindowSizeClass sizeClass;
  final ValueChanged<BatchDetail> onAskAiAboutBatch;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final batch = viewModel.activeBatch;
        if (batch == null) {
          return const Center(
            child: Text('Chọn một học phần từ Dashboard để xem chi tiết CLO.'),
          );
        }

        final students = viewModel.filteredStudents;

        if (sizeClass == WindowSizeClass.compact) {
          return ListView.builder(
            key: const Key('compact_student_listview'),
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 24),
            itemCount: students.length + 1,
            itemBuilder: (context, index) {
              if (index == 0) {
                return _BatchHeaderSection(
                  batch: batch,
                  viewModel: viewModel,
                  sizeClass: sizeClass,
                  onAskAi: () => onAskAiAboutBatch(batch),
                );
              }
              final student = students[index - 1];
              return Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: _CompactStudentCard(
                  student: student,
                  onTap: () => ReconciliationSheet.showModal(
                    context,
                    batch: batch,
                    student: student,
                    onSubmit: ({
                      required chosenSource,
                      required reason,
                      customValue,
                    }) =>
                        viewModel.reconcileStudent(
                      studentId: student.studentId,
                      chosenSource: chosenSource,
                      reason: reason,
                      customValue: customValue,
                    ),
                  ),
                ),
              );
            },
          );
        }

        if (sizeClass == WindowSizeClass.medium) {
          return SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _BatchHeaderSection(
                  batch: batch,
                  viewModel: viewModel,
                  sizeClass: sizeClass,
                  onAskAi: () => onAskAiAboutBatch(batch),
                ),
                const SizedBox(height: 12),
                _StudentDataTableCard(
                  batch: batch,
                  students: students,
                  selectedStudentId: viewModel.selectedStudent?.studentId,
                  onSelectStudent: (s) {
                    viewModel.selectStudent(s);
                    ReconciliationSheet.showModal(
                      context,
                      batch: batch,
                      student: s,
                      onSubmit: ({
                        required chosenSource,
                        required reason,
                        customValue,
                      }) =>
                          viewModel.reconcileStudent(
                        studentId: s.studentId,
                        chosenSource: chosenSource,
                        reason: reason,
                        customValue: customValue,
                      ),
                    );
                  },
                ),
              ],
            ),
          );
        }

        // Expanded (>= 840 dp): Master-Detail split!
        final selected = viewModel.selectedStudent ??
            (students.isNotEmpty ? students.first : null);
        return Row(
          key: const Key('expanded_master_detail_split'),
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              flex: 3,
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _BatchHeaderSection(
                      batch: batch,
                      viewModel: viewModel,
                      sizeClass: sizeClass,
                      onAskAi: () => onAskAiAboutBatch(batch),
                    ),
                    const SizedBox(height: 14),
                    _StudentDataTableCard(
                      batch: batch,
                      students: students,
                      selectedStudentId: selected?.studentId,
                      onSelectStudent: viewModel.selectStudent,
                    ),
                  ],
                ),
              ),
            ),
            const VerticalDivider(width: 1),
            Expanded(
              flex: 2,
              child: selected == null
                  ? const Center(child: Text('Chọn sinh viên để đối soát'))
                  : Card(
                      margin: const EdgeInsets.all(16),
                      child: ReconciliationSheet(
                        batch: batch,
                        student: selected,
                        isInline: true,
                        onSubmit: ({
                          required chosenSource,
                          required reason,
                          customValue,
                        }) =>
                            viewModel.reconcileStudent(
                          studentId: selected.studentId,
                          chosenSource: chosenSource,
                          reason: reason,
                          customValue: customValue,
                        ),
                      ),
                    ),
            ),
          ],
        );
      },
    );
  }
}

class _BatchHeaderSection extends StatelessWidget {
  const _BatchHeaderSection({
    required this.batch,
    required this.viewModel,
    required this.sizeClass,
    required this.onAskAi,
  });

  final BatchDetail batch;
  final BatchDetailViewModel viewModel;
  final WindowSizeClass sizeClass;
  final VoidCallback onAskAi;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final isCompact = sizeClass == WindowSizeClass.compact;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: cs.primaryContainer,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        '${batch.courseCode} • ${batch.classCode}',
                        style: TextStyle(
                          fontWeight: FontWeight.w800,
                          color: cs.onPrimaryContainer,
                        ),
                      ),
                    ),
                    Text(
                      batch.courseName,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  '${batch.totalStudents} SV • ${batch.discrepancyCount} chênh lệch • ${batch.absentCount} vắng • ${batch.updatedAtLabel}',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: cs.onSurfaceVariant,
                      ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    FilledButton.tonalIcon(
                      onPressed: onAskAi,
                      icon: const Icon(Icons.auto_awesome, size: 17),
                      label: const Text('Hỏi AI Auditor'),
                    ),
                    FilledButton.icon(
                      key: const Key('finalize_batch_button'),
                      onPressed: batch.isFinalized
                          ? null
                          : () => viewModel.finalizeBatch(),
                      icon: Icon(
                        batch.isFinalized ? Icons.verified : Icons.lock_outline,
                        size: 17,
                      ),
                      label: Text(
                        batch.isFinalized ? 'Đã Chốt QT06' : 'Chốt điểm QT06',
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        if (batch.anomalies.isNotEmpty) ...[
          const SizedBox(height: 10),
          ...batch.anomalies.map(
            (a) => Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: _AnomalyAlertCard(anomaly: a),
            ),
          ),
        ],
        const SizedBox(height: 8),
        Text(
          'Mức đạt CLO (Chuẩn >= 70% đạt >= 60% điểm tối đa)',
          style: Theme.of(context).textTheme.titleSmall?.copyWith(
                fontWeight: FontWeight.w700,
              ),
        ),
        const SizedBox(height: 8),
        if (isCompact)
          Column(
            children: batch.cloSummaries
                .map(
                  (c) => Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: _CloProgressCard(summary: c),
                  ),
                )
                .toList(),
          )
        else
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
              maxCrossAxisExtent: 340,
              mainAxisExtent: 112,
              crossAxisSpacing: 10,
              mainAxisSpacing: 10,
            ),
            itemCount: batch.cloSummaries.length,
            itemBuilder: (context, idx) =>
                _CloProgressCard(summary: batch.cloSummaries[idx]),
          ),
        const SizedBox(height: 12),
        // Search & discrepancy filter bar
        Wrap(
          spacing: 8,
          runSpacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            ConstrainedBox(
              constraints: BoxConstraints(
                maxWidth: isCompact ? double.infinity : 320,
              ),
              child: TextField(
                key: const Key('student_search_input'),
                onChanged: viewModel.setSearchQuery,
                decoration: const InputDecoration(
                  prefixIcon: Icon(Icons.search, size: 20),
                  hintText: 'Tìm MSSV hoặc họ tên...',
                  isDense: true,
                ),
              ),
            ),
            FilterChip(
              key: const Key('discrepancy_filter_chip'),
              selected: viewModel.discrepancyOnly,
              label: Text('Chênh lệch (${batch.discrepancyCount})'),
              onSelected: viewModel.setDiscrepancyOnly,
            ),
          ],
        ),
        const SizedBox(height: 10),
      ],
    );
  }
}

class _AnomalyAlertCard extends StatelessWidget {
  const _AnomalyAlertCard({required this.anomaly});

  final FormulaAnomaly anomaly;

  @override
  Widget build(BuildContext context) {
    final isCrit = anomaly.isCritical;
    final bg = isCrit
        ? const Color(0xFFFCE8E6)
        : const Color(0xFFFEF7E0);
    final fg = isCrit ? const Color(0xFFA50E0E) : const Color(0xFF8D5400);

    return Container(
      key: Key('anomaly_card_${anomaly.code}'),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: fg.withValues(alpha: 0.35)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                isCrit ? Icons.error_outline : Icons.warning_amber_rounded,
                size: 18,
                color: fg,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  '${anomaly.code} • ${anomaly.sheetName}!${anomaly.cellRef}',
                  style: TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: 13,
                    color: fg,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            anomaly.message,
            style: TextStyle(fontSize: 12.5, color: fg),
          ),
          if (anomaly.actualFormula.isNotEmpty) ...[
            const SizedBox(height: 6),
            Text(
              'Thực tế: ${anomaly.actualFormula}\nChuẩn: ${anomaly.expectedFormula}',
              style: TextStyle(
                fontSize: 11.5,
                fontFamily: 'monospace',
                color: fg.withValues(alpha: 0.9),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _CloProgressCard extends StatelessWidget {
  const _CloProgressCard({required this.summary});

  final CloSummary summary;

  @override
  Widget build(BuildContext context) {
    final ok = summary.isAchieved;
    final color = ok ? const Color(0xFF137333) : const Color(0xFFC5221F);
    final pct = (summary.passRate * 100).toStringAsFixed(1);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Row(
              children: [
                Text(
                  summary.cloCode,
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    summary.ploMapping,
                    style: Theme.of(context).textTheme.bodySmall,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                Text(
                  '$pct%',
                  style: TextStyle(
                    fontWeight: FontWeight.w800,
                    color: color,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            ClipRRect(
              borderRadius: BorderRadius.circular(6),
              child: LinearProgressIndicator(
                value: summary.passRate.clamp(0.0, 1.0),
                minHeight: 7,
                color: color,
                backgroundColor: color.withValues(alpha: 0.14),
              ),
            ),
            const SizedBox(height: 6),
            Text(
              '${summary.passedCount}/${summary.totalCount} SV đạt • TB ${summary.averageScore.toStringAsFixed(2)}/${summary.maxPoint}',
              style: Theme.of(context).textTheme.bodySmall,
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ),
      ),
    );
  }
}

class _CompactStudentCard extends StatelessWidget {
  const _CompactStudentCard({
    required this.student,
    required this.onTap,
  });

  final StudentCloRow student;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final badgeColor = student.isAbsent
        ? Colors.red.shade700
        : (student.hasDiscrepancy && !student.isReconciled
            ? Colors.orange.shade800
            : Colors.green.shade700);

    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      student.fullName,
                      style: const TextStyle(fontWeight: FontWeight.w700),
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${student.studentId} • QT ${student.calcQt.toStringAsFixed(1)} • CK ${student.calcCk.toStringAsFixed(1)}',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: cs.onSurfaceVariant,
                          ),
                      overflow: TextOverflow.ellipsis,
                    ),
                    if (student.discrepancyNote.isNotEmpty) ...[
                      const SizedBox(height: 3),
                      Text(
                        student.isReconciled
                            ? 'Đã đối soát: ${student.reconciledReason}'
                            : student.discrepancyNote,
                        style: TextStyle(
                          fontSize: 11.5,
                          color: student.isReconciled
                              ? Colors.green.shade700
                              : badgeColor,
                          fontWeight: FontWeight.w600,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Text(
                    student.isAbsent
                        ? 'V (F)'
                        : '${student.effectiveTotal.toStringAsFixed(1)} (${student.letterGrade})',
                    style: TextStyle(
                      fontWeight: FontWeight.w800,
                      color: badgeColor,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    student.hasDiscrepancy
                        ? (student.isReconciled ? 'Đã khớp' : 'Đối soát')
                        : 'Đạt chuẩn',
                    style: TextStyle(fontSize: 11, color: cs.onSurfaceVariant),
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

class _StudentDataTableCard extends StatelessWidget {
  const _StudentDataTableCard({
    required this.batch,
    required this.students,
    required this.selectedStudentId,
    required this.onSelectStudent,
  });

  final BatchDetail batch;
  final List<StudentCloRow> students;
  final String? selectedStudentId;
  final ValueChanged<StudentCloRow> onSelectStudent;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: DataTable(
          showCheckboxColumn: false,
          columnSpacing: 18,
          columns: const [
            DataColumn(label: Text('MSSV')),
            DataColumn(label: Text('Họ và tên')),
            DataColumn(label: Text('QT'), numeric: true),
            DataColumn(label: Text('CK'), numeric: true),
            DataColumn(label: Text('App HP'), numeric: true),
            DataColumn(label: Text('Excel'), numeric: true),
            DataColumn(label: Text('Điểm chữ')),
            DataColumn(label: Text('Trạng thái')),
          ],
          rows: students.map((s) {
            final isSelected = s.studentId == selectedStudentId;
            return DataRow(
              selected: isSelected,
              onSelectChanged: (_) => onSelectStudent(s),
              cells: [
                DataCell(Text(s.studentId)),
                DataCell(Text(s.fullName)),
                DataCell(Text(s.isAbsent ? 'V' : s.calcQt.toStringAsFixed(1))),
                DataCell(Text(s.isAbsent ? 'V' : s.calcCk.toStringAsFixed(1))),
                DataCell(
                  Text(
                    s.effectiveTotal.toStringAsFixed(1),
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                ),
                DataCell(
                  Text(
                    s.isAbsent
                        ? 'V'
                        : (s.excelTotal ?? s.excelQt)?.toStringAsFixed(1) ??
                            '-',
                  ),
                ),
                DataCell(Text(s.letterGrade)),
                DataCell(
                  Text(
                    s.isReconciled
                        ? 'Đã đối soát'
                        : (s.hasDiscrepancy ? 'Cần đối soát' : 'Khớp'),
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      color: s.isReconciled
                          ? Colors.green.shade700
                          : (s.hasDiscrepancy
                              ? Colors.orange.shade800
                              : Colors.green.shade700),
                    ),
                  ),
                ),
              ],
            );
          }).toList(),
        ),
      ),
    );
  }
}
