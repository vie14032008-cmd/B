import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../domain/models/models.dart';
import '../services/api_gateway_service.dart';
import '../services/offline_demo_service.dart';

/// Mandatory validation result for QT06 reconciliation decisions.
@immutable
class ReconciliationValidation {
  const ReconciliationValidation({required this.isValid, this.errorMessage});

  final bool isValid;
  final String? errorMessage;
}

/// Single source of truth for Courses, Batches, Reconciliation, and AI Auditor.
/// Implements Stale-While-Revalidate (SWR) caching + seamless Online/Offline fallback.
class BatchRepository extends ChangeNotifier {
  BatchRepository({
    required ApiGatewayService apiGateway,
    OfflineDemoService? offlineDemo,
  })  : _api = apiGateway,
        _offline = offlineDemo ?? const OfflineDemoService() {
    _seedOfflineCache();
  }

  final ApiGatewayService _api;
  final OfflineDemoService _offline;

  bool _useLiveGateway = false;
  bool get useLiveGateway => _useLiveGateway;
  String get gatewayUrl => _api.baseUrl;

  String? _lastGatewayNotice;
  String? get lastGatewayNotice => _lastGatewayNotice;

  final Map<String, BatchDetail> _batchCache = {};
  List<CourseConfig> _courses = const [];
  List<CourseConfig> get courses => _courses;

  // Latest API / Isolate telemetry
  double _lastProcessTimeMs = 0.0;
  double _lastRoundTripMs = 0.0;
  double _lastJsonParseMs = 0.0;
  bool _lastCacheHit304 = false;
  bool _sseConnected = false;

  double get lastProcessTimeMs => _lastProcessTimeMs;
  double get lastRoundTripMs => _lastRoundTripMs;
  double get lastJsonParseMs => _lastJsonParseMs;
  bool get lastCacheHit304 => _lastCacheHit304;
  bool get sseConnected => _sseConnected;

  StreamSubscription<SseSyncEvent>? _sseSub;

  void _seedOfflineCache() {
    _courses = _offline.getCourses();
    for (final batch in _offline.getAllDemoBatches()) {
      _batchCache[batch.courseCode] = batch;
      _batchCache[batch.batchId] = batch;
    }
  }

  List<BatchDetail> get cachedBatches {
    final seen = <String>{};
    final result = <BatchDetail>[];
    for (final b in _batchCache.values) {
      if (seen.add(b.batchId)) {
        result.add(b);
      }
    }
    return result;
  }

  Future<void> _ensureAuthenticated() async {
    if (_api.isAuthenticated) return;
    await _api.login('admin', 'admin1234');
  }

  Future<void> setGatewayMode({
    required bool live,
    String? customUrl,
  }) async {
    _useLiveGateway = live;
    if (customUrl != null && customUrl.trim().isNotEmpty) {
      _api.updateBaseUrl(customUrl);
    }
    _lastGatewayNotice = null;
    if (live) {
      try {
        await _ensureAuthenticated();
      } catch (_) {
        // Fallback smoothly when gateway is offline.
      }
      _startSse();
    } else {
      await _stopSse();
    }
    notifyListeners();
  }

  void _startSse() {
    _sseSub?.cancel();
    _sseSub = _api.connectSse().listen(
      (event) {
        _sseConnected = true;
        if (event.batchId.isNotEmpty) {
          getBatchDetail(event.batchId, forceRefresh: true);
        }
        notifyListeners();
      },
      onError: (_) {
        _sseConnected = false;
        notifyListeners();
      },
      onDone: () {
        _sseConnected = false;
        notifyListeners();
      },
    );
  }

  Future<void> _stopSse() async {
    await _sseSub?.cancel();
    _sseSub = null;
    _sseConnected = false;
  }

  void _recordMetrics<T>(ApiCallResult<T> res) {
    _lastProcessTimeMs = res.processTimeMs;
    _lastRoundTripMs = res.roundTripMs;
    _lastJsonParseMs = res.jsonParseMs;
    _lastCacheHit304 = res.cacheHit304;
  }

