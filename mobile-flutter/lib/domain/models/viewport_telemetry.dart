import 'package:flutter/foundation.dart';

/// Material 3 Window Size Class derived strictly from allocated window width.
enum WindowSizeClass {
  compact, // < 600 dp
  medium, // 600 .. 839 dp
  expanded, // >= 840 dp
}

extension WindowSizeClassX on WindowSizeClass {
  String get label {
    switch (this) {
      case WindowSizeClass.compact:
        return 'Compact (< 600 dp)';
      case WindowSizeClass.medium:
        return 'Medium (600–839 dp)';
      case WindowSizeClass.expanded:
        return 'Expanded (>= 840 dp)';
    }
  }

  static WindowSizeClass fromWidth(double width) {
    if (width < 600.0) return WindowSizeClass.compact;
    if (width < 840.0) return WindowSizeClass.medium;
    return WindowSizeClass.expanded;
  }
}

/// Live viewport geometry, SafeArea insets, UI frame timings, and API/Isolate latency telemetry.
@immutable
class ViewportTelemetry {
  const ViewportTelemetry({
    required this.logicalWidth,
    required this.logicalHeight,
    required this.devicePixelRatio,
    required this.safeTop,
    required this.safeBottom,
    required this.safeLeft,
    required this.safeRight,
    required this.sizeClass,
    this.frameBuildMs = 0.0,
    this.frameRasterMs = 0.0,
    this.apiProcessTimeMs = 0.0,
    this.apiRoundTripMs = 0.0,
    this.jsonParseMs = 0.0,
    this.cacheHit304 = false,
    this.isGzip = true,
    this.sseConnected = false,
  });

  final double logicalWidth;
  final double logicalHeight;
  final double devicePixelRatio;
  final double safeTop;
  final double safeBottom;
  final double safeLeft;
  final double safeRight;
  final WindowSizeClass sizeClass;
  final double frameBuildMs;
  final double frameRasterMs;
  final double apiProcessTimeMs;
  final double apiRoundTripMs;
  final double jsonParseMs;
  final bool cacheHit304;
  final bool isGzip;
  final bool sseConnected;

  int get physicalWidth => (logicalWidth * devicePixelRatio).round();
  int get physicalHeight => (logicalHeight * devicePixelRatio).round();
  double get totalFrameMs => frameBuildMs + frameRasterMs;

  ViewportTelemetry copyWith({
    double? logicalWidth,
    double? logicalHeight,
    double? devicePixelRatio,
    double? safeTop,
    double? safeBottom,
    double? safeLeft,
    double? safeRight,
    WindowSizeClass? sizeClass,
    double? frameBuildMs,
    double? frameRasterMs,
    double? apiProcessTimeMs,
    double? apiRoundTripMs,
    double? jsonParseMs,
    bool? cacheHit304,
    bool? isGzip,
    bool? sseConnected,
  }) {
    return ViewportTelemetry(
      logicalWidth: logicalWidth ?? this.logicalWidth,
      logicalHeight: logicalHeight ?? this.logicalHeight,
      devicePixelRatio: devicePixelRatio ?? this.devicePixelRatio,
      safeTop: safeTop ?? this.safeTop,
      safeBottom: safeBottom ?? this.safeBottom,
      safeLeft: safeLeft ?? this.safeLeft,
      safeRight: safeRight ?? this.safeRight,
      sizeClass: sizeClass ?? this.sizeClass,
      frameBuildMs: frameBuildMs ?? this.frameBuildMs,
      frameRasterMs: frameRasterMs ?? this.frameRasterMs,
      apiProcessTimeMs: apiProcessTimeMs ?? this.apiProcessTimeMs,
      apiRoundTripMs: apiRoundTripMs ?? this.apiRoundTripMs,
      jsonParseMs: jsonParseMs ?? this.jsonParseMs,
      cacheHit304: cacheHit304 ?? this.cacheHit304,
      isGzip: isGzip ?? this.isGzip,
      sseConnected: sseConnected ?? this.sseConnected,
    );
  }
}
