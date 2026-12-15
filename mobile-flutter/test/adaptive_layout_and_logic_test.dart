import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:qt06_clo_mobile/data/repositories/batch_repository.dart';
import 'package:qt06_clo_mobile/data/services/api_gateway_service.dart';
import 'package:qt06_clo_mobile/data/services/hutech_catalog_data.dart';
import 'package:qt06_clo_mobile/data/services/offline_demo_service.dart';
import 'package:qt06_clo_mobile/domain/models/auth_user.dart';
import 'package:qt06_clo_mobile/domain/models/batch_detail.dart';
import 'package:qt06_clo_mobile/domain/models/course_config.dart';
import 'package:qt06_clo_mobile/main.dart';

void main() {
  group('Offline Demo Datasets & QT06 Logic', () {
    const offline = OfflineDemoService();

    test('CMP6086 (10 SV), COS120 (51 SV), COS321 (25 SV), CMP1048 (29 SV) match exact counts and anomalies', () {
      final cmp6086 = offline.getDemoBatch('CMP6086');
      expect(cmp6086.totalStudents, 10);
      expect(cmp6086.cloSummaries.length, 4);
      expect(cmp6086.discrepancyCount, greaterThan(0));
      expect(cmp6086.anomalies.any((a) => a.code == 'DUAL_ROUNDING_DIFF'), isTrue);

      final cos120 = offline.getDemoBatch('COS120');
      expect(cos120.totalStudents, 51);
      expect(cos120.cloSummaries.length, 4);
      expect(cos120.anomalies.any((a) => a.code == 'HEADER_COPY_PASTE'), isTrue);

      final cos321 = offline.getDemoBatch('COS321');
      expect(cos321.totalStudents, 25);
      expect(cos321.cloSummaries.length, 3);
      expect(cos321.absentCount, 4);
      final l10Anomaly = cos321.anomalies.firstWhere((a) => a.code == 'FORMULA_ANOMALY');
      expect(l10Anomaly.isCritical, isTrue);
      expect(l10Anomaly.cellRef, contains('L10'));
      expect(l10Anomaly.actualFormula, contains('J10*0.1+I10*0.15'));

      final cmp1048 = offline.getDemoBatch('CMP1048');
      expect(cmp1048.totalStudents, 29);
      expect(cmp1048.cloSummaries.length, 4);
      final preTc1 = offline
          .getCourses()
          .firstWhere((c) => c.courseCode == 'CMP1048')
          .criteria
          .firstWhere((c) => c.code == 'PRE_TC1');
      expect(preTc1.cloTargets['CLO2'], 0.20);
      expect(preTc1.cloTargets['CLO4'], 0.05);
    });

    test('Mandatory reconciliation reason validation blocks empty/short reasons and accepts valid input', () async {
      final emptyCheck = BatchRepository.validateReconciliation(
        chosenSource: 'app',
        reason: '   ',
      );
      expect(emptyCheck.isValid, isFalse);
      expect(emptyCheck.errorMessage, isNotNull);

      final shortCheck = BatchRepository.validateReconciliation(
        chosenSource: 'excel',
        reason: 'ok',
      );
      expect(shortCheck.isValid, isFalse);

      final badCustom = BatchRepository.validateReconciliation(
        chosenSource: 'custom',
        reason: 'Điều chỉnh theo biên bản',
        customValue: 11.5,
      );
      expect(badCustom.isValid, isFalse);

      final valid = BatchRepository.validateReconciliation(
        chosenSource: 'app',
        reason: 'Áp dụng làm tròn ROUND 0.1 theo BM05a',
      );
      expect(valid.isValid, isTrue);

      final repo = BatchRepository(
        apiGateway: ApiGatewayService(),
        offlineDemo: const OfflineDemoService(),
      );
      addTearDown(repo.dispose);

      final updated = await repo.reconcileStudent(
        batchId: 'demo-CMP6086',
        studentId: '26806400002',
        chosenSource: 'excel',
        reason: 'Thống nhất giữ điểm Excel 9.0 theo TongHop_CLO',
      );
      final student =
          updated.students.firstWhere((s) => s.studentId == '26806400002');
      expect(student.isReconciled, isTrue);
      expect(student.reconciledSource, 'excel');
      expect(student.effectiveTotal, 8.8);
    });

    test('ApiGatewayService handles ETag 304 Not Modified & X-Process-Time-Ms header', () async {
      int calls = 0;
      final payload = jsonEncode({
        'courses': [
          {
            'course_code': 'CMP6086',
            'course_name': 'Kiến tập nghề nghiệp',
            'qt_ratio': 0.5,
            'ck_ratio': 0.5,
          }
        ]
      });

      final mockClient = MockClient((request) async {
        calls++;
        if (calls == 1) {
          return http.Response(
            payload,
            200,
            headers: {
              'etag': '"courses-v1"',
              'x-process-time-ms': '4.25',
              'content-type': 'application/json; charset=utf-8',
            },
          );
        }
        expect(request.headers['If-None-Match'], '"courses-v1"');
        return http.Response(
          '',
          304,
          headers: {
            'etag': '"courses-v1"',
            'x-process-time-ms': '0.85',
          },
        );
      });

      final service = ApiGatewayService(
        client: mockClient,
        baseUrl: 'http://127.0.0.1:8000',
      );

      final first = await service.fetchCourses();
      expect(first.cacheHit304, isFalse);
      expect(first.processTimeMs, closeTo(4.25, 0.01));
      expect(first.data.single.courseCode, 'CMP6086');

      final second = await service.fetchCourses();
      expect(second.cacheHit304, isTrue);
      expect(second.processTimeMs, closeTo(0.85, 0.01));
      expect(second.data.single.courseCode, 'CMP6086');
    });

    test('BatchDetail.fromJson maps decisions[] to StudentCloRow and askAgent parses numeric batch_id', () async {
      final parsedBatch = BatchDetail.fromJson({
        'id': 4,
        'course_code': 'COS321',
        'course_name': 'Thực hành CTDL & GT',
        'class_code': '25DTHD1',
        'semester': '1A',
        'source_filename': 'Input_COS321.zip',
        'status': 'reconciling',
        'summary': {
          'total_students': 1,
          'absent_count': 0,
          'discrepancy_count': 1,
          'clos': {},
          'grade_distribution': {'B': 1},
        },
        'students': [
          {
            'student_id': '2380602307',
            'full_name': 'Nguyễn Hữu Trí',
            'calc_qt': 7.0,
            'calc_ck': 0.0,
            'calc_total': 7.0,
            'excel_total': 6.5,
            'letter_grade': 'B',
            'has_discrepancy': true,
            'discrepancy_fields': ['QT'],
          }
        ],
        'decisions': [
          {
            'id': 1,
            'batch_id': 4,
            'student_id': '2380602307',
            'field_name': 'QT',
            'chosen_source': 'app',
            'chosen_value': 7.0,
            'reason': 'Sửa lỗi tráo trọng số I10/J10',
          }
        ],
      });
      expect(parsedBatch.students.single.isReconciled, isTrue);
      expect(parsedBatch.students.single.reconciledSource, 'app');
      expect(parsedBatch.students.single.reconciledValue, 7.0);
      expect(parsedBatch.students.single.reconciledReason, 'Sửa lỗi tráo trọng số I10/J10');

      final capturedBodies = <Map<String, dynamic>>[];
      final mockClient = MockClient((request) async {
        capturedBodies.add(jsonDecode(request.body) as Map<String, dynamic>);
        return http.Response(
          jsonEncode({'answer': 'OK', 'tool_traces': []}),
          200,
          headers: {'content-type': 'application/json'},
        );
      });
      final service = ApiGatewayService(client: mockClient, baseUrl: 'http://127.0.0.1:8000');
      await service.askAgent(question: 'Kiểm tra', batchId: '4', courseCode: 'COS321');
      await service.askAgent(question: 'Kiểm tra', batchId: 'offline-cmp6086', courseCode: 'CMP6086');
      expect(capturedBodies[0]['batch_id'], 4);
      expect(capturedBodies[0]['course_code'], 'COS321');
      expect(capturedBodies[1].containsKey('batch_id'), isFalse);
      expect(capturedBodies[1]['course_code'], 'CMP6086');
    });
  });

  group('Adaptive Layout Across 5 Distinct Device Viewports', () {
    Future<void> pumpAtViewport(
      WidgetTester tester, {
      required Size size,
      required double dpr,
      required BatchRepository repo,
    }) async {
      tester.view.physicalSize = Size(size.width * dpr, size.height * dpr);
      tester.view.devicePixelRatio = dpr;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(Qt06CloApp(repository: repo));
      await tester.pumpAndSettle();
    }

    testWidgets('1) 375x667 (iPhone SE Compact): NavigationBar + ListView.builder + zero overflows', (tester) async {
      final repo = BatchRepository(apiGateway: ApiGatewayService());
      addTearDown(repo.dispose);

      await pumpAtViewport(
        tester,
        size: const Size(375, 667),
        dpr: 2.0,
        repo: repo,
      );

      expect(tester.takeException(), isNull);
      expect(find.byKey(const Key('compact_navigation_bar')), findsOneWidget);
      expect(find.byType(NavigationRail), findsNothing);

      // Navigate to Batch Detail tab & verify ListView.builder
      await tester.tap(find.text('Chi tiết CLO'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.byKey(const Key('compact_student_listview')), findsOneWidget);
      expect(find.byType(DataTable), findsNothing);
    });

    testWidgets('2) 360x800 (Android Compact): NavigationBar + Reconciliation validation + zero overflows', (tester) async {
      final repo = BatchRepository(apiGateway: ApiGatewayService());
      addTearDown(repo.dispose);

      await pumpAtViewport(
        tester,
        size: const Size(360, 800),
        dpr: 3.0,
        repo: repo,
      );

      expect(tester.takeException(), isNull);
      expect(find.byKey(const Key('compact_navigation_bar')), findsOneWidget);

      // Tap COS321 chip then demo trigger to open Batch Detail and inspect L10 anomaly
      await tester.tap(find.byKey(const Key('course_chip_COS321')));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.byKey(const Key('demo_trigger_COS321')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('demo_trigger_COS321')));
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.byKey(const Key('anomaly_card_FORMULA_ANOMALY')), findsOneWidget);
      expect(find.byKey(const Key('compact_student_listview')), findsOneWidget);
    });

    testWidgets('3) 440x956 (iPhone 16 Pro Max Compact): NavigationBar + Live HUD sheet + zero overflows', (tester) async {
      final repo = BatchRepository(apiGateway: ApiGatewayService());
      addTearDown(repo.dispose);

      await pumpAtViewport(
        tester,
        size: const Size(440, 956),
        dpr: 3.0,
        repo: repo,
      );

      expect(tester.takeException(), isNull);
      expect(find.byKey(const Key('compact_navigation_bar')), findsOneWidget);
      expect(find.byType(NavigationRail), findsNothing);

      // Open live HUD and verify 440 x 956 dp and Compact size class
      await tester.tap(find.byKey(const Key('hud_trigger_button')));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('440 × 956'), findsOneWidget);
      expect(find.textContaining('Compact (< 600 dp)'), findsOneWidget);
    });

    testWidgets('4) 720x880 (Galaxy Z Fold Unfolded Medium): NavigationRail + DataTable + zero overflows', (tester) async {
      final repo = BatchRepository(apiGateway: ApiGatewayService());
      addTearDown(repo.dispose);

      await pumpAtViewport(
        tester,
        size: const Size(720, 880),
        dpr: 2.0,
        repo: repo,
      );

      expect(tester.takeException(), isNull);
      expect(find.byKey(const Key('medium_navigation_rail')), findsOneWidget);
      expect(find.byKey(const Key('compact_navigation_bar')), findsNothing);

      final rail = tester.widget<NavigationRail>(
        find.byKey(const Key('medium_navigation_rail')),
      );
      expect(rail.extended, isFalse);

      // Switch to Batch Detail and verify DataTable
      await tester.tap(find.text('Chi tiết CLO'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.byType(DataTable), findsOneWidget);
    });

    testWidgets('5) 1200x900 (iPad/Desktop Expanded): Extended NavigationRail + maxWidth 1200 + Master-Detail + zero overflows', (tester) async {
      final repo = BatchRepository(apiGateway: ApiGatewayService());
      addTearDown(repo.dispose);

      await pumpAtViewport(
        tester,
        size: const Size(1200, 900),
        dpr: 2.0,
        repo: repo,
      );

      expect(tester.takeException(), isNull);
      expect(find.byKey(const Key('expanded_navigation_rail')), findsOneWidget);
      expect(find.byKey(const Key('compact_navigation_bar')), findsNothing);

      final rail = tester.widget<NavigationRail>(
        find.byKey(const Key('expanded_navigation_rail')),
      );
      expect(rail.extended, isTrue);

      final box = tester.widget<ConstrainedBox>(
        find.byKey(const Key('expanded_max_width_box')),
      );
      expect(box.constraints.maxWidth, 1200.0);

      // Switch to Batch Detail and verify Master-Detail split + inline ReconciliationSheet
      await tester.tap(find.text('Chi tiết CLO'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.byKey(const Key('expanded_master_detail_split')), findsOneWidget);
      expect(find.byType(DataTable), findsOneWidget);

      // Test mandatory reason validation inline in Master-Detail view
      await tester.tap(find.byKey(const Key('reconcile_submit_button')));
      await tester.pumpAndSettle();
      expect(
        find.text('Bắt buộc nhập lý do đối soát (QT06 Audit Trail).'),
        findsOneWidget,
      );
    });
  });

  test(
    'CourseConfig.fromJson and toBackendJson serialize unseen 5-CLO SE2026 accurately',
    () {
      final cfg = CourseConfig.fromJson({
        'code': 'SE2026',
        'name': 'Software Engineering Capstone',
        'version': '2026.2',
        'qt_weight': 0.4,
        'ck_weight': 0.6,
        'rounding_mode': 'round_0.1',
        'individual_threshold': 0.6,
        'class_threshold': 0.7,
        'clos': List.generate(
          5,
          (i) => {
            'code': 'CLO${i + 1}',
            'weight': 0.2,
            'max_point': 10.0,
            'description': 'CLO ${i + 1} outcome',
            'plo': 'PLO1',
            'pi': 'PI1.${i + 1}',
          },
        ),
        'criteria': [
          {
            'key': 'QT1',
            'label': 'Lab Practice',
            'component': 'QT',
            'weight_hp': 0.2,
            'clo_splits': {'CLO1': 0.5, 'CLO2': 0.5},
          },
          {
            'key': 'QT2',
            'label': 'Midterm Sprint',
            'component': 'QT',
            'weight_hp': 0.2,
            'clo_splits': {'CLO3': 1.0},
          },
          {
            'key': 'CK',
            'label': 'Final Exam',
            'component': 'CK',
            'weight_hp': 0.6,
            'clo_splits': {'CLO4': 0.5, 'CLO5': 0.5},
          },
        ],
        'notes': ['Auto-discovered 5 CLOs'],
      });

      expect(cfg.cloCount, 5);
      final backend = cfg.toBackendJson();
      expect(backend['code'], 'SE2026');
      expect(backend['name'], 'Software Engineering Capstone');
      expect(backend['qt_weight'], 0.4);
      expect(backend['ck_weight'], 0.6);
      final criteria = backend['criteria'] as List<dynamic>;
      expect(criteria.length, 3);
      expect((criteria[0] as Map<String, dynamic>)['weight_in_component'], 0.5);
      expect((criteria[2] as Map<String, dynamic>)['weight_in_component'], 1.0);
      final clos = backend['clos'] as List<dynamic>;
      expect(clos.length, 5);
      expect((clos[0] as Map<String, dynamic>)['description'], 'CLO 1 outcome');
    },
  );

  group('HUTECH Branding & DKC Catalog', () {
    test('HutechCatalogData aligns 59 majors, 16 prefixes, and 28 canonical subjects', () {
      expect(HutechCatalogData.majors.length, 59);
      expect(HutechCatalogData.prefixes.length, 16);
      expect(HutechCatalogData.subjects.length, 28);
      final codes = HutechCatalogData.subjects.map((s) => s.code).toSet();
      expect(
        codes.containsAll({
          'CMP6086',
          'CMP1048',
          'COS120',
          'COS321',
          'INT1408',
          'INT1420',
          'MKT102',
          'ACC101',
          'MEC201',
          'ELC201',
        }),
        isTrue,
      );
    });

    testWidgets(
      'Official HUTECH logo Image renders on Compact & Expanded with zero overflow and Danh mục DKC searches 7480201 / 7460108',
      (tester) async {
        final repo = BatchRepository(apiGateway: ApiGatewayService());
        addTearDown(repo.dispose);

        // Compact 360x800 check
        tester.view.physicalSize = const Size(360 * 3.0, 800 * 3.0);
        tester.view.devicePixelRatio = 3.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        await tester.pumpWidget(Qt06CloApp(repository: repo));
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(find.byKey(const Key('scaffold_hutech_logo')), findsOneWidget);
        expect(find.byKey(const Key('dashboard_hutech_logo')), findsOneWidget);

        // Navigate to 4th destination: Danh mục DKC
        await tester.tap(find.text('Danh mục DKC'));
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        expect(find.byKey(const Key('catalog_hutech_logo')), findsOneWidget);

        // Search 7480201 -> Công nghệ thông tin
        await tester.enterText(
          find.byKey(const Key('catalog_search_input')),
          '7480201',
        );
        await tester.pumpAndSettle();
        expect(find.text('Công nghệ thông tin'), findsOneWidget);

        // Search 7460108 -> Khoa học dữ liệu
        await tester.enterText(
          find.byKey(const Key('catalog_search_input')),
          '7460108',
        );
        await tester.pumpAndSettle();
        expect(find.text('Khoa học dữ liệu'), findsOneWidget);
      },
    );

    testWidgets(
      'Official HUTECH logo renders on Expanded (1200x900) NavigationRail + Dashboard with zero overflow',
      (tester) async {
        final repo = BatchRepository(apiGateway: ApiGatewayService());
        addTearDown(repo.dispose);

        tester.view.physicalSize = const Size(1200 * 2.0, 900 * 2.0);
        tester.view.devicePixelRatio = 2.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        await tester.pumpWidget(Qt06CloApp(repository: repo));
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(find.byKey(const Key('scaffold_hutech_logo')), findsOneWidget);
        expect(find.byKey(const Key('rail_hutech_logo')), findsOneWidget);
        expect(find.byKey(const Key('dashboard_hutech_logo')), findsOneWidget);

        await tester.tap(find.text('Danh mục DKC'));
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        expect(find.byKey(const Key('catalog_hutech_logo')), findsOneWidget);
      },
    );
  });

  group('HUTECH Auth, 4-Tier Role Isolation & Role-Aware AI', () {
    test('Strict 4-tier role isolation across lecturer, dept_head, faculty_admin, and newly registered lecturer', () async {
      final repo = BatchRepository(apiGateway: ApiGatewayService());
      addTearDown(repo.dispose);

      // Default faculty_admin (khoa_cntt) sees all 4 CNTT batches
      expect(repo.cachedBatches.length, 4);

      // Lecturer gv_cmp6086 sees ONLY CMP6086
      await repo.login(username: 'gv_cmp6086', password: 'demo1234');
      expect(repo.cachedBatches.map((b) => b.courseCode).toList(), ['CMP6086']);

      // Lecturer gv_cos120 sees ONLY COS120 & COS321
      await repo.login(username: 'gv_cos120', password: 'demo1234');
      expect(
        repo.cachedBatches.map((b) => b.courseCode).toSet(),
        {'COS120', 'COS321'},
      );

      // Dept Head tbm_khdl sees BM_KHDL (CMP6086 + CMP1048)
      await repo.login(username: 'tbm_khdl', password: 'demo1234');
      expect(
        repo.cachedBatches.map((b) => b.courseCode).toSet(),
        {'CMP6086', 'CMP1048'},
      );

      // Newly registered lecturer starts with 0 batches (strict personal isolation)
      await repo.register(
        username: 'gv_new_a',
        password: 'password123',
        fullName: 'ThS. Nguyễn Văn A',
        email: 'anv@hutech.edu.vn',
        role: UserRole.lecturer,
        facultyCode: 'CNTT',
        departmentCode: 'BM_KHDL',
      );
      expect(repo.currentUser?.username, 'gv_new_a');
      expect(repo.cachedBatches, isEmpty);

      // Duplicate username rejected
      await expectLater(
        () => repo.register(
          username: 'gv_new_a',
          password: 'password123',
          fullName: 'Duplicate',
          role: UserRole.lecturer,
          facultyCode: 'CNTT',
          departmentCode: 'BM_KHDL',
        ),
        throwsArgumentError,
      );
    });

    testWidgets(
      'Clean Dashboard UI hides developer gateway bar, supports AuthSheet registration & role-aware AI with collapsed traces',
      (tester) async {
        final repo = BatchRepository(apiGateway: ApiGatewayService());
        addTearDown(repo.dispose);

        tester.view.physicalSize = const Size(390 * 2.0, 844 * 2.0);
        tester.view.devicePixelRatio = 2.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        await tester.pumpWidget(Qt06CloApp(repository: repo));
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        // Developer gateway card is NOT on main Dashboard
        expect(find.text('API Gateway Base URL'), findsNothing);
        expect(find.byKey(const Key('gateway_settings_button')), findsOneWidget);
        expect(find.byKey(const Key('open_auth_sheet_button')), findsOneWidget);

        // Open AuthSheet and register a brand-new lecturer -> sees 0 batches empty state
        await tester.tap(find.byKey(const Key('open_auth_sheet_button')));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Đăng ký mới'));
        await tester.pumpAndSettle();

        await tester.enterText(
          find.byKey(const Key('auth_fullname_input')),
          'ThS. Trần Thị Mới',
        );
        await tester.enterText(
          find.byKey(const Key('auth_username_input')),
          'gv_moi_2026',
        );
        await tester.enterText(
          find.byKey(const Key('auth_password_input')),
          'secret123',
        );
        await tester.ensureVisible(find.byKey(const Key('auth_submit_button')));
        await tester.tap(find.byKey(const Key('auth_submit_button')));
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(find.text('ThS. Trần Thị Mới'), findsOneWidget);
        await tester.scrollUntilVisible(
          find.byKey(const Key('empty_batches_card')),
          200,
        );
        expect(find.byKey(const Key('empty_batches_card')), findsOneWidget);

        // Switch to AI Auditor tab and verify role header, improvement draft, governance summary & collapsed traces
        await tester.tap(find.text('AI Auditor'));
        await tester.pumpAndSettle();

        // Collapsed traces by default
        expect(find.text('qt06_auditor_ready'), findsNothing);
        expect(find.text('Nhật ký kiểm toán (1 bước)'), findsOneWidget);

        // Trigger improvement report draft prompt
        await tester.tap(find.text('Soạn nhận xét & giải pháp cải tiến QT06'));
        await tester.pumpAndSettle();
        await tester.scrollUntilVisible(
          find.textContaining('Phân tích kết quả & Giải pháp cải tiến QT06'),
          200,
          scrollable: find.byType(Scrollable).last,
        );
        expect(
          find.textContaining('Phân tích kết quả & Giải pháp cải tiến QT06'),
          findsOneWidget,
        );

        // Trigger governance summary prompt (respects 0 batches for gv_moi_2026)
        await tester.tap(find.text('Tổng hợp tiến độ & CLO < 70%'));
        await tester.pumpAndSettle();
        await tester.scrollUntilVisible(
          find.textContaining('0 lớp học phần'),
          200,
          scrollable: find.byType(Scrollable).last,
        );
        expect(
          find.textContaining('0 lớp học phần'),
          findsOneWidget,
        );
      },
    );
  });
}