  /// Stale-While-Revalidate for Course List.
  Future<List<CourseConfig>> getCourses() async {
    if (_courses.isEmpty) {
      _courses = _offline.getCourses();
    }
    if (!_useLiveGateway) {
      return _courses;
    }
    try {
      final res = await _api.fetchCourses();
      _recordMetrics(res);
      if (res.data.isNotEmpty) {
        _courses = res.data;
        _lastGatewayNotice = null;
        notifyListeners();
      }
    } catch (_) {
      _lastGatewayNotice = 'Gateway offline — đang dùng cấu hình Offline Snapshot';
      notifyListeners();
    }
    return _courses;
  }

  /// Loads or triggers a demo batch for a course (`CMP6086`, `COS120`, `COS321`, `CMP1048`).
  Future<BatchDetail> loadCourseDemoBatch(String courseCode) async {
    final code = courseCode.toUpperCase();
    final stale = _batchCache[code] ?? _offline.getDemoBatch(code);
    _batchCache[code] = stale;
    _batchCache[stale.batchId] = stale;

    if (!_useLiveGateway) {
      _lastProcessTimeMs = 0.4;
      _lastRoundTripMs = 1.2;
      _lastJsonParseMs = 0.3;
      _lastCacheHit304 = false;
      notifyListeners();
      return stale;
    }

    try {
      await _ensureAuthenticated();
      final res = await _api.triggerDemoBatch(code);
      _recordMetrics(res);
      _batchCache[code] = res.data;
      _batchCache[res.data.batchId] = res.data;
      _lastGatewayNotice = null;
      notifyListeners();
      return res.data;
    } catch (_) {
      _lastGatewayNotice =
          'Không kết nối được Gateway (${_api.baseUrl}) — fallback sang Snapshot Offline $code';
      notifyListeners();
      return stale;
    }
  }

  /// Stale-While-Revalidate batch detail lookup.
  Future<BatchDetail> getBatchDetail(
    String batchIdOrCourse, {
    bool forceRefresh = false,
  }) async {
    final cached = _batchCache[batchIdOrCourse] ??
        _offline.getDemoBatch(batchIdOrCourse);

    if (!_useLiveGateway && !forceRefresh) {
      return cached;
    }

    if (_useLiveGateway) {
      try {
        await _ensureAuthenticated();
        final res = await _api.fetchBatchDetail(cached.batchId);
        _recordMetrics(res);
        _batchCache[res.data.batchId] = res.data;
        _batchCache[res.data.courseCode] = res.data;
        _lastGatewayNotice = null;
        notifyListeners();
        return res.data;
      } catch (_) {
        _lastGatewayNotice =
            'Gateway không phản hồi — giữ dữ liệu cached (${cached.courseCode})';
        notifyListeners();
      }
    }
    return cached;
  }

  /// Validates mandatory reconciliation reason (QT06 audit requirement).
  static ReconciliationValidation validateReconciliation({
    required String chosenSource,
    required String reason,
    double? customValue,
  }) {
    final trimmed = reason.trim();
    if (trimmed.isEmpty) {
      return const ReconciliationValidation(
        isValid: false,
        errorMessage: 'Bắt buộc nhập lý do đối soát (QT06 Audit Trail).',
      );
    }
    if (trimmed.length < 4) {
      return const ReconciliationValidation(
        isValid: false,
        errorMessage: 'Lý do đối soát cần tối thiểu 4 ký tự rõ ràng.',
      );
    }
    if (chosenSource == 'custom' &&
        (customValue == null || customValue < 0.0 || customValue > 10.0)) {
      return const ReconciliationValidation(
        isValid: false,
        errorMessage: 'Điểm tùy chỉnh phải nằm trong khoảng 0.0 – 10.0.',
      );
    }
    return const ReconciliationValidation(isValid: true);
  }

