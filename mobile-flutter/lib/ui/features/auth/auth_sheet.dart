import 'package:flutter/material.dart';

import '../../../data/repositories/batch_repository.dart';
import '../../../data/services/offline_demo_service.dart';
import '../../../domain/models/auth_user.dart';
import '../../core/app_theme.dart';

/// Clean HUTECH Institutional Login, Self-Service Registration, and Role Switcher sheet.
class AuthSheet extends StatefulWidget {
  const AuthSheet({
    super.key,
    required this.repository,
  });

  final BatchRepository repository;

  static Future<void> show(
    BuildContext context, {
    required BatchRepository repository,
  }) {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => Padding(
        padding: EdgeInsets.only(
          bottom: MediaQuery.viewInsetsOf(context).bottom,
        ),
        child: AuthSheet(repository: repository),
      ),
    );
  }

  @override
  State<AuthSheet> createState() => _AuthSheetState();
}

class _AuthSheetState extends State<AuthSheet> {
  bool _isRegisterMode = false;
  bool _isSubmitting = false;
  String? _errorText;

  final _usernameCtrl = TextEditingController();
  final _passwordCtrl = TextEditingController();
  final _fullNameCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();

  UserRole _regRole = UserRole.lecturer;
  String _regFacultyCode = kHutechOrgUnits.first.code;
  String _regDepartmentCode = kHutechOrgUnits.first.departments.first.code;

  @override
  void dispose() {
    _usernameCtrl.dispose();
    _passwordCtrl.dispose();
    _fullNameCtrl.dispose();
    _emailCtrl.dispose();
    super.dispose();
  }

  HutechFacultyUnit get _selectedFaculty => kHutechOrgUnits.firstWhere(
        (f) => f.code == _regFacultyCode,
        orElse: () => kHutechOrgUnits.first,
      );

