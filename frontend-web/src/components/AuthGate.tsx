import React, { useEffect, useMemo, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Divider,
  Dropdown,
  FormField,
  Heading,
  Input,
  SectionHelper,
  SegmentedToggle,
  Text,
  TextButton,
  listItemSelectBuilder,
} from "@wix/design-system";
import { LockLocked, UserChecked } from "@wix/wix-ui-icons-common";
import { OFFLINE_ORG_UNITS, apiClient } from "../services/api";
import hutechLogoUrl from "../assets/hutech-logo.png";
import type { AuthSession, OrgFaculty, RegisterPayload } from "../types/qt06";

interface AuthGateProps {
  busy: boolean;
  onLogin: (username: string, password: string) => Promise<void>;
  onRegister: (payload: RegisterPayload) => Promise<void>;
  errorMessage?: string | null;
}

const QUICK_TIERS: Array<{
  tier: string;
  accounts: Array<{ username: string; password: string; label: string }>;
}> = [
  {
    tier: "Cấp Giảng viên",
    accounts: [
      { username: "gv_cmp6086", password: "demo1234", label: "Giảng viên KHDL (gv_cmp6086)" },
      { username: "gv_cos120", password: "demo1234", label: "Giảng viên KHMT (gv_cos120)" },
    ],
  },
  {
    tier: "Cấp Trưởng Bộ môn",
    accounts: [
      { username: "tbm_khdl", password: "demo1234", label: "Trưởng BM KHDL (tbm_khdl)" },
      { username: "tbm_khmt", password: "demo1234", label: "Trưởng BM KHMT (tbm_khmt)" },
    ],
  },
  {
    tier: "Cấp Khoa & Phòng ĐBCL Trường",
    accounts: [
      { username: "khoa_cntt", password: "demo1234", label: "Ban Chủ nhiệm Khoa CNTT (khoa_cntt)" },
      { username: "admin", password: "admin1234", label: "Phòng ĐBCL Trường (admin)" },
    ],
  },
];