  /// Reconciles one student's App vs Excel discrepancy and updates repository cache.
  Future<BatchDetail> reconcileStudent({
    required String batchId,
    required String studentId,
    required String chosenSource, // 'app' | 'excel' | 'custom'
    required String reason,
    double? customValue,
  }) async {
    final validation = validateReconciliation(
      chosenSource: chosenSource,
      reason: reason,
      customValue: customValue,
    );
    if (!validation.isValid) {
      throw ArgumentError(validation.errorMessage);
    }

    final current = _batchCache[batchId] ?? _offline.getDemoBatch('CMP6086');
    final updatedStudents = current.students.map((s) {
      if (s.studentId != studentId) return s;
      final double resolvedValue;
      if (chosenSource == 'excel') {
        resolvedValue = s.excelTotal ?? s.excelQt ?? s.calcTotal;
      } else if (chosenSource == 'custom' && customValue != null) {
        resolvedValue = customValue;
      } else {
        resolvedValue = s.calcTotal;
      }
      return s.copyWith(
        reconciledSource: chosenSource,
        reconciledReason: reason.trim(),
        reconciledValue: resolvedValue,
      );
    }).toList();

    final updatedBatch = current.copyWith(
      students: updatedStudents,
      updatedAtLabel: 'Đã đối soát $studentId',
    );
    _batchCache[updatedBatch.batchId] = updatedBatch;
    _batchCache[updatedBatch.courseCode] = updatedBatch;

    if (_useLiveGateway) {
      try {
        await _ensureAuthenticated();
        final res = await _api.reconcileStudent(
          batchId: batchId,
          studentId: studentId,
          fieldName: 'HP',
          chosenSource: chosenSource,
          customValue: customValue,
          reason: reason.trim(),
        );
        _recordMetrics(res);
      } catch (_) {
        _lastGatewayNotice =
            'Đã lưu đối soát cục bộ (Gateway tạm offline)';
      }
    }

    notifyListeners();
    return updatedBatch;
  }

  /// Finalizes batch once discrepancies are reviewed.
  Future<BatchDetail> finalizeBatch(String batchId) async {
    final current = _batchCache[batchId] ?? _offline.getDemoBatch('CMP6086');
    final finalized = current.copyWith(
      status: 'finalized',
      updatedAtLabel: 'Đã chốt điểm QT06',
    );
    _batchCache[finalized.batchId] = finalized;
    _batchCache[finalized.courseCode] = finalized;

    if (_useLiveGateway) {
      try {
        await _ensureAuthenticated();
        final res = await _api.finalizeBatch(batchId);
        _recordMetrics(res);
      } catch (_) {
        _lastGatewayNotice = 'Đã chốt cục bộ (Gateway tạm offline)';
      }
    }

    notifyListeners();
    return finalized;
  }

  /// Persists or updates a dynamic course preset on Gateway and refreshes course list.
  Future<CourseConfig> saveCoursePreset(CourseConfig config) async {
    final idx = _courses.indexWhere((c) => c.courseCode == config.courseCode);
    if (idx >= 0) {
      _courses[idx] = config;
    } else {
      _courses.add(config);
    }

    var saved = config;
    if (_useLiveGateway) {
      try {
        await _ensureAuthenticated();
        final res = await _api.saveCoursePreset(config);
        _recordMetrics(res);
        saved = res.data;
        await getCourses();
      } catch (_) {
        _lastGatewayNotice = 'Đã lưu cấu hình môn cục bộ (Gateway tạm offline)';
      }
    }
    notifyListeners();
    return saved;
  }

  /// Re-computes an existing batch against updated course CLO/weight rules.
  Future<BatchDetail> recalculateBatch(
    String batchId, {
    CourseConfig? preset,
  }) async {
    var current = _batchCache[batchId] ?? _offline.getDemoBatch('CMP6086');
    if (_useLiveGateway) {
      try {
        await _ensureAuthenticated();
        final res = await _api.recalculateBatch(batchId, preset: preset);
        _recordMetrics(res);
        current = res.data;
        _batchCache[current.batchId] = current;
        _batchCache[current.courseCode] = current;
      } catch (_) {
        _lastGatewayNotice = 'Không thể tính lại từ xa (Gateway tạm offline)';
      }
    }
    notifyListeners();
    return current;
  }

  /// Queries QT06 AI Auditor (Live Gateway -> fallback to deterministic local auditor).
  Future<AgentMessage> askAgent({
    required String question,
    BatchDetail? activeBatch,
  }) async {
    if (_useLiveGateway) {
      try {
        await _ensureAuthenticated();
        final res = await _api.askAgent(
          question: question,
          batchId: activeBatch?.batchId,
          courseCode: activeBatch?.courseCode,
        );
        _recordMetrics(res);
        notifyListeners();
        return res.data;
      } catch (_) {
        _lastGatewayNotice = 'Agent Gateway offline — dùng QT06 Local Auditor';
      }
    }
    notifyListeners();
    return _offline.answerOffline(
      question: question,
      activeBatch: activeBatch,
    );
  }

  @override
  void dispose() {
    _sseSub?.cancel();
    super.dispose();
  }
}
