import 'package:flutter/material.dart';

import '../../../domain/models/models.dart';
import 'agent_view_model.dart';

/// QT06 AI Auditor chat view with quick audit prompts and tool trace badges.
class AgentView extends StatefulWidget {
  const AgentView({
    super.key,
    required this.viewModel,
    required this.activeBatch,
  });

  final AgentViewModel viewModel;
  final BatchDetail? activeBatch;

  @override
  State<AgentView> createState() => _AgentViewState();
}

class _AgentViewState extends State<AgentView> {
  final TextEditingController _inputController = TextEditingController();

  static const List<String> _quickPrompts = [
    'Kiểm tra lỗi công thức L10',
    'Giải thích chênh lệch làm tròn',
    'Kiểm tra mức đạt CLO >=70%',
  ];

  @override
  void dispose() {
    _inputController.dispose();
    super.dispose();
  }

  Future<void> _send([String? preset]) async {
    final text = preset ?? _inputController.text;
    if (text.trim().isEmpty) return;
    if (preset == null) {
      _inputController.clear();
    }
    await widget.viewModel.askQuestion(text, activeBatch: widget.activeBatch);
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        return Column(
          children: [
            Container(
              width: double.infinity,
              padding: const EdgeInsets.fromLTRB(14, 10, 14, 8),
              decoration: BoxDecoration(
                color: Colors.white,
                border: Border(bottom: BorderSide(color: cs.outlineVariant)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Ngữ cảnh Audit: ${widget.activeBatch?.courseCode ?? "COS321"} (${widget.activeBatch?.classCode ?? "25DTHD1"})',
                    style: Theme.of(context).textTheme.labelLarge?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                  ),
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: _quickPrompts
                        .map(
                          (p) => ActionChip(
                            label: Text(p, style: const TextStyle(fontSize: 12)),
                            onPressed: vm.isSending ? null : () => _send(p),
                          ),
                        )
                        .toList(),
                  ),
                ],
              ),
            ),
            Expanded(
              child: ListView.builder(
                padding: const EdgeInsets.all(14),
                itemCount: vm.messages.length,
                itemBuilder: (context, idx) {
                  final msg = vm.messages[idx];
                  return Align(
                    alignment: msg.isUser
                        ? Alignment.centerRight
                        : Alignment.centerLeft,
                    child: Container(
                      constraints: const BoxConstraints(maxWidth: 640),
                      margin: const EdgeInsets.only(bottom: 10),
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: msg.isUser ? cs.primaryContainer : Colors.white,
                        borderRadius: BorderRadius.circular(14),
                        border: msg.isUser
                            ? null
                            : Border.all(color: cs.outlineVariant),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            msg.text,
                            style: TextStyle(
                              color: msg.isUser
                                  ? cs.onPrimaryContainer
                                  : cs.onSurface,
                            ),
                          ),
                          if (msg.toolTraces.isNotEmpty) ...[
                            const SizedBox(height: 8),
                            Wrap(
                              spacing: 6,
                              runSpacing: 4,
                              children: msg.toolTraces
                                  .map(
                                    (t) => Container(
                                      padding: const EdgeInsets.symmetric(
                                          horizontal: 7, vertical: 2),
                                      decoration: BoxDecoration(
                                        color: cs.surfaceContainerHighest,
                                        borderRadius: BorderRadius.circular(6),
                                      ),
                                      child: Text(
                                        t,
                                        style: const TextStyle(
                                          fontSize: 10.5,
                                          fontFamily: 'monospace',
                                        ),
                                      ),
                                    ),
                                  )
                                  .toList(),
                            ),
                          ],
                        ],
                      ),
                    ),
                  );
                },
              ),
            ),
            Container(
              padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
              color: Colors.white,
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      key: const Key('agent_question_input'),
                      controller: _inputController,
                      onSubmitted: (_) => _send(),
                      decoration: const InputDecoration(
                        hintText: 'Hỏi QT06 AI Auditor...',
                        isDense: true,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    key: const Key('agent_send_button'),
                    onPressed: vm.isSending ? null : () => _send(),
                    icon: vm.isSending
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.send_rounded),
                  ),
                ],
              ),
            ),
          ],
        );
      },
    );
  }
}
