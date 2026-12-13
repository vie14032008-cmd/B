import 'package:flutter/material.dart';

import '../../../data/repositories/batch_repository.dart';
import '../../../domain/models/models.dart';

/// App vs Excel Reconciliation view/sheet with Source Cell Traceability and mandatory reason validation.
class ReconciliationSheet extends StatefulWidget {
  const ReconciliationSheet({
    super.key,
    required this.batch,
    required this.student,
    required this.onSubmit,
    this.isInline = false,
  });

  final BatchDetail batch;
  final StudentCloRow student;
  final Future<void> Function({
    required String chosenSource,
    required String reason,
    double? customValue,
  }) onSubmit;
  final bool isInline;

  static Future<void> showModal(
    BuildContext context, {
    required BatchDetail batch,
    required StudentCloRow student,
    required Future<void> Function({
      required String chosenSource,
      required String reason,
      double? customValue,
    }) onSubmit,
  }) {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => Padding(
        padding: EdgeInsets.only(
          bottom: MediaQuery.viewInsetsOf(context).bottom,
        ),
        child: ReconciliationSheet(
          batch: batch,
          student: student,
          onSubmit: onSubmit,
        ),
      ),
    );
  }

  @override
  State<ReconciliationSheet> createState() => _ReconciliationSheetState();
}

