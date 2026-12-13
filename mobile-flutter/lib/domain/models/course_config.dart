import 'package:flutter/foundation.dart';

/// Immutable assessment criterion rule for a QT06 course.
@immutable
class AssessmentCriterion {
  const AssessmentCriterion({
    required this.code,
    required this.label,
    required this.phase,
    required this.weight,
    required this.cloTargets,
  });

  final String code;
  final String label;
  final String phase; // 'QT' | 'CK'
  final double weight;
  final Map<String, double> cloTargets;

  factory AssessmentCriterion.fromJson(Map<String, dynamic> json) {
    final rawTargets = (json['clo_targets'] as Map<String, dynamic>?) ??
        (json['clo_splits'] as Map<String, dynamic>?) ??
        {};
    return AssessmentCriterion(
      code: json['code']?.toString() ?? json['key']?.toString() ?? '',
      label: json['label']?.toString() ?? '',
      phase: json['phase']?.toString() ?? json['component']?.toString() ?? 'QT',
      weight: (json['weight'] as num?)?.toDouble() ??
          (json['weight_hp'] as num?)?.toDouble() ??
          0.0,
      cloTargets: rawTargets.map(
        (key, value) => MapEntry(key, (value as num).toDouble()),
      ),
    );
  }

  Map<String, dynamic> toBackendJson({
    double qtRatio = 0.5,
    double ckRatio = 0.5,
  }) {
    final comp = phase == 'CK' ? ckRatio : qtRatio;
    final rawInComp = comp > 0 ? (weight / comp) : weight;
    final clampedInComp = rawInComp.clamp(0.0, 1.0).toDouble();
    return {
      'key': code,
      'label': label,
      'component': phase,
      'weight_hp': weight,
      'weight_in_component': double.parse(clampedInComp.toStringAsFixed(6)),
      'max_raw': 10.0,
      'scoring_mode': 'weighted_10',
      'clo_splits': cloTargets,
    };
  }
}

/// Immutable CLO definition and PLO/PI mapping for a course.
@immutable
class CloDefinition {
  const CloDefinition({
    required this.cloCode,
    required this.weight,
    required this.maxPoint,
    required this.description,
    this.ploCode = '',
    this.piCode = '',
  });

  final String cloCode;
  final double weight;
  final double maxPoint;
  final String description;
  final String ploCode;
  final String piCode;

  factory CloDefinition.fromJson(String code, Map<String, dynamic> json) {
    return CloDefinition(
      cloCode: json['code']?.toString() ?? code,
      weight: (json['weight'] as num?)?.toDouble() ?? 0.0,
      maxPoint: (json['max_point'] as num?)?.toDouble() ?? 10.0,
      description: json['description']?.toString() ?? '',
      ploCode: json['plo_code']?.toString() ?? json['plo']?.toString() ?? '',
      piCode: json['pi_code']?.toString() ?? json['pi']?.toString() ?? '',
    );
  }

  Map<String, dynamic> toBackendJson() => {
        'code': cloCode,
        'description': description,
        'weight': weight,
        'max_point': maxPoint,
        'plo': ploCode,
        'pi': piCode,
      };
}

/// Immutable QT06 course configuration preset.
@immutable
class CourseConfig {
  const CourseConfig({
    required this.courseCode,
    required this.courseName,
    required this.version,
    required this.qtRatio,
    required this.ckRatio,
    required this.roundingMode,
    required this.individualThreshold,
    required this.classThreshold,
    required this.cloDefinitions,
    required this.criteria,
    required this.notes,
  });

  final String courseCode;
  final String courseName;
  final String version;
  final double qtRatio;
  final double ckRatio;
  final String roundingMode;
  final double individualThreshold;
  final double classThreshold;
  final List<CloDefinition> cloDefinitions;
  final List<AssessmentCriterion> criteria;
  final String notes;

  int get cloCount => cloDefinitions.length;

  factory CourseConfig.fromJson(Map<String, dynamic> json) {
    final List<CloDefinition> defs;
    if (json['clos'] is List) {
      defs = (json['clos'] as List<dynamic>)
          .whereType<Map<String, dynamic>>()
          .map((item) => CloDefinition.fromJson(item['code']?.toString() ?? 'CLO', item))
          .toList();
    } else {
      final cloMap = (json['clo_definitions'] as Map<String, dynamic>?) ?? {};
      defs = cloMap.entries
          .map((e) => CloDefinition.fromJson(
                e.key,
                (e.value as Map<String, dynamic>?) ?? const {},
              ))
          .toList();
    }

    final criteriaList = (json['criteria'] as List<dynamic>? ?? [])
        .whereType<Map<String, dynamic>>()
        .map(AssessmentCriterion.fromJson)
        .toList();

    final rawNotes = json['notes'];
    final notesText = rawNotes is List
        ? rawNotes.map((e) => e.toString()).join(' • ')
        : (rawNotes?.toString() ?? '');

    return CourseConfig(
      courseCode: json['course_code']?.toString() ??
          json['code']?.toString() ??
          'UNKNOWN',
      courseName: json['course_name']?.toString() ??
          json['name']?.toString() ??
          '',
      version: json['version']?.toString() ?? '2026.1',
      qtRatio: (json['qt_ratio'] as num?)?.toDouble() ??
          (json['qt_weight'] as num?)?.toDouble() ??
          0.5,
      ckRatio: (json['ck_ratio'] as num?)?.toDouble() ??
          (json['ck_weight'] as num?)?.toDouble() ??
          0.5,
      roundingMode: json['rounding_mode']?.toString() ?? 'round_0.1',
      individualThreshold:
          (json['individual_threshold'] as num?)?.toDouble() ?? 0.60,
      classThreshold: (json['class_threshold'] as num?)?.toDouble() ?? 0.70,
      cloDefinitions: defs,
      criteria: criteriaList,
      notes: notesText,
    );
  }

  Map<String, dynamic> toBackendJson() => {
        'code': courseCode,
        'name': courseName,
        'version': version,
        'qt_weight': qtRatio,
        'ck_weight': ckRatio,
        'has_ck': ckRatio > 0.001,
        'rounding_mode':
            roundingMode == 'mround_0.5' ? 'mround_0.5' : 'round_0.1',
        'individual_threshold': individualThreshold,
        'class_threshold': classThreshold,
        'clos': cloDefinitions.map((c) => c.toBackendJson()).toList(),
        'criteria': criteria
            .map((c) => c.toBackendJson(qtRatio: qtRatio, ckRatio: ckRatio))
            .toList(),
        'notes': notes.isEmpty ? <String>[] : <String>[notes],
      };
}
