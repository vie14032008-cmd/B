import 'package:flutter/foundation.dart';

import '../../../data/repositories/batch_repository.dart';
import '../../../domain/models/models.dart';

/// ViewModel for Batch Detail, CLO analytics, Anomaly Alerts, and Reconciliation.
class BatchDetailViewModel extends ChangeNotifier {
  BatchDetailViewModel({required BatchRepository repository})
      : _repository = repository {
    _activeBatch = _repository.cachedBatches.isNotEmpty
        ? _repository.cachedBatches.first
        : null;
    if (_activeBatch != null && _activeBatch!.students.isNotEmpty) {
      _selectedStudent = _activeBatch!.students.first;
    }
    _repository.addListener(_onRepositoryChanged);
  }

  final BatchRepository _repository;

  BatchDetail? _activeBatch;
  BatchDetail? get activeBatch => _activeBatch;

  StudentCloRow? _selectedStudent;
  StudentCloRow? get selectedStudent => _selectedStudent;

  String _searchQuery = '';
  String get searchQuery => _searchQuery;

  bool _discrepancyOnly = false;
  bool get discrepancyOnly => _discrepancyOnly;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  List<StudentCloRow> get filteredStudents {
    final batch = _activeBatch;
    if (batch == null) return const [];
    final q = _searchQuery.trim().toLowerCase();
    return batch.students.where((s) {
      if (_discrepancyOnly && !s.hasDiscrepancy) return false;
      if (q.isEmpty) return true;
      return s.studentId.toLowerCase().contains(q) ||
          s.fullName.toLowerCase().contains(q);
    }).toList();
  }

  void _onRepositoryChanged() {
    final scoped = _repository.cachedBatches;
    final current = _activeBatch;
    if (scoped.isEmpty) {
      _activeBatch = null;
      _selectedStudent = null;
      notifyListeners();
      return;
    }
    if (current != null &&
        scoped.any((b) =>
            b.batchId == current.batchId || b.courseCode == current.courseCode)) {
      final refreshed = scoped.firstWhere(
        (b) => b.batchId == current.batchId || b.courseCode == current.courseCode,
      );
      _activeBatch = refreshed;
      if (_selectedStudent != null) {
        _selectedStudent = refreshed.students.firstWhere(
          (s) => s.studentId == _selectedStudent!.studentId,
          orElse: () => refreshed.students.first,
        );
      }
      notifyListeners();
    } else {
      _activeBatch = scoped.first;
      _selectedStudent =
          _activeBatch!.students.isNotEmpty ? _activeBatch!.students.first : null;
      notifyListeners();
    }
  }

  void setActiveBatch(BatchDetail batch) {
    _activeBatch = batch;
    _selectedStudent = batch.students.isNotEmpty ? batch.students.first : null;
    notifyListeners();
  }

  Future<void> loadBatch(String batchIdOrCourse) async {
    _isLoading = true;
    notifyListeners();
    try {
      final batch = await _repository.getBatchDetail(batchIdOrCourse);
      _activeBatch = batch;
      _selectedStudent =
          batch.students.isNotEmpty ? batch.students.first : null;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void setSearchQuery(String query) {
    _searchQuery = query;
    notifyListeners();
  }

  void setDiscrepancyOnly(bool value) {
    _discrepancyOnly = value;
    notifyListeners();
  }

  void selectStudent(StudentCloRow? student) {
    _selectedStudent = student;
    notifyListeners();
  }

  Future<void> reconcileStudent({
    required String studentId,
    required String chosenSource,
    required String reason,
    double? customValue,
  }) async {
    final batch = _activeBatch;
    if (batch == null) return;
    final updated = await _repository.reconcileStudent(
      batchId: batch.batchId,
      studentId: studentId,
      chosenSource: chosenSource,
      reason: reason,
      customValue: customValue,
    );
    _activeBatch = updated;
    _selectedStudent = updated.students.firstWhere(
      (s) => s.studentId == studentId,
      orElse: () => updated.students.first,
    );
    notifyListeners();
  }

  Future<void> finalizeBatch() async {
    final batch = _activeBatch;
    if (batch == null) return;
    _isLoading = true;
    notifyListeners();
    try {
      _activeBatch = await _repository.finalizeBatch(batch.batchId);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _repository.removeListener(_onRepositoryChanged);
    super.dispose();
  }
}
