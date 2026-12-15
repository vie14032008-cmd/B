import 'package:flutter/foundation.dart';

import 'clo_summary.dart';
import 'formula_anomaly.dart';
import 'student_clo_row.dart';

/// Complete assessment batch detail with CLO summaries, anomalies, and student rows.
@immutable
class BatchDetail {
  const BatchDetail({
    required this.batchId,
    required this.courseCode,
    required this.courseName,
    required this.classCode,
    required this.semester,
    required this.sourceFilename,
    required this.status,
    required this.totalStudents,
    required this.discrepancyCount,
    required this.absentCount,
    required this.cloSummaries,
    required this.anomalies,
    required this.students,
    required this.gradeDistribution,
    this.etag,
    this.isFromOfflineSnapshot = false,
    this.updatedAtLabel = '',
    this.ownerUsername = 'gv_cmp6086',
    this.departmentCode = 'BM_KHDL',
    this.facultyCode = 'CNTT',
  });

  final String batchId;
  final String courseCode;
  final String courseName;
  final String classCode;
  final String semester;
  final String sourceFilename;
  final String status; // 'draft' | 'reconciling' | 'finalized'
  final int totalStudents;
  final int discrepancyCount;
  final int absentCount;
  final List<CloSummary> cloSummaries;
  final List<FormulaAnomaly> anomalies;
  final List<StudentCloRow> students;
  final Map<String, int> gradeDistribution;
  final String? etag;
  final bool isFromOfflineSnapshot;
  final String updatedAtLabel;
  final String ownerUsername;
  final String departmentCode;
  final String facultyCode;

  bool get isFinalized => status == 'finalized';

  int get unresolvedDiscrepancyCount =>
      students.where((s) => s.hasDiscrepancy && !s.isReconciled).length;

  BatchDetail copyWith({
    String? status,
    List<StudentCloRow>? students,
    int? discrepancyCount,
    String? etag,
    bool? isFromOfflineSnapshot,
    String? updatedAtLabel,
    String? ownerUsername,
    String? departmentCode,
    String? facultyCode,
  }) {
    return BatchDetail(
      batchId: batchId,
      courseCode: courseCode,
      courseName: courseName,
      classCode: classCode,
      semester: semester,
      sourceFilename: sourceFilename,
      status: status ?? this.status,
      totalStudents: totalStudents,
      discrepancyCount: discrepancyCount ?? this.discrepancyCount,
      absentCount: absentCount,
      cloSummaries: cloSummaries,
      anomalies: anomalies,
      students: students ?? this.students,
      gradeDistribution: gradeDistribution,
      etag: etag ?? this.etag,
      isFromOfflineSnapshot:
          isFromOfflineSnapshot ?? this.isFromOfflineSnapshot,
      updatedAtLabel: updatedAtLabel ?? this.updatedAtLabel,
      ownerUsername: ownerUsername ?? this.ownerUsername,
      departmentCode: departmentCode ?? this.departmentCode,
      facultyCode: facultyCode ?? this.facultyCode,
    );
  }

  factory BatchDetail.fromJson(Map<String, dynamic> json, {String? etag}) {
    final summary = (json['summary'] as Map<String, dynamic>?) ?? const {};
    final List<CloSummary> clos;
    if (json['clo_summaries'] is List) {
      clos = (json['clo_summaries'] as List<dynamic>)
          .whereType<Map<String, dynamic>>()
          .map(CloSummary.fromJson)
          .toList();
    } else if (summary['clos'] is Map<String, dynamic>) {
      clos = (summary['clos'] as Map<String, dynamic>)
          .values
          .whereType<Map<String, dynamic>>()
          .map(CloSummary.fromJson)
          .toList();
    } else {
      clos = const [];
    }

    final anomalies = (json['anomalies'] as List<dynamic>? ?? [])
        .whereType<Map<String, dynamic>>()
        .map(FormulaAnomaly.fromJson)
        .toList();

    final decisionByStudent = <String, Map<String, dynamic>>{};
    for (final dec in (json['decisions'] as List<dynamic>? ?? [])) {
      if (dec is Map<String, dynamic>) {
        final sid = dec['student_id']?.toString() ?? '';
        if (sid.isNotEmpty) {
          decisionByStudent[sid] = dec;
        }
      }
    }

    final rows = (json['students'] as List<dynamic>? ?? [])
        .whereType<Map<String, dynamic>>()
        .map((rowJson) {
      final row = StudentCloRow.fromJson(rowJson);
      final dec = decisionByStudent[row.studentId];
      if (!row.isReconciled && dec != null) {
        return row.copyWith(
          reconciledSource: dec['chosen_source']?.toString(),
          reconciledReason: dec['reason']?.toString(),
          reconciledValue: (dec['chosen_value'] as num?)?.toDouble(),
        );
      }
      return row;
    }).toList();

    final rawGrades = (json['grade_distribution'] as Map<String, dynamic>?) ??
        (summary['grade_distribution'] as Map<String, dynamic>?) ??
        {};
    final grades =
        rawGrades.map((k, v) => MapEntry(k, (v as num?)?.toInt() ?? 0));

    return BatchDetail(
      batchId: json['batch_id']?.toString() ?? json['id']?.toString() ?? '',
      courseCode: json['course_code']?.toString() ?? '',
      courseName: json['course_name']?.toString() ?? '',
      classCode: json['class_code']?.toString() ?? '',
      semester: json['semester']?.toString() ?? '2026-2027',
      sourceFilename: json['source_filename']?.toString() ?? '',
      status: json['status']?.toString() ?? 'reconciling',
      totalStudents: (json['total_students'] as num?)?.toInt() ??
          (json['student_count'] as num?)?.toInt() ??
          (summary['total_students'] as num?)?.toInt() ??
          rows.length,
      discrepancyCount: (json['discrepancy_count'] as num?)?.toInt() ??
          (summary['discrepancy_count'] as num?)?.toInt() ??
          rows.where((r) => r.hasDiscrepancy).length,
      absentCount: (json['absent_count'] as num?)?.toInt() ??
          (summary['absent_count'] as num?)?.toInt() ??
          rows.where((r) => r.isAbsent).length,
      cloSummaries: clos,
      anomalies: anomalies,
      students: rows,
      gradeDistribution: grades,
      etag: etag,
      isFromOfflineSnapshot: false,
      updatedAtLabel: json['updated_at']?.toString() ?? 'Live API',
      ownerUsername: json['owner_username']?.toString() ?? 'gv_cmp6086',
      departmentCode: json['department_code']?.toString() ?? 'BM_KHDL',
      facultyCode: json['faculty_code']?.toString() ?? 'CNTT',
    );
  }
}
