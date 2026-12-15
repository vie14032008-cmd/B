import 'package:flutter/material.dart';

import '../../../data/services/hutech_catalog_data.dart';
import '../../../domain/models/viewport_telemetry.dart';
import '../../core/app_theme.dart';

/// Adaptive HUTECH (DKC) University Major & Subject Catalog View.
/// Supports instant 0ms search across 59 MOET 7-digit majors, 5 clusters,
/// 16 course prefixes, and one-tap shortcut into QT06 CLO auditing.
class HutechCatalogView extends StatefulWidget {
  const HutechCatalogView({
    super.key,
    required this.sizeClass,
    required this.onOpenCourseInQt06,
  });

  final WindowSizeClass sizeClass;
  final Future<void> Function(String courseCode) onOpenCourseInQt06;

  @override
  State<HutechCatalogView> createState() => _HutechCatalogViewState();
}

class _HutechCatalogViewState extends State<HutechCatalogView> {
  final TextEditingController _searchController = TextEditingController();
  String _query = '';
  String? _selectedCluster;
  String? _selectedPrefix;

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isCompact = widget.sizeClass == WindowSizeClass.compact;
    final cs = Theme.of(context).colorScheme;

    final filteredMajors = HutechCatalogData.searchMajors(
      query: _query,
      cluster: _selectedCluster,
    );
    final filteredSubjects = HutechCatalogData.searchSubjects(
      query: _query,
      prefix: _selectedPrefix,
    );