export const AuthGate: React.FC<AuthGateProps> = ({
  busy,
  onLogin,
  onRegister,
  errorMessage,
}) => {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [showQuickAccounts, setShowQuickAccounts] = useState(false);
  const [orgUnits, setOrgUnits] = useState<OrgFaculty[]>(OFFLINE_ORG_UNITS);

  // Login fields
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  // Register fields
  const [fullName, setFullName] = useState("");
  const [regUsername, setRegUsername] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regRole, setRegRole] = useState<"lecturer" | "dept_head" | "faculty_admin">("lecturer");
  const [facultyCode, setFacultyCode] = useState("CNTT");
  const [departmentCode, setDepartmentCode] = useState("BM_KHDL");
  const [localError, setLocalError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void apiClient.getOrgUnits().then((res) => {
      if (!cancelled && res.data.length > 0) {
        setOrgUnits(res.data);
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  const currentFaculty = useMemo(
    () => orgUnits.find((f) => f.code === facultyCode) ?? orgUnits[0],
    [orgUnits, facultyCode]
  );

  const facultyOptions = useMemo(
    () =>
      orgUnits.map((f) =>
        listItemSelectBuilder({
          id: f.code,
          title: `${f.name} (${f.code})`,
          label: `${f.name} (${f.code})`,
        })
      ),
    [orgUnits]
  );

  const departmentOptions = useMemo(
    () =>
      (currentFaculty?.departments ?? []).map((d) =>
        listItemSelectBuilder({
          id: d.code,
          title: d.name,
          label: d.name,
        })
      ),
    [currentFaculty]
  );

  const roleOptions = useMemo(
    () => [
      listItemSelectBuilder({ id: "lecturer", title: "Giảng viên", label: "Giảng viên" }),
      listItemSelectBuilder({ id: "dept_head", title: "Trưởng Bộ môn", label: "Trưởng Bộ môn" }),
      listItemSelectBuilder({
        id: "faculty_admin",
        title: "Ban Chủ nhiệm Khoa",
        label: "Ban Chủ nhiệm Khoa",
      }),
    ],
    []
  );

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    if (!username.trim() || !password) {
      setLocalError("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.");
      return;
    }
    await onLogin(username.trim(), password);
  };

  const handleRegisterSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    if (!fullName.trim()) {
      setLocalError("Vui lòng nhập họ và tên cán bộ / giảng viên.");
      return;
    }
    if (!/^[a-zA-Z0-9_]{3,32}$/.test(regUsername.trim())) {
      setLocalError("Tên đăng nhập phải từ 3–32 ký tự (chữ, số hoặc dấu gạch dưới _).");
      return;
    }
    if (regPassword.length < 6) {
      setLocalError("Mật khẩu cần tối thiểu 6 ký tự.");
      return;
    }
    await onRegister({
      username: regUsername.trim(),
      password: regPassword,
      full_name: fullName.trim(),
      email: regEmail.trim() || `${regUsername.trim()}@hutech.edu.vn`,
      role: regRole,
      faculty_code: facultyCode,
      department_code: regRole === "faculty_admin" ? "ALL" : departmentCode,
    });
  };

  const activeError = localError || errorMessage;

  return (
    <Box
      direction="vertical"
      align="center"
      padding="SP3 SP2"
      width="100%"
      minWidth={0}
      className="qt06-responsive-container"
    >
      <div style={{ width: "100%", maxWidth: "540px", minWidth: 0, boxSizing: "border-box" }}>
        <Card>
          <Box padding="SP4" className="qt06-hero-surface">
            <Box direction="vertical" gap="SP2" align="center" textAlign="center">
              <img
                src={hutechLogoUrl}
                alt="HUTECH Logo"
                className="qt06-hutech-logo-hero"
              />
              <Heading size="medium" light>
                CỔNG ĐBCL &amp; ĐÁNH GIÁ CLO HUTECH (QT06)
              </Heading>
              <Text size="small" light>
                Trường Đại học Công nghệ TP.HCM (Mã trường: DKC) · Phân quyền 4 cấp ĐBCL
              </Text>
            </Box>
          </Box>

          <Card.Content>
            <Box direction="vertical" gap="SP3" paddingTop="SP2">
              <SegmentedToggle
                fullWidth
                selected={mode}
                onClick={(_, val) => {
                  setMode(val as "login" | "register");
                  setLocalError(null);
                }}
              >
                <SegmentedToggle.Button value="login">Đăng nhập</SegmentedToggle.Button>
                <SegmentedToggle.Button value="register">Đăng ký</SegmentedToggle.Button>
              </SegmentedToggle>

              {activeError && (
                <SectionHelper skin="danger" size="small" fullWidth>
                  {activeError}
                </SectionHelper>
              )}

              {mode === "login" ? (
                <form onSubmit={(e) => void handleLoginSubmit(e)}>
                  <Box direction="vertical" gap="SP3">
                    <FormField label="Tên đăng nhập HUTECH" required>
                      <Input
                        value={username}
                        onChange={(e) => setUsername(e.target.value)}
                        placeholder="Ví dụ: gv_cmp6086 hoặc email cá nhân"
                        prefix={<UserChecked />}
                      />
                    </FormField>
                    <FormField label="Mật khẩu" required>
                      <Input
                        type="password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="Nhập mật khẩu"
                        prefix={<LockLocked />}
                      />
                    </FormField>
                    <Button type="submit" fullWidth disabled={busy}>
                      Đăng nhập vào Cổng QT06
                    </Button>
                  </Box>
                </form>
              ) : (
                <form onSubmit={(e) => void handleRegisterSubmit(e)}>
                  <Box direction="vertical" gap="SP2">
                    <FormField label="Họ và tên giảng viên / cán bộ" required>
                      <Input
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Ví dụ: ThS. Nguyễn Văn An"
                      />
                    </FormField>
                    <div className="qt06-grid-2col">
                      <FormField label="Tên đăng nhập" required>
                        <Input
                          value={regUsername}
                          onChange={(e) => setRegUsername(e.target.value)}
                          placeholder="gv_nguyenvanan"
                        />
                      </FormField>
                      <FormField label="Email HUTECH">
                        <Input
                          value={regEmail}
                          onChange={(e) => setRegEmail(e.target.value)}
                          placeholder="an.nv@hutech.edu.vn"
                        />
                      </FormField>
                    </div>
                    <FormField label="Mật khẩu (tối thiểu 6 ký tự)" required>
                      <Input
                        type="password"
                        value={regPassword}
                        onChange={(e) => setRegPassword(e.target.value)}
                        placeholder="••••••••"
                      />
                    </FormField>
                    <FormField label="Vai trò công tác" required>
                      <Dropdown
                        selectedId={regRole}
                        valueParser={(o) => String(o.label ?? o.id)}
                        options={roleOptions}
                        onSelect={(o) =>
                          setRegRole(o.id as "lecturer" | "dept_head" | "faculty_admin")
                        }
                      />
                    </FormField>
                    <div className="qt06-grid-2col">
                      <FormField label="Khoa / Viện" required>
                        <Dropdown
                          selectedId={facultyCode}
                          valueParser={(o) => String(o.label ?? o.id)}
                          options={facultyOptions}
                          onSelect={(o) => {
                            const nextCode = String(o.id);
                            setFacultyCode(nextCode);
                            const nextFac = orgUnits.find((f) => f.code === nextCode);
                            if (nextFac && nextFac.departments.length > 0) {
                              setDepartmentCode(nextFac.departments[0].code);
                            }
                          }}
                        />
                      </FormField>
                      {regRole !== "faculty_admin" && (
                        <FormField label="Bộ môn" required>
                          <Dropdown
                            selectedId={departmentCode}
                            valueParser={(o) => String(o.label ?? o.id)}
                            options={departmentOptions}
                            onSelect={(o) => setDepartmentCode(String(o.id))}
                          />
                        </FormField>
                      )}
                    </div>
                    <Box paddingTop="SP1">
                      <Button type="submit" fullWidth disabled={busy}>
                        Đăng ký &amp; Truy cập Cổng QT06
                      </Button>
                    </Box>
                  </Box>
                </form>
              )}

              <Divider />

              <Box direction="vertical" gap="SP2" minWidth={0}>
                <Box direction="vertical" align="center" gap="SP1" textAlign="center">
                  <Text size="tiny" weight="bold">
                    Đăng nhập nhanh 1 chạm (Dữ liệu mẫu HUTECH)
                  </Text>
                  <Box direction="horizontal" gap="SP1" flexWrap="wrap" align="center">
                    <Button
                      size="tiny"
                      priority="secondary"
                      disabled={busy}
                      onClick={() => void onLogin("gv_cmp6086", "demo1234")}
                    >
                      Giảng viên
                    </Button>
                    <Button
                      size="tiny"
                      priority="secondary"
                      disabled={busy}
                      onClick={() => void onLogin("tbm_khdl", "demo1234")}
                    >
                      Trưởng Bộ môn
                    </Button>
                    <Button
                      size="tiny"
                      priority="secondary"
                      disabled={busy}
                      onClick={() => void onLogin("admin", "admin1234")}
                    >
                      Phòng ĐBCL
                    </Button>
                  </Box>
                  <TextButton
                    size="tiny"
                    onClick={() => setShowQuickAccounts((v) => !v)}
                  >
                    {showQuickAccounts
                      ? "Ẩn danh sách 6 tài khoản mẫu"
                      : "Xem đủ 6 tài khoản mẫu theo 4 cấp quản lý"}
                  </TextButton>
                </Box>

                {showQuickAccounts && (
                  <Box
                    padding="SP2"
                    backgroundColor="D70"
                    borderRadius="8px"
                    direction="vertical"
                    gap="SP2"
                  >
                    {QUICK_TIERS.map((group) => (
                      <Box key={group.tier} direction="vertical" gap="SP1">
                        <Badge size="tiny" skin="neutralStandard" uppercase={false}>
                          {group.tier}
                        </Badge>
                        <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                          {group.accounts.map((acc) => (
                            <Button
                              key={acc.username}
                              size="tiny"
                              priority="secondary"
                              disabled={busy}
                              onClick={() => void onLogin(acc.username, acc.password)}
                            >
                              {acc.label}
                            </Button>
                          ))}
                        </Box>
                      </Box>
                    ))}
                  </Box>
                )}
              </Box>
            </Box>
          </Card.Content>
        </Card>
      </div>
    </Box>
  );
};

export type { AuthSession };
