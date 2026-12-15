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
            'Xin chào! Tôi là Trợ lý Kiểm toán QT06 HUTECH. Hãy chọn tác vụ nhanh theo vai trò của bạn hoặc nhập câu hỏi về công thức Excel, đối soát làm tròn, soạn nhận xét cải tiến Sổ theo dõi / BM06, hoặc tổng hợp tiến độ CĐR.',
        timestamp: DateTime.now(),
        toolTraces: const ['qt06_auditor_ready'],
        isFromOffline: true,
      ),
    ];
    _repository.addListener(_onRepoChanged);
  }

  final BatchRepository _repository;

  AuthUser? get currentUser => _repository.currentUser;

  void _onRepoChanged() {
    notifyListeners();
  }

  @override
  void dispose() {
    _repository.removeListener(_onRepoChanged);
    super.dispose();
  }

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
