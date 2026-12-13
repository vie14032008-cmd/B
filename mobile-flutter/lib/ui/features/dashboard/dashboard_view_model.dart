import 'package:flutter/foundation.dart';

import '../../../data/repositories/batch_repository.dart';
import '../../../domain/models/models.dart';

/// ViewModel for the Lecturer Dashboard & Gateway Workspace.
class DashboardViewModel extends ChangeNotifier {
  DashboardViewModel({required BatchRepository repository})
      : _repository = repository {
    _courses = _repository.courses;
    _batches = _repository.cachedBatches;
    _repository.addListener(_onRepositoryChanged);
  }

  final BatchRepository _repository;

  List<CourseConfig> _courses = const [];
  List<CourseConfig> get courses => _courses;

  List<BatchDetail> _batches = const [];
  List<BatchDetail> get batches => _batches;

  String _selectedCourseCode = 'CMP6086';
  String get selectedCourseCode => _selectedCourseCode;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool get useLiveGateway => _repository.useLiveGateway;
  String get gatewayUrl => _repository.gatewayUrl;
  String? get notice => _repository.lastGatewayNotice;

  CourseConfig? get selectedCourseConfig {
    for (final c in _courses) {
      if (c.courseCode == _selectedCourseCode) return c;
    }
    return _courses.isNotEmpty ? _courses.first : null;
  }

  void _onRepositoryChanged() {
    _courses = _repository.courses;
    _batches = _repository.cachedBatches;
    notifyListeners();
  }

  Future<void> loadInitial() async {
    _isLoading = true;
    notifyListeners();
    try {
      _courses = await _repository.getCourses();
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
      _courses = await _repository.getCourses();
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