  Future<void> _submitForm() async {
    setState(() {
      _errorText = null;
      _isSubmitting = true;
    });
    try {
      if (_isRegisterMode) {
        await widget.repository.register(
          username: _usernameCtrl.text,
          password: _passwordCtrl.text,
          fullName: _fullNameCtrl.text,
          email: _emailCtrl.text,
          role: _regRole,
          facultyCode: _regFacultyCode,
          departmentCode: _regDepartmentCode,
        );
      } else {
        await widget.repository.login(
          username: _usernameCtrl.text,
          password: _passwordCtrl.text,
        );
      }
      if (mounted) Navigator.of(context).pop();
    } catch (e) {
      if (mounted) {
        setState(
          () => _errorText = e.toString().replaceFirst('Invalid argument(s): ', ''),
        );
      }
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final currentUser = widget.repository.currentUser;
    final departments = _selectedFaculty.departments;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              Image.asset(
                'assets/images/hutech_logo.png',
                height: 30,
                fit: BoxFit.contain,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Tài khoản HUTECH (DKC)',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w800,
                          ),
                    ),
                    Text(
                      currentUser != null
                          ? '${currentUser.fullName} • ${currentUser.role.displayLabel}'
                          : 'Chưa đăng nhập',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
              IconButton(
                icon: const Icon(Icons.close),
                onPressed: () => Navigator.of(context).pop(),
              ),
            ],
          ),
          const SizedBox(height: 12),
          SegmentedButton<bool>(
            key: const Key('auth_mode_switch'),
            segments: const [
              ButtonSegment(value: false, label: Text('Đăng nhập')),
              ButtonSegment(value: true, label: Text('Đăng ký mới')),
            ],
            selected: {_isRegisterMode},
            onSelectionChanged: (set) {
              setState(() {
                _isRegisterMode = set.first;
                _errorText = null;
              });
            },
          ),
          const SizedBox(height: 12),
          if (_isRegisterMode) ...[
            TextField(
              key: const Key('auth_fullname_input'),
              controller: _fullNameCtrl,
              decoration: const InputDecoration(
                labelText: 'Họ và tên giảng viên / cán bộ',
                isDense: true,
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              key: const Key('auth_email_input'),
              controller: _emailCtrl,
              decoration: const InputDecoration(
                labelText: 'Email HUTECH (tùy chọn)',
                hintText: 'ten@hutech.edu.vn',
                isDense: true,
              ),
            ),
            const SizedBox(height: 10),
            DropdownButtonFormField<UserRole>(
              key: const Key('auth_role_dropdown'),
              initialValue: _regRole,
              isExpanded: true,
              decoration: const InputDecoration(
                labelText: 'Vai trò quản lý',
                isDense: true,
              ),
              items: const [
                DropdownMenuItem(
                  value: UserRole.lecturer,
                  child: Text('Giảng viên'),
                ),
                DropdownMenuItem(
                  value: UserRole.deptHead,
                  child: Text('Trưởng Bộ môn'),
                ),
                DropdownMenuItem(
                  value: UserRole.facultyAdmin,
                  child: Text('Ban Chủ nhiệm Khoa'),
                ),
              ],
              onChanged: (val) {
                if (val != null) setState(() => _regRole = val);
              },
            ),
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              key: const Key('auth_faculty_dropdown'),
              initialValue: _regFacultyCode,
              isExpanded: true,
              decoration: const InputDecoration(
                labelText: 'Khoa / Viện',
                isDense: true,
              ),
              items: kHutechOrgUnits
                  .map(
                    (f) => DropdownMenuItem(
                      value: f.code,
                      child: Text(f.name, overflow: TextOverflow.ellipsis),
                    ),
                  )
                  .toList(),
              onChanged: (val) {
                if (val != null) {
                  final fac = kHutechOrgUnits.firstWhere((f) => f.code == val);
                  setState(() {
                    _regFacultyCode = val;
                    _regDepartmentCode = fac.departments.first.code;
                  });
                }
              },
            ),
            if (_regRole != UserRole.facultyAdmin) ...[
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                key: const Key('auth_dept_dropdown'),
                initialValue: departments.any((d) => d.code == _regDepartmentCode)
                    ? _regDepartmentCode
                    : departments.first.code,
                isExpanded: true,
                decoration: const InputDecoration(
                  labelText: 'Bộ môn',
                  isDense: true,
                ),
                items: departments
                    .map(
                      (d) => DropdownMenuItem(
                        value: d.code,
                        child: Text(d.name, overflow: TextOverflow.ellipsis),
                      ),
                    )
                    .toList(),
                onChanged: (val) {
                  if (val != null) setState(() => _regDepartmentCode = val);
                },
              ),
            ],
            const SizedBox(height: 10),
          ],
          TextField(
            key: const Key('auth_username_input'),
            controller: _usernameCtrl,
            decoration: const InputDecoration(
              labelText: 'Tên đăng nhập',
              hintText: 'vd: gv_cmp6086',
              isDense: true,
            ),
          ),
          const SizedBox(height: 10),
          TextField(
            key: const Key('auth_password_input'),
            controller: _passwordCtrl,
            obscureText: true,
            decoration: const InputDecoration(
              labelText: 'Mật khẩu',
              isDense: true,
            ),
          ),
          if (_errorText != null) ...[
            const SizedBox(height: 8),
            Text(
              _errorText!,
              style: const TextStyle(
                color: Qt06Theme.dangerRed,
                fontSize: 12.5,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: FilledButton(
                  key: const Key('auth_submit_button'),
                  onPressed: _isSubmitting ? null : _submitForm,
                  child: Text(
                    _isRegisterMode ? 'Đăng ký & Vào hệ thống' : 'Đăng nhập',
                  ),
                ),
              ),
              if (currentUser != null) ...[
                const SizedBox(width: 8),
                OutlinedButton(
                  key: const Key('auth_logout_button'),
                  onPressed: () {
                    widget.repository.logout();
                    Navigator.of(context).pop();
                  },
                  child: const Text('Đăng xuất'),
                ),
              ],
            ],
          ),
          const SizedBox(height: 12),
          ExpansionTile(
            key: const Key('auth_demo_accounts_tile'),
            tilePadding: EdgeInsets.zero,
            title: Text(
              'Chuyển nhanh tài khoản mẫu theo cấp quản lý',
              style: Theme.of(context).textTheme.labelLarge?.copyWith(
                    fontWeight: FontWeight.w700,
                    color: cs.primary,
                  ),
            ),
            children: [
              Align(
                alignment: Alignment.centerLeft,
                child: Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: OfflineDemoService.demoAccounts.map((acc) {
                    final active = currentUser?.username == acc.username;
                    return ActionChip(
                      key: Key('quick_role_${acc.username}'),
                      avatar: Icon(
                        active ? Icons.check_circle : Icons.person_outline,
                        size: 16,
                      ),
                      label: Text(
                        '${acc.username} (${acc.role.displayLabel})',
                        style: const TextStyle(fontSize: 12),
                      ),
                      onPressed: () async {
                        await widget.repository.switchDemoAccount(acc);
                        if (context.mounted) Navigator.of(context).pop();
                      },
                    );
                  }).toList(),
                ),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ],
      ),
    );
  }
}
