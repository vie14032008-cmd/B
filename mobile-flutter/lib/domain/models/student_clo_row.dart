import 'package:flutter/foundation.dart';

/// Student CLO evaluation row with source traceability & Excel vs App reconciliation state.
@immutable
class StudentCloRow {
  const StudentCloRow({
    required this.studentId,
    required this.fullName,
    required this.rawScores,
    required this.cloScores,
    required this.cloPassed,
    required this.calcQt,
    required this.calcCk,
    required this.calcTotal,
    required this.calcTotalMround,
    required this.letterGrade,
    this.excelQt,
    this.excelCk,
    this.excelTotal,
    this.isAbsent = false,
    this.hasDiscrepancy = false,
    this.discrepancyNote = '',
    this.sourceCellTrace = const {},
    this.reconciledSource,
    this.reconciledReason,
    this.reconciledValue,
  });

  final String studentId;
  final String fullName;
  final Map<String, double?> rawScores;
  final Map<String, double> cloScores;
  final Map<String, bool> cloPassed;
  final double calcQt;
  final double calcCk;
  final double calcTotal;
  final double calcTotalMround;
  final String letterGrade;
  final double? excelQt;
  final double? excelCk;
  final double? excelTotal;
  final bool isAbsent;
  final bool hasDiscrepancy;
  final String discrepancyNote;
  final Map<String, String> sourceCellTrace;
  final String? reconciledSource; // 'app' | 'excel' | 'custom'
  final String? reconciledReason;
  final double? reconciledValue;

  bool get isReconciled =>
      reconciledSource != null && (reconciledReason?.trim().isNotEmpty ?? false);

  double get effectiveTotal => reconciledValue ?? calcTotal;

  double get deltaVsExcel {
    final target = excelTotal ?? excelQt;
    if (target == null) return 0.0;
    return calcTotal - target;
  }

  StudentCloRow copyWith({
    String? reconciledSource,
    String? reconciledReason,
    double? reconciledValue,
    bool? hasDiscrepancy,
    String? discrepancyNote,
  }) {
    return StudentCloRow(
      studentId: studentId,
      fullName: fullName,
      rawScores: rawScores,
      cloScores: cloScores,
      cloPassed: cloPassed,
      calcQt: calcQt,
      calcCk: calcCk,
      calcTotal: calcTotal,
      calcTotalMround: calcTotalMround,
      letterGrade: letterGrade,
      excelQt: excelQt,
      excelCk: excelCk,
      excelTotal: excelTotal,
      isAbsent: isAbsent,
      hasDiscrepancy: hasDiscrepancy ?? this.hasDiscrepancy,
      discrepancyNote: discrepancyNote ?? this.discrepancyNote,
      sourceCellTrace: sourceCellTrace,
      reconciledSource: reconciledSource ?? this.reconciledSource,
      reconciledReason: reconciledReason ?? this.reconciledReason,
      reconciledValue: reconciledValue ?? this.reconciledValue,
    );
  }

  factory StudentCloRow.fromJson(Map<String, dynamic> json) {
    final raw = (json['raw_scores'] as Map<String, dynamic>? ?? {}).map(
      (k, v) => MapEntry(k, (v as num?)?.toDouble()),
    );
    final clos = (json['clo_scores'] as Map<String, dynamic>? ?? {}).map(
      (k, v) => MapEntry(k, (v as num?)?.toDouble() ?? 0.0),
    );
    final passed = (json['clo_passed'] as Map<String, dynamic>? ?? {}).map(
      (k, v) => MapEntry(k, v == true),
    );
    final trace = (json['source_cell_trace'] as Map<String, dynamic>? ??
            json['source_cells'] as Map<String, dynamic>? ??
            {})
        .map(
      (k, v) => MapEntry(k, v.toString()),
    );
    final diffFields = (json['discrepancy_fields'] as List<dynamic>? ?? [])
        .map((e) => e.toString())
        .toList();
    final rawNote = json['discrepancy_note']?.toString() ?? '';

    return StudentCloRow(
      studentId: json['student_id']?.toString() ?? '',
      fullName: json['full_name']?.toString() ?? '',
      rawScores: raw,
      cloScores: clos,
      cloPassed: passed,
      calcQt: (json['calc_qt'] as num?)?.toDouble() ?? 0.0,
      calcCk: (json['calc_ck'] as num?)?.toDouble() ?? 0.0,
      calcTotal: (json['calc_total'] as num?)?.toDouble() ?? 0.0,
      calcTotalMround: (json['calc_total_mround'] as num?)?.toDouble() ??
          (json['calc_total'] as num?)?.toDouble() ??
          0.0,
      letterGrade: json['letter_grade']?.toString() ?? 'F',
      excelQt: (json['excel_qt'] as num?)?.toDouble(),
      excelCk: (json['excel_ck'] as num?)?.toDouble(),
      excelTotal: (json['excel_total'] as num?)?.toDouble(),
      isAbsent: json['is_absent'] == true,
      hasDiscrepancy: json['has_discrepancy'] == true,
      discrepancyNote: rawNote.isNotEmpty
          ? rawNote
          : (diffFields.isNotEmpty ? 'Chênh lệch: ${diffFields.join(", ")}' : ''),
      sourceCellTrace: trace,
      reconciledSource: json['reconciled_source']?.toString(),
      reconciledReason: json['reconciled_reason']?.toString(),
      reconciledValue: (json['reconciled_value'] as num?)?.toDouble(),
    );
  }
}
