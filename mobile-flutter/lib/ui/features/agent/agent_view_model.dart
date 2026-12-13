import 'package:flutter/foundation.dart';

import '../../../data/repositories/batch_repository.dart';
import '../../../domain/models/models.dart';

/// ViewModel for the QT06 AI Auditor chat console.
class AgentViewModel extends ChangeNotifier {
  AgentViewModel({required BatchRepository repository})
      : _repository = repository {
    _messages = [
      AgentMessage(
        id: 'welcome',
        isUser: false,
        text:
            'Xin chào! Tôi là Trợ lý Kiểm toán QT06. Hãy chọn câu hỏi nhanh hoặc nhập thắc mắc về lỗi công thức Excel (vd: L10 COS321), chênh lệch làm tròn ROUND/MROUND, hoặc mức đạt CLO >=70%.',
        timestamp: DateTime.now(),
        toolTraces: const ['qt06_auditor_ready'],
        isFromOffline: true,
      ),
    ];
  }

  final BatchRepository _repository;

  List<AgentMessage> _messages = const [];
  List<AgentMessage> get messages => _messages;

  bool _isSending = false;
  bool get isSending => _isSending;

  Future<void> askQuestion(String question, {BatchDetail? activeBatch}) async {
    final trimmed = question.trim();
    if (trimmed.isEmpty) return;

    final userMsg = AgentMessage(
      id: 'user-${DateTime.now().microsecondsSinceEpoch}',
      isUser: true,
      text: trimmed,
      timestamp: DateTime.now(),
    );
    _messages = [..._messages, userMsg];
    _isSending = true;
    notifyListeners();

    try {
      final reply = await _repository.askAgent(
        question: trimmed,
        activeBatch: activeBatch,
      );
      _messages = [..._messages, reply];
    } finally {
      _isSending = false;
      notifyListeners();
    }
  }
}
