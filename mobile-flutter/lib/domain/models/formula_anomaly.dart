import 'package:flutter/foundation.dart';

/// Formula or structural workbook anomaly caught during ingestion (`data_only=False`).
@immutable
class FormulaAnomaly {
  const FormulaAnomaly({
    required this.code,
    required this.severity,
    required this.sheetName,
    required this.cellRef,
    required this.expectedFormula,
    required this.actualFormula,
    required this.message,
  });

  final String code; // e.g. FORMULA_ANOMALY, HEADER_COPY_PASTE
  final String severity; // 'critical' | 'warning' | 'info'
  final String sheetName;
  final String cellRef;
  final String expectedFormula;
  final String actualFormula;
  final String message;

  bool get isCritical => severity.toLowerCase() == 'critical';

  factory FormulaAnomaly.fromJson(Map<String, dynamic> json) {
    return FormulaAnomaly(
      code: json['code']?.toString() ?? 'FORMULA_ANOMALY',
      severity: json['severity']?.toString() ?? 'warning',
      sheetName:
          json['sheet_name']?.toString() ?? json['sheet']?.toString() ?? '',
      cellRef: json['cell_ref']?.toString() ?? json['cell']?.toString() ?? '',
      expectedFormula: json['expected_formula']?.toString() ?? '',
      actualFormula:
          json['actual_formula']?.toString() ?? json['formula']?.toString() ?? '',
      message: json['message']?.toString() ?? '',
    );
  }
}
