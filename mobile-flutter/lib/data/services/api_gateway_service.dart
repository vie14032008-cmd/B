import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../../domain/models/models.dart';

/// Top-level function executed inside a background Isolate via `compute()`
/// so large 50-100+ student JSON decoding never blocks the UI raster/build frame budget.
Map<String, dynamic> _decodeJsonObjectInIsolate(String rawJson) {
  final decoded = jsonDecode(rawJson);
  if (decoded is Map<String, dynamic>) {
    return decoded;
  }
  return <String, dynamic>{'items': decoded};
}

/// Metrics returned with every API Gateway call.
@immutable
class ApiCallResult<T> {
  const ApiCallResult({
    required this.data,
    required this.processTimeMs,
    required this.roundTripMs,
    required this.jsonParseMs,
    required this.cacheHit304,
    this.etag,
  });

  final T data;
  final double processTimeMs;
  final double roundTripMs;
  final double jsonParseMs;
  final bool cacheHit304;
  final String? etag;
}

/// Live SSE event emitted by `/api/v1/events/stream`.
@immutable
class SseSyncEvent {
  const SseSyncEvent({
    required this.eventType,
    required this.batchId,
    required this.payload,
  });

  final String eventType;
  final String batchId;
  final Map<String, dynamic> payload;
}

/// HTTP Gateway client supporting Android emulator (`10.0.2.2:8000`) & iOS/Web (`127.0.0.1:8000`),
/// GZip compression, ETag/If-None-Match 304 caching, Isolate JSON parsing, and SSE sync.
class ApiGatewayService {
  ApiGatewayService({
    http.Client? client,
    String? baseUrl,
  })  : _client = client ?? http.Client(),
        _baseUrl = baseUrl ?? resolveDefaultBaseUrl();

  final http.Client _client;
  String _baseUrl;
  String? _authToken;
  final Map<String, String> _etagCache = {};
  final Map<String, String> _rawBodyCache = {};

  String get baseUrl => _baseUrl;
  bool get isAuthenticated => _authToken != null && _authToken!.isNotEmpty;

  void updateBaseUrl(String newUrl) {
    final trimmed = newUrl.trim();
    if (trimmed.isNotEmpty) {
      _baseUrl = trimmed.endsWith('/')
          ? trimmed.substring(0, trimmed.length - 1)
          : trimmed;
    }
  }

