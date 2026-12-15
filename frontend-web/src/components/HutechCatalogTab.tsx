import React, { useEffect, useMemo, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Divider,
  Dropdown,
  Heading,
  Search,
  SectionHelper,
  Table,
  TableToolbar,
  Text,
  listItemSelectBuilder,
} from "@wix/design-system";
import type { TableColumn } from "@wix/design-system";
import { Sparkles, UploadExport } from "@wix/wix-ui-icons-common";
import {
  HUTECH_CLUSTERS,
  HUTECH_MAJORS,
  HUTECH_PREFIXES,
  HUTECH_SCHOOL_INFO,
  HUTECH_SUBJECTS,
  type HutechMajor,
  type HutechSubject,
} from "../data/hutechCatalogData";
import { apiClient } from "../services/api";
import hutechLogoUrl from "../assets/hutech-logo.png";

interface HutechCatalogTabProps {
  onOpenSubjectInQt06: (subject: HutechSubject) => void;
}

export const HutechCatalogTab: React.FC<HutechCatalogTabProps> = ({
  onOpenSubjectInQt06,
}) => {
  const [majorQuery, setMajorQuery] = useState("");
  const [selectedCluster, setSelectedCluster] = useState<string>("ALL");
  const [majors, setMajors] = useState<HutechMajor[]>(HUTECH_MAJORS);

  const [subjectQuery, setSubjectQuery] = useState("");
  const [selectedPrefix, setSelectedPrefix] = useState<string>("ALL");
  const [subjects, setSubjects] = useState<HutechSubject[]>(HUTECH_SUBJECTS);

  useEffect(() => {
    let cancelled = false;
    void apiClient
      .getCatalogMajors({
        q: majorQuery,
        cluster: selectedCluster === "ALL" ? "" : selectedCluster,
      })
      .then((res) => {
        if (!cancelled) setMajors(res.data);
      });
    return () => {
      cancelled = true;
    };
  }, [majorQuery, selectedCluster]);

  useEffect(() => {
    let cancelled = false;
    void apiClient
      .getCatalogSubjects({
        q: subjectQuery,
        prefix: selectedPrefix === "ALL" ? "" : selectedPrefix,
      })
      .then((res) => {
        if (!cancelled) setSubjects(res.data);
      });
    return () => {
      cancelled = true;
    };
  }, [subjectQuery, selectedPrefix]);

  const clusterOptions = useMemo(
    () => [
      listItemSelectBuilder({
        id: "ALL",
        title: `Tất cả 5 nhóm ngành (${HUTECH_MAJORS.length} ngành)`,
        label: "Tất cả 5 nhóm ngành",
      }),
      ...HUTECH_CLUSTERS.map((cl) =>
        listItemSelectBuilder({
          id: cl,
          title: cl,
          label: cl,
        })
      ),
    ],
    []
  );

  const majorColumns: TableColumn<HutechMajor>[] = [
    {
      title: "Mã ngành (7 số)",
      width: "130px",
      render: (row) => (
        <Badge size="small" skin="standard" uppercase={false}>
          {row.code}
        </Badge>
      ),
    },
    {
      title: "Tên ngành đào tạo",
      width: "30%",
      render: (row) => (
        <Box minWidth={0}>
          <Text size="small" weight="bold">
            {row.name}
          </Text>
        </Box>
      ),
    },
    {
      title: "Khoa / Viện quản lý",
      width: "32%",
      render: (row) => (
        <Box minWidth={0}>
          <Text size="small" secondary>
            {row.faculty}
          </Text>
        </Box>
      ),
    },
    {
      title: "Nhóm ngành",
      width: "22%",
      render: (row) => (
        <Box minWidth={0}>
          <Badge size="small" skin="neutralStandard" uppercase={false}>
            {row.cluster}
          </Badge>
        </Box>
      ),
    },
  ];

  const subjectColumns: TableColumn<HutechSubject>[] = [
    {
      title: "Mã HP",
      width: "104px",
      render: (row) => (
        <Badge
          size="small"
          skin={row.qt06_supported ? "success" : "neutralStandard"}
          uppercase={false}
        >
          {row.code}
        </Badge>
      ),
    },
    {
      title: "Tên học phần",
      width: "28%",
      render: (row) => (
        <Box direction="vertical" minWidth={0}>
          <Text size="small" weight="bold">
            {row.name}
          </Text>
          <Text size="tiny" secondary>
            Ngành áp dụng: {row.major_codes.join(", ")}
          </Text>
        </Box>
      ),
    },
    {
      title: "TC",
      width: "60px",
      render: (row) => <Text size="small">{row.credits}</Text>,
    },
    {
      title: "Tiền tố",
      width: "84px",
      render: (row) => (
        <Badge size="small" skin="neutral" uppercase={false}>
          {row.prefix}
        </Badge>
      ),
    },
    {
      title: "Hỗ trợ QT06",
      width: "184px",
      render: (row) =>
        row.qt06_supported ? (
          <Badge size="small" skin="success" uppercase={false}>
            Chuẩn QT06 ({row.preset_code ?? row.code})
          </Badge>
        ) : (
          <Badge size="small" skin="neutralLight" uppercase={false}>
            Auto-Detect AI
          </Badge>
        ),
    },
    {
      title: "Thao tác",
      width: "176px",
      align: "end",
      render: (row) => (
        <Button
          size="tiny"
          priority={row.qt06_supported ? "primary" : "secondary"}
          prefixIcon={row.qt06_supported ? <Sparkles /> : <UploadExport />}
          onClick={() => onOpenSubjectInQt06(row)}
        >
          {row.qt06_supported ? "Nạp mẫu / Mở QT06" : "Mở Zero-Template"}
        </Button>
      ),
    },
  ];

  return (
    <Box direction="vertical" gap="SP4" className="qt06-responsive-container">
      {/* HUTECH Institutional Header Card */}
      <Card>
        <Card.Content>
          <Box direction="vertical" gap="SP3">
            <Box
              direction="horizontal"
              align="space-between"
              verticalAlign="middle"
              flexWrap="wrap"
              gap="SP3"
            >
              <Box direction="horizontal" gap="SP3" verticalAlign="middle" flexWrap="wrap">
                <img
                  src={hutechLogoUrl}
                  alt="Logo Đại học Công nghệ TP.HCM (HUTECH)"
                  className="qt06-hutech-logo"
                />
                <Box direction="vertical" gap="SP1">
                  <Heading size="medium">
                    {HUTECH_SCHOOL_INFO.name_vi} — Mã trường: {HUTECH_SCHOOL_INFO.school_code}
                  </Heading>
                  <Text size="small" secondary>
                    {HUTECH_SCHOOL_INFO.name_en} · {HUTECH_SCHOOL_INFO.website}
                  </Text>
                </Box>
              </Box>
              <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                <Badge skin="standard" uppercase={false}>
                  {HUTECH_MAJORS.length} Ngành (Mã 7 số Bộ GD&amp;ĐT)
                </Badge>
                <Badge skin="neutralStandard" uppercase={false}>
                  {HUTECH_PREFIXES.length} Tiền tố Học phần
                </Badge>
                <Badge skin="success" uppercase={false}>
                  {HUTECH_SUBJECTS.length} Học phần Tham chiếu
                </Badge>
              </Box>
            </Box>

            <Divider />

            <div className="qt06-grid-auto">
              {HUTECH_SCHOOL_INFO.campuses.map((cp) => (
                <Box
                  key={cp.name}
                  padding="SP2"
                  backgroundColor="D70"
                  borderRadius="8px"
                  direction="vertical"
                  gap="SP1"
                >
                  <Text size="small" weight="bold">
                    {cp.name}
                  </Text>
                  <Text size="tiny" secondary>
                    {cp.address}
                  </Text>
                </Box>
              ))}
              <Box
                padding="SP2"
                backgroundColor="D70"
                borderRadius="8px"
                direction="vertical"
                gap="SP1"
              >
                <Text size="small" weight="bold">
                  Bộ nhận diện ĐBCL HUTECH
                </Text>
                <Text size="tiny" secondary>
                  Blue {HUTECH_SCHOOL_INFO.colors.blue} · Gold{" "}
                  {HUTECH_SCHOOL_INFO.colors.gold} · Red{" "}
                  {HUTECH_SCHOOL_INFO.colors.red}
                </Text>
              </Box>
            </div>
          </Box>
        </Card.Content>
      </Card>

      {/* Course Prefix Reference */}
      <Card>
        <Card.Header
          title="Hệ thống Mã Tiền tố Học phần HUTECH (16 Tiền tố Chuẩn)"
          subtitle="Chọn nhanh tiền tố để lọc bảng Học phần bên dưới"
        />
        <Card.Divider />
        <Card.Content>
          <Box direction="vertical" gap="SP2" maxWidth="100%">
            <Box direction="horizontal" gap="SP1" flexWrap="wrap" maxWidth="100%">
              <Button
                size="tiny"
                priority={selectedPrefix === "ALL" ? "primary" : "secondary"}
                onClick={() => setSelectedPrefix("ALL")}
              >
                Tất cả ({HUTECH_SUBJECTS.length})
              </Button>
              {HUTECH_PREFIXES.map((pf) => (
                <Button
                  key={pf.prefix}
                  size="tiny"
                  priority={selectedPrefix === pf.prefix ? "primary" : "secondary"}
                  onClick={() => setSelectedPrefix(pf.prefix)}
                >
                  {pf.prefix} · {pf.faculty}
                </Button>
              ))}
            </Box>
            {selectedPrefix !== "ALL" && (
              <SectionHelper skin="standard" size="tiny" fullWidth>
                {HUTECH_PREFIXES.find((p) => p.prefix === selectedPrefix)?.description}
              </SectionHelper>
            )}
          </Box>
        </Card.Content>
      </Card>

      {/* Searchable Major Table */}
      <Card hideOverflow>
        <Table data={majors} columns={majorColumns}>
          <TableToolbar>
            <TableToolbar.ItemGroup position="start">
              <TableToolbar.Title>
                Ngành Đào tạo HUTECH ({majors.length}/{HUTECH_MAJORS.length})
              </TableToolbar.Title>
            </TableToolbar.ItemGroup>
          </TableToolbar>
          <Box
            padding="SP2 SP3"
            direction="horizontal"
            gap="SP2"
            flexWrap="wrap"
            align="space-between"
            verticalAlign="middle"
          >
            <Box width="100%" maxWidth="280px" minWidth="180px">
              <Dropdown
                size="small"
                selectedId={selectedCluster}
                valueParser={(opt) => String(opt.label ?? opt.id)}
                options={clusterOptions}
                onSelect={(opt) => setSelectedCluster(String(opt.id))}
              />
            </Box>
            <Box width="100%" maxWidth="280px" minWidth="180px">
              <Search
                size="small"
                placeholder="Tìm mã 7 số (vd 7480201) hoặc tên..."
                value={majorQuery}
                onChange={(e) => setMajorQuery(e.target.value)}
                onClear={() => setMajorQuery("")}
              />
            </Box>
          </Box>
          <div className="qt06-table-scroll">
            <Table.Content />
          </div>
        </Table>
      </Card>

      {/* Searchable Subject Catalog Table */}
      <Card hideOverflow>
        <Table data={subjects} columns={subjectColumns}>
          <TableToolbar>
            <TableToolbar.ItemGroup position="start">
              <TableToolbar.Title>
                Học phần Tham chiếu &amp; QT06 ({subjects.length}/{HUTECH_SUBJECTS.length})
              </TableToolbar.Title>
            </TableToolbar.ItemGroup>
          </TableToolbar>
          <Box
            padding="SP2 SP3"
            direction="horizontal"
            gap="SP2"
            flexWrap="wrap"
            align="space-between"
            verticalAlign="middle"
          >
            <Box width="100%" maxWidth="300px" minWidth="180px">
              <Search
                size="small"
                placeholder="Tìm mã HP (CMP, COS, BUS...) hoặc tên..."
                value={subjectQuery}
                onChange={(e) => setSubjectQuery(e.target.value)}
                onClear={() => setSubjectQuery("")}
              />
            </Box>
          </Box>
          <div className="qt06-table-scroll qt06-table-scroll--wide">
            <Table.Content />
          </div>
        </Table>
      </Card>
    </Box>
  );
};

export type { HutechSubject };
