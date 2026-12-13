import 'package:flutter/foundation.dart';

/// Chat message and tool trace entry for QT06 AI Auditor.
@immutable
class AgentMessage {
  const AgentMessage({
    required this.id,
    required this.isUser,
    required this.text,
    required this.timestamp,
    this.toolTraces = const [],
    this.isFromOffline = false,
  });

  final String id;
  final bool isUser;
  final String text;
  final DateTime timestamp;
  final List<String> toolTraces;
  final bool isFromOffline;
}