  /// Resolves host cleanly without `dart:io` so Web, Android, and iOS all compile safely.
  static String resolveDefaultBaseUrl() {
    if (kIsWeb) return 'http://127.0.0.1:8000';
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000';
    }
    return 'http://127.0.0.1:8000';
  }

  Map<String, String> _buildHeaders({
    String? ifNoneMatch,
    bool jsonBody = false,
  }) {
    final headers = <String, String>{
      'Accept': 'application/json',
      'Accept-Encoding': 'gzip',
    };
    if (jsonBody) {
      headers['Content-Type'] = 'application/json';
    }
    if (ifNoneMatch != null && ifNoneMatch.isNotEmpty) {
      headers['If-None-Match'] = ifNoneMatch;
    }
    if (_authToken != null && _authToken!.isNotEmpty) {
      headers['Authorization'] = 'Bearer $_authToken';
    }
    return headers;
  }

  Future<ApiCallResult<Map<String, dynamic>>> _getJson(String path) async {
    final uri = Uri.parse('$_baseUrl$path');
    final sw = Stopwatch()..start();
    final response = await _client
        .get(uri, headers: _buildHeaders(ifNoneMatch: _etagCache[path]))
        .timeout(const Duration(seconds: 4));
    sw.stop();

    final roundTripMs = sw.elapsedMicroseconds / 1000.0;
    final processMs =
        double.tryParse(response.headers['x-process-time-ms'] ?? '') ?? 0.0;

    String rawBody;
    bool cacheHit = false;
    if (response.statusCode == 304 && _rawBodyCache.containsKey(path)) {
      rawBody = _rawBodyCache[path]!;
      cacheHit = true;
    } else if (response.statusCode >= 200 && response.statusCode < 300) {
      rawBody = utf8.decode(response.bodyBytes);
      final etag = response.headers['etag'];
      if (etag != null && etag.isNotEmpty) {
        _etagCache[path] = etag;
        _rawBodyCache[path] = rawBody;
      }
    } else {
      throw Exception('Gateway HTTP ${response.statusCode} on $path');
    }

    final parseSw = Stopwatch()..start();
    final parsed = await compute(_decodeJsonObjectInIsolate, rawBody);
    parseSw.stop();

    return ApiCallResult(
      data: parsed,
      processTimeMs: processMs,
      roundTripMs: roundTripMs,
      jsonParseMs: parseSw.elapsedMicroseconds / 1000.0,
      cacheHit304: cacheHit,
      etag: response.headers['etag'] ?? _etagCache[path],
    );
  }

  Future<ApiCallResult<Map<String, dynamic>>> _postJson(
    String path,
    Map<String, dynamic> body,
  ) async {
    final uri = Uri.parse('$_baseUrl$path');
    final sw = Stopwatch()..start();
    final response = await _client
        .post(
          uri,
          headers: _buildHeaders(jsonBody: true),
          body: jsonEncode(body),
        )
        .timeout(const Duration(seconds: 5));
    sw.stop();

    final roundTripMs = sw.elapsedMicroseconds / 1000.0;
    final processMs =
        double.tryParse(response.headers['x-process-time-ms'] ?? '') ?? 0.0;

    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw Exception('Gateway HTTP ${response.statusCode} on $path');
    }

    final rawBody = utf8.decode(response.bodyBytes);
    final parseSw = Stopwatch()..start();
    final parsed = await compute(_decodeJsonObjectInIsolate, rawBody);
    parseSw.stop();

    return ApiCallResult(
      data: parsed,
      processTimeMs: processMs,
      roundTripMs: roundTripMs,
      jsonParseMs: parseSw.elapsedMicroseconds / 1000.0,
      cacheHit304: false,
      etag: response.headers['etag'],
    );
  }

  Future<bool> login(String username, String password) async {
    final user = await loginWithUser(username, password);
    return user != null;
  }

  Future<AuthUser?> loginWithUser(String username, String password) async {
    final res = await _postJson('/api/v1/auth/login', {
      'username': username,
      'password': password,
    });
    final token = res.data['access_token']?.toString();
    if (token != null && token.isNotEmpty) {
      _authToken = token;
      final userMap = res.data['user'] as Map<String, dynamic>?;
      if (userMap != null) {
        return AuthUser.fromJson(userMap);
      }
      return AuthUser(
        username: username,
        fullName: username,
        role: UserRole.lecturer,
        facultyCode: 'CNTT',
        facultyName: 'Khoa Công nghệ Thông tin',
        departmentCode: 'BM_KHDL',
        departmentName: 'Bộ môn Khoa học dữ liệu & AI',
      );
    }
    return null;
  }

  Future<AuthUser?> registerUser({
    required String username,
    required String password,
    required String fullName,
    String email = '',
    required UserRole role,
    required String facultyCode,
    required String departmentCode,
  }) async {
    final res = await _postJson('/api/v1/auth/register', {
      'username': username,
      'password': password,
      'full_name': fullName,
      if (email.trim().isNotEmpty) 'email': email.trim(),
      'role': role.apiValue,
      'faculty_code': facultyCode,
      'department_code': departmentCode,
    });
    final token = res.data['access_token']?.toString();
    if (token != null && token.isNotEmpty) {
      _authToken = token;
      final userMap = res.data['user'] as Map<String, dynamic>?;
      if (userMap != null) {
        return AuthUser.fromJson(userMap);
      }
    }
    return null;
  }

  void logout() {
    _authToken = null;
    _etagCache.clear();
    _rawBodyCache.clear();
  }

  Future<ApiCallResult<List<CourseConfig>>> fetchCourses() async {
    final res = await _getJson('/api/v1/courses');
    final items = (res.data['courses'] as List<dynamic>? ??
            res.data['items'] as List<dynamic>? ??
            [])
        .whereType<Map<String, dynamic>>()
        .map(CourseConfig.fromJson)
        .toList();
    return ApiCallResult(
      data: items,
      processTimeMs: res.processTimeMs,
      roundTripMs: res.roundTripMs,
      jsonParseMs: res.jsonParseMs,
      cacheHit304: res.cacheHit304,
      etag: res.etag,
    );
  }

  Future<ApiCallResult<List<BatchDetail>>> fetchBatches() async {
    final res = await _getJson('/api/v1/batches?view=mobile');
    final items = (res.data['batches'] as List<dynamic>? ??
            res.data['items'] as List<dynamic>? ??
            [])
        .whereType<Map<String, dynamic>>()
        .map((j) => BatchDetail.fromJson(j, etag: res.etag))
        .toList();
    return ApiCallResult(
      data: items,
      processTimeMs: res.processTimeMs,
      roundTripMs: res.roundTripMs,
      jsonParseMs: res.jsonParseMs,
      cacheHit304: res.cacheHit304,
      etag: res.etag,
    );
  }

  Future<ApiCallResult<BatchDetail>> triggerDemoBatch(String courseCode) async {
    final res = await _postJson('/api/v1/batches/demo/$courseCode', const {});
    final batchMap = (res.data['batch'] as Map<String, dynamic>?) ?? res.data;
    return ApiCallResult(
      data: BatchDetail.fromJson(batchMap, etag: res.etag),
      processTimeMs: res.processTimeMs,
      roundTripMs: res.roundTripMs,
      jsonParseMs: res.jsonParseMs,
      cacheHit304: res.cacheHit304,
      etag: res.etag,
    );
  }

  Future<ApiCallResult<BatchDetail>> fetchBatchDetail(String batchId) async {
    final res = await _getJson('/api/v1/batches/$batchId?view=mobile');
    final batchMap = (res.data['batch'] as Map<String, dynamic>?) ?? res.data;
    return ApiCallResult(
      data: BatchDetail.fromJson(batchMap, etag: res.etag),
      processTimeMs: res.processTimeMs,
      roundTripMs: res.roundTripMs,
      jsonParseMs: res.jsonParseMs,
      cacheHit304: res.cacheHit304,
      etag: res.etag,
    );
  }

  Future<ApiCallResult<Map<String, dynamic>>> reconcileStudent({
    required String batchId,
    required String studentId,
    required String fieldName,
    required String chosenSource,
    double? customValue,
    required String reason,
  }) {
    return _postJson('/api/v1/batches/$batchId/students/$studentId/reconcile', {
      'field_name': fieldName,
      'chosen_source': chosenSource,
      'custom_value': ?customValue,
      'reason': reason,
    });
  }

  Future<ApiCallResult<Map<String, dynamic>>> finalizeBatch(String batchId) {
    return _postJson('/api/v1/batches/$batchId/finalize', const {});
  }

  Future<ApiCallResult<CourseConfig>> saveCoursePreset(
    CourseConfig config,
  ) async {
    final res = await _postJson('/api/v1/courses', config.toBackendJson());
    return ApiCallResult(
      data: CourseConfig.fromJson(res.data),
      processTimeMs: res.processTimeMs,
      roundTripMs: res.roundTripMs,
      jsonParseMs: res.jsonParseMs,
      cacheHit304: res.cacheHit304,
    );
  }

  Future<ApiCallResult<BatchDetail>> recalculateBatch(
    String batchId, {
    CourseConfig? preset,
  }) async {
    final res = await _postJson(
      '/api/v1/batches/$batchId/recalculate',
      preset != null ? preset.toBackendJson() : const {},
    );
    return ApiCallResult(
      data: BatchDetail.fromJson(res.data),
      processTimeMs: res.processTimeMs,
      roundTripMs: res.roundTripMs,
      jsonParseMs: res.jsonParseMs,
      cacheHit304: res.cacheHit304,
    );
  }

  Future<ApiCallResult<AgentMessage>> askAgent({
    required String question,
    String? batchId,
    String? courseCode,
  }) async {
    final parsedBatchId = batchId != null ? int.tryParse(batchId) : null;
    final res = await _postJson('/api/v1/agent/ask', {
      'batch_id': ?parsedBatchId,
      'course_code': ?courseCode,
      'question': question,
    });
    final answer = res.data['answer']?.toString() ??
        res.data['response']?.toString() ??
        '';
    final traces = (res.data['tool_traces'] as List<dynamic>? ?? []).map((e) {
      if (e is Map<String, dynamic>) {
        return e['tool']?.toString() ?? e.toString();
      }
      return e.toString();
    }).toList();
    return ApiCallResult(
      data: AgentMessage(
        id: 'agent-${DateTime.now().microsecondsSinceEpoch}',
        isUser: false,
        text: answer,
        timestamp: DateTime.now(),
        toolTraces: traces,
      ),
      processTimeMs: res.processTimeMs,
      roundTripMs: res.roundTripMs,
      jsonParseMs: res.jsonParseMs,
      cacheHit304: res.cacheHit304,
    );
  }

  /// Opens a lightweight Server-Sent Events stream for cross-device live updates.
  Stream<SseSyncEvent> connectSse() async* {
    final uri = Uri.parse('$_baseUrl/api/v1/events/stream');
    final request = http.Request('GET', uri)
      ..headers.addAll({
        'Accept': 'text/event-stream',
        if (_authToken != null) 'Authorization': 'Bearer $_authToken',
      });

    final response = await _client.send(request).timeout(
          const Duration(seconds: 5),
        );
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw Exception('SSE HTTP ${response.statusCode}');
    }

    String currentEvent = 'message';
    await for (final line
        in response.stream.transform(utf8.decoder).transform(const LineSplitter())) {
      if (line.startsWith('event:')) {
        currentEvent = line.substring(6).trim();
      } else if (line.startsWith('data:')) {
        final raw = line.substring(5).trim();
        if (raw.isEmpty) continue;
        try {
          final parsed = jsonDecode(raw);
          if (parsed is Map<String, dynamic>) {
            yield SseSyncEvent(
              eventType: currentEvent,
              batchId: parsed['batch_id']?.toString() ?? '',
              payload: parsed,
            );
          }
        } catch (_) {
          // Ignore keepalive or non-JSON comment frames.
        }
      }
    }
  }
}
