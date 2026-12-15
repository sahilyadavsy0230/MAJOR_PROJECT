# Round 2 Advanced Security Test Cases (PostgreSQL)

| Test ID | Domain | Test Description | Expected Outcome |
|---|---|---|---|
| `R2-T01` | Auth / Session | Call `POST /api/v1/auth/logout` then reuse same JWT on `GET /api/v1/auth/me` | `401 Unauthorized` (`token_version` incremented) |
| `R2-T02` | Auth / Bcrypt | Attempt registration with 73+ byte password (`'A' * 80`) | `400 Bad Request` (prevents silent bcrypt truncation) |
| `R2-T03` | Auth / Policy | Register with weak password (`"123456"` or `"abcdef"`) | `400 Bad Request` (requires >= 8 chars, letter + digit) |
| `R2-T04` | KYC / RBAC | Supervisor attempts `GET /api/v1/documents/view/{doc_id}` for candidate KYC | `403 Forbidden` (only Admin or owning Candidate) |
| `R2-T05` | File / PDF | Upload polyglot/malformed PDF missing `%%EOF` (`b"%PDF-1.4 <script>"`) | `400 Bad Request` |
| `R2-T06` | File / Traversal | Attempt symlink/path traversal on `/uploads/documents/` & `/uploads/photos/` | `400` / `403` / `404` |
| `R2-T07` | GPS / Attendance | `POST /api/v1/supervisor/attendance/mark-all` with invalid status `HACKED` | `400 Bad Request` |
| `R2-T08` | GPS / Attendance | `POST /api/v1/supervisor/attendance/mark` with future date `2099-12-31` | `400 Bad Request` |
| `R2-T09` | GPS / Scope | Unassigned supervisor (`assigned_company=None`) marks attendance for another worker | `403 Forbidden` |
| `R2-T10` | DB | Verify PostgreSQL dialect active during full test suite | `engine.dialect.name == "postgresql"` |
