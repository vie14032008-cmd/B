import 'package:flutter/foundation.dart';

/// Per-CLO class achievement summary against QT06 thresholds (60% student / 70% class).
@immutable
class CloSummary {
  const CloSummary({
    required this.cloCode,
    required this.maxPoint,
    required this.thresholdPoint,
    required this.passedCount,
    required this.totalCount,
    required this.passRate,
    required this.averageScore,
    required this.classTargetRate,
    this.ploMapping = '',
  });

  final String cloCode;
  final double maxPoint;
  final double thresholdPoint;
  final int passedCount;
  final int totalCount;
  final double passRate; // 0.0 .. 1.0
  final double averageScore;
  final double classTargetRate; // default 0.70
  final String ploMapping;

  bool get isAchieved => passRate >= classTargetRate;

  double get gapToTarget => passRate - classTargetRate;

  factory CloSummary.fromJson(Map<String, dynamic> json) {
    final total = (json['total_count'] as num?)?.toInt() ??
        (json['sample_size'] as num?)?.toInt() ??
        0;
    final passed = (json['passed_count'] as num?)?.toInt() ??
        (json['passed'] as num?)?.toInt() ??
        0;
    final rawRate = (json['pass_rate'] as num?)?.toDouble() ??
        (json['rate'] as num?)?.toDouble();
    final computedRate =
        rawRate ?? (total > 0 ? passed / total.toDouble() : 0.0);

    return CloSummary(
      cloCode: json['clo_code']?.toString() ?? 'CLO',
      maxPoint: (json['max_point'] as num?)?.toDouble() ?? 10.0,
      thresholdPoint: (json['threshold_point'] as num?)?.toDouble() ?? 6.0,
      passedCount: passed,
      totalCount: total,
      passRate: computedRate > 1.0 ? computedRate / 100.0 : computedRate,
      averageScore: (json['average_score'] as num?)?.toDouble() ?? 0.0,
      classTargetRate:
          (json['class_target_rate'] as num?)?.toDouble() ?? 0.70,
      ploMapping: json['plo_mapping']?.toString() ?? '',
    );
  }
}
