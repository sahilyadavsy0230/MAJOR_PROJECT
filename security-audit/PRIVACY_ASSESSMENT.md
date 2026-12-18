# Privacy & Data Protection Assessment — Prashant Group (`company` branch)

**Date:** 2026-12-15  
**Scope:** Personal Data & KYC Lifecycle (Non-AI Scope)  

---

## 1. Sensitive Data Inventory

| Data Category | Storage Location | Exposure / Risk Points |
|---|---|---|
| Aadhaar Card & PAN Card (KYC) | PostgreSQL `documents.file_content` (`BYTEA`) + `uploads/documents/` | Previously exposed via Nginx `/uploads/` & Supervisor cross-tenant access (Remediation applied in Round 2) |
| Profile Photos & Addresses | PostgreSQL `candidate_profiles` (`profile_photo_blob`, addresses, DOB, phone) | Returned in Admin/Candidate APIs; photo endpoint hardened against path traversal |
| GPS Coordinates | PostgreSQL `attendances` & `supervisor_profiles` | Submitted by Supervisor browser; visible to Admin tracker |
| Salary & Payroll | PostgreSQL `payrolls` | Restricted to owning Worker (`require_worker`) and Admin (`require_admin`) |
| Passwords | PostgreSQL `users.hashed_password` (bcrypt) | Never returned in API responses; 72-byte limit enforced in Round 2 |

---

## 2. Indian Digital Personal Data Protection (DPDP) Act Alignment Notes

> *Note: Technical controls support data protection but do not by themselves constitute legal compliance.*

1. **Purpose Limitation & Data Minimization:** Candidate registration collects only personal details and profile photo; Aadhaar & PAN are requested only after interview `SELECTED` status.
2. **Access Control & Safeguards:** Private KYC documents must be accessible only to the owning candidate and authorized HR Admins (not cross-tenant Supervisors or unauthenticated `/uploads/`).
3. **Log Hygiene:** Ensure `?token=` query-string JWTs are phased out so bearer credentials never appear in Nginx access logs (`prashant_access.log`).
4. **Retention & Erasure:** Add documented retention/deletion schedules for rejected candidate KYC files and terminated worker records before production go-live.
