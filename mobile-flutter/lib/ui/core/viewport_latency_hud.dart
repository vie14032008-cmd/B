import 'dart:ui';

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';

import '../../data/repositories/batch_repository.dart';
import '../../domain/models/viewport_telemetry.dart';

/// Tracks live window dimensions, SafeArea insets, SchedulerBinding frame timings,
/// and API/Isolate latency metrics without locking orientation or polling.
class ViewportTelemetryController extends ChangeNotifier {
  ViewportTelemetryController({required BatchRepository repository})
      : _repository = repository {
    _repository.addListener(_onRepoChanged);
    _attachTimingsCallback();
  }

  final BatchRepository _repository;
  bool _timingsAttached = false;

  ViewportTelemetry _telemetry = const ViewportTelemetry(
    logicalWidth: 390,
    logicalHeight: 844,
    devicePixelRatio: 1.0,
    safeTop: 0,
    safeBottom: 0,
    safeLeft: 0,
    safeRight: 0,
    sizeClass: WindowSizeClass.compact,
  );

  ViewportTelemetry get telemetry => _telemetry;

  void _attachTimingsCallback() {
    if (_timingsAttached) return;
    _timingsAttached = true;
    SchedulerBinding.instance.addTimingsCallback(_onFrameTimings);
  }

  void _onFrameTimings(List<FrameTiming> timings) {
    if (timings.isEmpty) return;
    final latest = timings.last;
    final buildMs = latest.buildDuration.inMicroseconds / 1000.0;
    final rasterMs = latest.rasterDuration.inMicroseconds / 1000.0;

    if ((buildMs - _telemetry.frameBuildMs).abs() > 0.1 ||
        (rasterMs - _telemetry.frameRasterMs).abs() > 0.1) {
      _telemetry = _telemetry.copyWith(
        frameBuildMs: buildMs,
        frameRasterMs: rasterMs,
      );
      // Avoid calling notifyListeners synchronously inside raster callback if locked.
      SchedulerBinding.instance.addPostFrameCallback((_) {
        notifyListeners();
      });
    }
  }

  void _onRepoChanged() {
    _telemetry = _telemetry.copyWith(
      apiProcessTimeMs: _repository.lastProcessTimeMs,
      apiRoundTripMs: _repository.lastRoundTripMs,
      jsonParseMs: _repository.lastJsonParseMs,
      cacheHit304: _repository.lastCacheHit304,
      sseConnected: _repository.sseConnected,
    );
    notifyListeners();
  }

  void updateGeometry({
    required Size windowSize,
    required double devicePixelRatio,
    required EdgeInsets padding,
    required double allocatedWidth,
  }) {
    final sizeClass = WindowSizeClassX.fromWidth(allocatedWidth);
    if (_telemetry.logicalWidth == windowSize.width &&
        _telemetry.logicalHeight == windowSize.height &&
        _telemetry.devicePixelRatio == devicePixelRatio &&
        _telemetry.safeTop == padding.top &&
        _telemetry.safeBottom == padding.bottom &&
        _telemetry.safeLeft == padding.left &&
        _telemetry.safeRight == padding.right &&
        _telemetry.sizeClass == sizeClass) {
      return;
    }

    _telemetry = _telemetry.copyWith(
      logicalWidth: windowSize.width,
      logicalHeight: windowSize.height,
      devicePixelRatio: devicePixelRatio,
      safeTop: padding.top,
      safeBottom: padding.bottom,
      safeLeft: padding.left,
      safeRight: padding.right,
      sizeClass: sizeClass,
      apiProcessTimeMs: _repository.lastProcessTimeMs,
      apiRoundTripMs: _repository.lastRoundTripMs,
      jsonParseMs: _repository.lastJsonParseMs,
      cacheHit304: _repository.lastCacheHit304,
      sseConnected: _repository.sseConnected,
    );
  }

  @override
  void dispose() {
    _repository.removeListener(_onRepoChanged);
    if (_timingsAttached) {
      SchedulerBinding.instance.removeTimingsCallback(_onFrameTimings);
      _timingsAttached = false;
    }
    super.dispose();
  }
}

/// Interactive "Kiểm tra Màn hình & Độ trễ" bottom sheet / modal drawer.
class ViewportLatencyHudSheet extends StatelessWidget {
  const ViewportLatencyHudSheet({
    super.key,
    required this.controller,
    required this.repository,
  });

  final ViewportTelemetryController controller;
  final BatchRepository repository;

