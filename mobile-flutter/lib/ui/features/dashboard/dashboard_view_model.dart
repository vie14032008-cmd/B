import 'package:flutter/foundation.dart';

import '../../../data/repositories/batch_repository.dart';
import '../../../domain/models/models.dart';

/// ViewModel for the Lecturer Dashboard & Gateway Workspace.
class DashboardViewModel extends ChangeNotifier {
  DashboardViewModel({required BatchRepository repository})
      : _repository = repository {
    _batches = _repository.cachedBatches;
    if (courses.isNotEmpty) {
      _selectedCourseCode = courses.first.courseCode;
    }
    _repository.addListener(_onRepositoryChanged);
  }

  final BatchRepository _repository;

  List<CourseConfig> get courses => _repository.visibleCourses;

  List<BatchDetail> _batches = const [];
  List<BatchDetail> get batches => _batches;

  AuthUser? get currentUser => _repository.currentUser;
  BatchRepository get repository => _repository;

  String _selectedCourseCode = 'CMP6086';
  String get selectedCourseCode => _selectedCourseCode;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool get useLiveGateway => _repository.useLiveGateway;
  String get gatewayUrl => _repository.gatewayUrl;
  String? get notice => _repository.lastGatewayNotice;

  CourseConfig? get selectedCourseConfig {
    for (final c in courses) {
      if (c.courseCode == _selectedCourseCode) return c;
    }
    return courses.isNotEmpty ? courses.first : null;
  }

  void _onRepositoryChanged() {
    _batches = _repository.cachedBatches;
    if (courses.isNotEmpty &&
        !courses.any((c) => c.courseCode == _selectedCourseCode)) {
      _selectedCourseCode = courses.first.courseCode;
    }
    notifyListeners();
  }

  Future<void> loadInitial() async {
    _isLoading = true;
    notifyListeners();
    try {
      await _repository.getCourses();
      _batches = _repository.cachedBatches;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void selectCourse(String courseCode) {
    _selectedCourseCode = courseCode;
    notifyListeners();
  }

  Future<void> toggleGateway(bool live, {String? customUrl}) async {
    _isLoading = true;
    notifyListeners();
    try {
      await _repository.setGatewayMode(live: live, customUrl: customUrl);
      await _repository.getCourses();
      _batches = _repository.cachedBatches;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<BatchDetail> triggerDemoBatch(String courseCode) async {
    _selectedCourseCode = courseCode;
    _isLoading = true;
    notifyListeners();
    try {
      final batch = await _repository.loadCourseDemoBatch(courseCode);
      _batches = _repository.cachedBatches;
      return batch;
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