class _ReconciliationSheetState extends State<ReconciliationSheet> {
  late String _chosenSource;
  late TextEditingController _reasonController;
  late TextEditingController _customValueController;
  String? _validationError;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    _initFields();
  }

  @override
  void didUpdateWidget(covariant ReconciliationSheet oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.student.studentId != widget.student.studentId ||
        oldWidget.batch.batchId != widget.batch.batchId) {
      _reasonController.dispose();
      _customValueController.dispose();
      _initFields();
    }
  }

  void _initFields() {
    _chosenSource = widget.student.reconciledSource ?? 'app';
    _reasonController = TextEditingController(
      text: widget.student.reconciledReason ?? '',
    );
    _customValueController = TextEditingController(
      text: (widget.student.reconciledValue ?? widget.student.calcTotal)
          .toStringAsFixed(1),
    );
    _validationError = null;
  }

  @override
  void dispose() {
    _reasonController.dispose();
    _customValueController.dispose();
    super.dispose();
  }

  Future<void> _handleSave() async {
    final customVal = _chosenSource == 'custom'
        ? double.tryParse(_customValueController.text.trim())
        : null;

    final check = BatchRepository.validateReconciliation(
      chosenSource: _chosenSource,
      reason: _reasonController.text,
      customValue: customVal,
    );

    if (!check.isValid) {
      setState(() => _validationError = check.errorMessage);
      return;
    }

    setState(() {
      _validationError = null;
      _saving = true;
    });
    try {
      await widget.onSubmit(
        chosenSource: _chosenSource,
        reason: _reasonController.text.trim(),
        customValue: customVal,
      );
      if (mounted && !widget.isInline) {
        Navigator.of(context).pop();
      }
    } finally {
      if (mounted) {
        setState(() => _saving = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.student;
    final cs = Theme.of(context).colorScheme;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(18, 16, 18, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Đối soát App vs Excel (QT06)',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                    ),
                    Text(
                      '${s.studentId} • ${s.fullName}',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                            color: cs.primary,
                            fontWeight: FontWeight.w600,
                          ),
                    ),
                  ],
                ),
              ),
              if (!widget.isInline)
                IconButton(
                  icon: const Icon(Icons.close),
                  onPressed: () => Navigator.of(context).pop(),
                ),
            ],
          ),
          const SizedBox(height: 12),
          // App vs Excel comparison card
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFFF6F8FC),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: cs.outlineVariant),
            ),
            child: Row(
              children: [
                Expanded(
                  child: _CompareColumn(
                    title: 'App Engine',
                    value: s.isAbsent ? 'V (0.0)' : s.calcTotal.toStringAsFixed(1),
                    sub: 'MROUND: ${s.calcTotalMround.toStringAsFixed(1)} • ${s.letterGrade}',
                    color: cs.primary,
                  ),
                ),
                Container(width: 1, height: 42, color: cs.outlineVariant),
                Expanded(
                  child: _CompareColumn(
                    title: 'Excel Giảng viên',
                    value: s.isAbsent
                        ? 'V'
                        : (s.excelTotal ?? s.excelQt)?.toStringAsFixed(1) ?? 'N/A',
                    sub: s.discrepancyNote.isNotEmpty
                        ? s.discrepancyNote
                        : 'Khớp công thức',
                    color: s.hasDiscrepancy
                        ? Colors.orange.shade800
                        : Colors.green.shade700,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          Text(
            'Truy vết ô nguồn & điểm CLO thành phần',
            style: Theme.of(context).textTheme.labelLarge?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
          ),
          const SizedBox(height: 6),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              ...s.sourceCellTrace.entries.map(
                (e) => Chip(
                  visualDensity: VisualDensity.compact,
                  avatar: const Icon(Icons.grid_on_rounded, size: 14),
                  label: Text(
                    '${e.key}: ${e.value}',
                    style: const TextStyle(fontSize: 11.5),
                  ),
                ),
              ),
              ...s.cloScores.entries.map(
                (e) => Chip(
                  visualDensity: VisualDensity.compact,
                  backgroundColor: (s.cloPassed[e.key] == true)
                      ? Colors.green.withValues(alpha: 0.12)
                      : Colors.red.withValues(alpha: 0.10),
                  label: Text(
                    '${e.key}: ${e.value.toStringAsFixed(2)}',
                    style: const TextStyle(fontSize: 11.5),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            'Chọn nguồn chuẩn hóa',
            style: Theme.of(context).textTheme.labelLarge?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
          ),
          const SizedBox(height: 6),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'app', label: Text('Chuẩn App')),
              ButtonSegment(value: 'excel', label: Text('Theo Excel')),
              ButtonSegment(value: 'custom', label: Text('Tùy chỉnh')),
            ],
            selected: {_chosenSource},
            onSelectionChanged: (set) {
              setState(() => _chosenSource = set.first);
            },
          ),
          if (_chosenSource == 'custom') ...[
            const SizedBox(height: 10),
            TextField(
              key: const Key('reconcile_custom_value'),
              controller: _customValueController,
              keyboardType:
                  const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(
                labelText: 'Điểm tổng kết tùy chỉnh (0.0 – 10.0)',
              ),
            ),
          ],
          const SizedBox(height: 12),
          TextField(
            key: const Key('reconcile_reason_input'),
            controller: _reasonController,
            maxLines: 2,
            decoration: InputDecoration(
              labelText: 'Lý do đối soát (Bắt buộc theo QT06)',
              hintText: 'VD: Áp dụng ROUND 0.1 theo BM05a hoặc giữ điểm MROUND TongHop_CLO',
              errorText: _validationError,
            ),
          ),
          const SizedBox(height: 14),
          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              key: const Key('reconcile_submit_button'),
              onPressed: _saving ? null : _handleSave,
              icon: const Icon(Icons.check_circle_outline_rounded),
              label: Text(_saving ? 'Đang lưu...' : 'Xác nhận Đối soát'),
            ),
          ),
        ],
      ),
    );
  }
}

class _CompareColumn extends StatelessWidget {
  const _CompareColumn({
    required this.title,
    required this.value,
    required this.sub,
    required this.color,
  });

  final String title;
  final String value;
  final String sub;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: Theme.of(context).textTheme.labelSmall,
          ),
          const SizedBox(height: 2),
          Text(
            value,
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  fontWeight: FontWeight.w800,
                  color: color,
                ),
          ),
          Text(
            sub,
            style: Theme.of(context).textTheme.bodySmall,
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
          ),
        ],
      ),
    );
  }
}