  static Future<void> show(
    BuildContext context, {
    required ViewportTelemetryController controller,
    required BatchRepository repository,
  }) {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => ViewportLatencyHudSheet(
        controller: controller,
        repository: repository,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: controller,
      builder: (context, _) {
        final t = controller.telemetry;
        final cs = Theme.of(context).colorScheme;
        final frameOk = t.totalFrameMs <= 16.6;

        return SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Row(
                children: [
                  Icon(Icons.speed_rounded, color: cs.primary),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Kiểm tra Màn hình & Độ trễ (Live HUD)',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.close),
                    onPressed: () => Navigator.of(context).pop(),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: cs.primaryContainer.withValues(alpha: 0.35),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Row(
                  children: [
                    Icon(Icons.devices_rounded, color: cs.primary),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Window Size Class: ${t.sizeClass.label}',
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            'LayoutBuilder + MediaQuery.sizeOf • Không khóa xoay • Không kiểm tra loại phần cứng',
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
              Text(
                '1. Thông số Màn hình thực tế (0ms Layout Delay)',
                style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  _MetricTile(
                    label: 'Logical (dp)',
                    value:
                        '${t.logicalWidth.toStringAsFixed(0)} × ${t.logicalHeight.toStringAsFixed(0)}',
                  ),
                  _MetricTile(
                    label: 'Physical (px)',
                    value: '${t.physicalWidth} × ${t.physicalHeight}',
                  ),
                  _MetricTile(
                    label: 'devicePixelRatio',
                    value: '${t.devicePixelRatio.toStringAsFixed(2)}x',
                  ),
                  _MetricTile(
                    label: 'SafeArea (T/B/L/R)',
                    value:
                        '${t.safeTop.toStringAsFixed(0)}/${t.safeBottom.toStringAsFixed(0)}/${t.safeLeft.toStringAsFixed(0)}/${t.safeRight.toStringAsFixed(0)}',
                  ),
                ],
              ),
              const SizedBox(height: 16),
              Text(
                '2. Hiệu năng Render & Mạng API Gateway',
                style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  _MetricTile(
                    label: 'UI Frame (Build + Raster)',
                    value:
                        '${t.frameBuildMs.toStringAsFixed(2)} + ${t.frameRasterMs.toStringAsFixed(2)} ms',
                    highlight: frameOk ? Colors.green.shade700 : Colors.orange.shade800,
                  ),
                  _MetricTile(
                    label: 'X-Process-Time-Ms',
                    value: '${t.apiProcessTimeMs.toStringAsFixed(2)} ms',
                  ),
                  _MetricTile(
                    label: 'API Round-Trip',
                    value: '${t.apiRoundTripMs.toStringAsFixed(1)} ms',
                  ),
                  _MetricTile(
                    label: 'Isolate JSON Parse',
                    value: '${t.jsonParseMs.toStringAsFixed(2)} ms',
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  Chip(
                    avatar: Icon(
                      t.isGzip ? Icons.compress : Icons.raw_on,
                      size: 16,
                    ),
                    label: const Text('GZip + ?view=mobile'),
                  ),
                  Chip(
                    avatar: Icon(
                      t.cacheHit304 ? Icons.cached : Icons.cloud_done_outlined,
                      size: 16,
                    ),
                    label: Text(t.cacheHit304 ? 'ETag 304 Cache Hit' : 'ETag Active'),
                  ),
                  Chip(
                    avatar: Icon(
                      t.sseConnected ? Icons.bolt : Icons.offline_bolt_outlined,
                      size: 16,
                      color: t.sseConnected ? Colors.green.shade700 : null,
                    ),
                    label: Text(
                      t.sseConnected
                          ? 'SSE Sync Connected'
                          : (repository.useLiveGateway ? 'SSE Reconnecting' : 'Offline Snapshot'),
                    ),
                  ),
                ],
              ),
            ],
          ),
        );
      },
    );
  }
}

class _MetricTile extends StatelessWidget {
  const _MetricTile({
    required this.label,
    required this.value,
    this.highlight,
  });

  final String label;
  final String value;
  final Color? highlight;

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(minWidth: 145),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: const Color(0xFFF6F8FC),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: Theme.of(context).colorScheme.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            label,
            style: Theme.of(context).textTheme.labelSmall?.copyWith(
                  color: Theme.of(context).colorScheme.onSurfaceVariant,
                ),
          ),
          const SizedBox(height: 2),
          Text(
            value,
            style: Theme.of(context).textTheme.titleSmall?.copyWith(
                  fontWeight: FontWeight.w700,
                  color: highlight,
                ),
          ),
        ],
      ),
    );
  }
}