    return CustomScrollView(
      key: const Key('hutech_catalog_scroll'),
      slivers: [
        SliverPadding(
          padding: EdgeInsets.all(isCompact ? 12 : 20),
          sliver: SliverList.list(
            children: [
              // Institutional Header Card
              Container(
                padding: EdgeInsets.all(isCompact ? 12 : 16),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(14),
                  gradient: const LinearGradient(
                    colors: [Qt06Theme.hutechBlueDark, Qt06Theme.primarySeed],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  border: const Border(
                    top: BorderSide(color: Qt06Theme.hutechGold, width: 3),
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(6),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Image.asset(
                        'assets/images/hutech_logo.png',
                        key: const Key('catalog_hutech_logo'),
                        height: isCompact ? 34 : 42,
                        fit: BoxFit.contain,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            HutechCatalogData.majors.isNotEmpty
                                ? '${HutechSchoolInfo.schoolName} • Mã trường ${HutechSchoolInfo.schoolCode}'
                                : HutechSchoolInfo.schoolName,
                            style: TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.w800,
                              fontSize: isCompact ? 13.5 : 15.5,
                            ),
                          ),
                          const SizedBox(height: 3),
                          Text(
                            '${HutechCatalogData.majors.length} mã ngành Bộ GD&ĐT • ${HutechCatalogData.prefixes.length} nhóm mã HP • ${HutechCatalogData.subjects.length} học phần mẫu',
                            style: TextStyle(
                              color: Colors.white.withValues(alpha: 0.9),
                              fontSize: isCompact ? 11.5 : 12.5,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 12),

              // Search Bar
              TextField(
                key: const Key('catalog_search_input'),
                controller: _searchController,
                onChanged: (val) => setState(() => _query = val),
                decoration: InputDecoration(
                  prefixIcon: const Icon(Icons.search),
                  hintText: 'Tìm mã ngành (vd: 7480201, 7460108) hoặc mã HP...',
                  suffixIcon: _query.isNotEmpty
                      ? IconButton(
                          icon: const Icon(Icons.clear),
                          onPressed: () {
                            _searchController.clear();
                            setState(() => _query = '');
                          },
                        )
                      : null,
                ),
              ),
              const SizedBox(height: 12),

              // Cluster Filter
              Text(
                'Nhóm ngành đào tạo (5 khối)',
                style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
              ),
              const SizedBox(height: 6),
              if (isCompact)
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: [
                      Padding(
                        padding: const EdgeInsets.only(right: 6),
                        child: ChoiceChip(
                          label: const Text('Tất cả ngành'),
                          selected: _selectedCluster == null,
                          onSelected: (_) =>
                              setState(() => _selectedCluster = null),
                        ),
                      ),
                      ...HutechCatalogData.clusters.map(
                        (c) => Padding(
                          padding: const EdgeInsets.only(right: 6),
                          child: ChoiceChip(
                            label: Text(c, style: const TextStyle(fontSize: 12)),
                            selected: _selectedCluster == c,
                            onSelected: (_) => setState(
                              () => _selectedCluster =
                                  _selectedCluster == c ? null : c,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                )
              else
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    ChoiceChip(
                      label: const Text('Tất cả ngành'),
                      selected: _selectedCluster == null,
                      onSelected: (_) => setState(() => _selectedCluster = null),
                    ),
                    ...HutechCatalogData.clusters.map(
                      (c) => ChoiceChip(
                        label: Text(c, style: const TextStyle(fontSize: 12)),
                        selected: _selectedCluster == c,
                        onSelected: (_) => setState(
                          () => _selectedCluster =
                              _selectedCluster == c ? null : c,
                        ),
                      ),
                    ),
                  ],
                ),
              const SizedBox(height: 16),

              // Majors Heading
              Text(
                'Ngành đào tạo HUTECH (${filteredMajors.length})',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ),

        // Majors List / Grid
        if (isCompact)
          SliverPadding(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            sliver: SliverList.separated(
              itemCount: filteredMajors.length,
              separatorBuilder: (_, _) => const SizedBox(height: 8),
              itemBuilder: (context, idx) =>
                  _MajorCard(major: filteredMajors[idx]),
            ),
          )
        else
          SliverPadding(
            padding: const EdgeInsets.symmetric(horizontal: 20),
            sliver: SliverGrid(
              gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                maxCrossAxisExtent: 380,
                mainAxisExtent: 112,
                crossAxisSpacing: 12,
                mainAxisSpacing: 12,
              ),
              delegate: SliverChildBuilderDelegate(
                (context, idx) => _MajorCard(major: filteredMajors[idx]),
                childCount: filteredMajors.length,
              ),
            ),
          ),

        // Prefixes & Subjects Header
        SliverPadding(
          padding: EdgeInsets.fromLTRB(
            isCompact ? 12 : 20,
            20,
            isCompact ? 12 : 20,
            10,
          ),
          sliver: SliverList.list(
            children: [
              Text(
                'Tiền tố mã Học phần (${HutechCatalogData.prefixes.length})',
                style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
              ),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  ChoiceChip(
                    label: const Text('Tất cả mã HP'),
                    selected: _selectedPrefix == null,
                    onSelected: (_) => setState(() => _selectedPrefix = null),
                  ),
                  ...HutechCatalogData.prefixes.map(
                    (p) => ChoiceChip(
                      label: Text(p.prefix),
                      selected: _selectedPrefix == p.prefix,
                      onSelected: (_) => setState(
                        () => _selectedPrefix =
                            _selectedPrefix == p.prefix ? null : p.prefix,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Text(
                'Học phần tham chiếu & Chuẩn QT06 (${filteredSubjects.length})',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
              ),
              if (filteredSubjects.isEmpty)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    'Không có học phần khớp bộ lọc hiện tại.',
                    style: TextStyle(color: cs.onSurfaceVariant),
                  ),
                ),
            ],
          ),
        ),

        // Subjects List / Grid
        if (isCompact)
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(12, 0, 12, 24),
            sliver: SliverList.separated(
              itemCount: filteredSubjects.length,
              separatorBuilder: (_, _) => const SizedBox(height: 8),
              itemBuilder: (context, idx) => _SubjectCard(
                subject: filteredSubjects[idx],
                onOpenQt06: widget.onOpenCourseInQt06,
              ),
            ),
          )
        else
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
            sliver: SliverGrid(
              gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                maxCrossAxisExtent: 420,
                mainAxisExtent: 142,
                crossAxisSpacing: 12,
                mainAxisSpacing: 12,
              ),
              delegate: SliverChildBuilderDelegate(
                (context, idx) => _SubjectCard(
                  subject: filteredSubjects[idx],
                  onOpenQt06: widget.onOpenCourseInQt06,
                ),
                childCount: filteredSubjects.length,
              ),
            ),
          ),
      ],
    );
  }
}

class _MajorCard extends StatelessWidget {
  const _MajorCard({required this.major});

  final HutechMajor major;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Row(
              children: [
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: cs.primaryContainer,
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    major.code,
                    style: TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: 12,
                      color: cs.onPrimaryContainer,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    major.faculty,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: cs.onSurfaceVariant,
                        ),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              major.name,
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
            const SizedBox(height: 2),
            Text(
              major.cluster,
              style: Theme.of(context).textTheme.labelSmall?.copyWith(
                    color: Qt06Theme.primarySeed,
                  ),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ),
      ),
    );
  }
}

class _SubjectCard extends StatelessWidget {
  const _SubjectCard({
    required this.subject,
    required this.onOpenQt06,
  });

  final HutechSubject subject;
  final Future<void> Function(String courseCode) onOpenQt06;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Row(
              children: [
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: subject.qt06Supported
                        ? Qt06Theme.achievedGreen.withValues(alpha: 0.12)
                        : cs.surfaceContainerHighest,
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    '${subject.code} • ${subject.credits} TC',
                    style: TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: 12,
                      color: subject.qt06Supported
                          ? Qt06Theme.achievedGreen
                          : cs.onSurface,
                    ),
                  ),
                ),
                const Spacer(),
                if (subject.qt06Supported && subject.presetCode != null)
                  FilledButton.tonal(
                    key: Key('open_qt06_${subject.code}'),
                    style: FilledButton.styleFrom(
                      visualDensity: VisualDensity.compact,
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 4,
                      ),
                    ),
                    onPressed: () => onOpenQt06(subject.presetCode!),
                    child: const Text(
                      'Mở trong QT06',
                      style: TextStyle(fontSize: 12),
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              subject.name,
              style: const TextStyle(fontWeight: FontWeight.w700),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
            const SizedBox(height: 3),
            Text(
              'Ngành liên kết: ${subject.majorCodes.join(", ")}',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: cs.onSurfaceVariant,
                  ),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ),
      ),
    );
  }
}
