"""
Text-to-SQL Service with Advanced Multi-Layer SQLGlot & Schema Validation.
Architecture:
  Admin Question -> LLM (Llama 3.3 via Groq) -> SQL Generation ->
  SQLGlot Syntax Parsing & AST Inspection -> DQL-Only Check ->
  PostgreSQL Schema & Column Validation -> [Auto-Retry on Error (Max 3)] ->
  Read-Only PostgreSQL Execution -> LLM Natural Language Response Generation.
"""

import os
import re
import json
import logging
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime, date

import sqlglot
from sqlglot import parse_one, exp
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.config import settings

logger = logging.getLogger("text_to_sql")

# Approved application tables accessible for DQL queries
APPROVED_TABLES = {
    "users": ["id", "email", "role", "is_active", "created_at"],
    "candidate_profiles": [
        "id", "user_id", "full_name", "phone", "dob", "age", "gender",
        "current_address", "permanent_address", "city", "state", "pin_code",
        "qualification", "experience", "preferred_job", "preferred_location",
        "expected_salary", "preferred_shift", "source"
    ],
    "jobs": [
        "id", "title", "company", "role", "location", "vacancies", "salary",
        "shift", "qualification", "description", "is_active", "created_at"
    ],
    "job_applications": ["id", "candidate_id", "job_id", "status", "applied_date"],
    "interviews": [
        "id", "application_id", "hr_name", "client_name", "interview_date",
        "interview_time", "status"
    ],
    "deployments": [
        "id", "application_id", "worker_id_str", "company", "job_role",
        "supervisor_id", "joining_date", "shift", "area", "is_active",
        "termination_reason", "terminated_at"
    ],
    "worker_profiles": ["id", "user_id", "deployment_id", "termination_reason", "terminated_at"],
    "supervisor_profiles": [
        "id", "user_id", "name", "phone", "area", "city", "is_approved",
        "assigned_company", "assigned_location", "latitude", "longitude",
        "geofence_radius", "last_seen_at", "last_location_address"
    ],
    "attendances": [
        "id", "worker_id", "date", "status", "check_in", "check_out",
        "latitude", "longitude", "location_address", "is_gps_verified"
    ],
    "payrolls": [
        "id", "worker_id", "month", "year", "basic_salary", "deductions",
        "net_salary", "status"
    ],
    "complaints": [
        "id", "worker_id", "title", "description", "status", "created_at",
        "supervisor_reply", "supervisor_action", "supervisor_replied_at",
        "admin_reply", "admin_replied_at"
    ],
    "contact_inquiries": [
        "id", "name", "phone", "email", "subject", "message", "status",
        "admin_notes", "created_at"
    ],
    "documents": [
        "id", "application_id", "uploaded_by_user_id", "document_type",
        "status", "uploaded_at"
    ]
}

# Forbidden SQL constructs
FORBIDDEN_KEYWORDS = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "TRUNCATE",
    "REPLACE", "GRANT", "REVOKE", "COPY", "CALL", "DO", "COMMENT",
    "COMMIT", "ROLLBACK", "VACUUM", "ANALYZE", "EXPLAIN", "EXECUTE",
    "PREPARE", "SET", "RESET", "SHOW", "LOCK", "ALTER TABLE", "DROP TABLE"
}

FORBIDDEN_FUNCTIONS = {
    "pg_sleep", "pg_read_file", "pg_write_file", "pg_ls_dir", "lo_export",
    "lo_import", "dblink", "query_to_xml", "pg_catalog"
}

# In-memory conversational memory store per admin user id
_conversation_memory: Dict[int, List[Dict[str, str]]] = {}


def get_conversation_history(user_id: int) -> List[Dict[str, str]]:
    return _conversation_memory.get(user_id, [])


def add_conversation_turn(user_id: int, question: str, answer: str, sql_query: Optional[str] = None):
    if user_id not in _conversation_memory:
        _conversation_memory[user_id] = []
    _conversation_memory[user_id].append({
        "question": question,
        "answer": answer,
        "sql": sql_query or "",
        "timestamp": datetime.now().isoformat()
    })
    # Keep last 10 turns
    if len(_conversation_memory[user_id]) > 10:
        _conversation_memory[user_id] = _conversation_memory[user_id][-10:]


def clear_conversation_history(user_id: int):
    if user_id in _conversation_memory:
        _conversation_memory[user_id] = []


def get_schema_prompt_text() -> str:
    """Build a comprehensive schema description for LLM prompting."""
    schema_lines = [
        "PostgreSQL Database Schema for Prashant Group Management System:",
        "----------------------------------------------------------------",
        "Table: users",
        "  Columns: id (int, PK), email (varchar), role (varchar: ADMIN, CANDIDATE, SUPERVISOR, WORKER), is_active (bool), created_at (timestamp)",
        "",
        "Table: candidate_profiles",
        "  Columns: id (int, PK), user_id (int, FK -> users.id), full_name (varchar), phone (varchar), dob (date), age (int), gender (varchar), current_address (text), permanent_address (text), city (varchar), state (varchar), pin_code (varchar), qualification (varchar), experience (varchar), preferred_job (varchar), preferred_location (varchar), expected_salary (varchar), preferred_shift (varchar), source (varchar)",
        "",
        "Table: supervisor_profiles",
        "  Columns: id (int, PK), user_id (int, FK -> users.id), name (varchar), phone (varchar), area (varchar), city (varchar), is_approved (bool), assigned_company (varchar), assigned_location (varchar), latitude (varchar), longitude (varchar), geofence_radius (int), last_seen_at (timestamp), last_location_address (varchar)",
        "",
        "Table: jobs",
        "  Columns: id (int, PK), title (varchar), company (varchar), role (varchar), location (varchar), vacancies (int), salary (varchar), shift (varchar), qualification (varchar), description (text), is_active (bool), created_at (timestamp)",
        "",
        "Table: job_applications",
        "  Columns: id (int, PK), candidate_id (int, FK -> candidate_profiles.id), job_id (int, FK -> jobs.id), status (varchar: APPLIED, SHORTLISTED, INTERVIEW, SELECTED, REJECTED), applied_date (timestamp)",
        "",
        "Table: interviews",
        "  Columns: id (int, PK), application_id (int, FK -> job_applications.id), hr_name (varchar), client_name (varchar), interview_date (date), interview_time (time), status (varchar: SCHEDULED, PASSED, FAILED, RESCHEDULED)",
        "",
        "Table: deployments (Represents deployed active and past workers)",
        "  Columns: id (int, PK), application_id (int, FK -> job_applications.id), worker_id_str (varchar, e.g. PGW-1001), company (varchar), job_role (varchar), supervisor_id (int, FK -> supervisor_profiles.id), joining_date (date), shift (varchar), area (varchar), is_active (bool), termination_reason (text), terminated_at (timestamp)",
        "",
        "Table: worker_profiles",
        "  Columns: id (int, PK), user_id (int, FK -> users.id), deployment_id (int, FK -> deployments.id), termination_reason (text), terminated_at (timestamp)",
        "",
        "Table: attendances",
        "  Columns: id (int, PK), worker_id (int, FK -> worker_profiles.id), date (date), status (varchar: PRESENT, ABSENT, HALF_DAY, LEAVE), check_in (time), check_out (time), latitude (varchar), longitude (varchar), location_address (varchar), is_gps_verified (bool)",
        "",
        "Table: payrolls",
        "  Columns: id (int, PK), worker_id (int, FK -> worker_profiles.id), month (varchar, e.g. January), year (int, e.g. 2026), basic_salary (numeric), deductions (numeric), net_salary (numeric), status (varchar: PAID, PENDING)",
        "",
        "Table: complaints",
        "  Columns: id (int, PK), worker_id (int, FK -> worker_profiles.id), title (varchar), description (text), status (varchar: OPEN, IN_PROGRESS, RESOLVED), created_at (timestamp), supervisor_reply (text), supervisor_action (varchar), supervisor_replied_at (timestamp), admin_reply (text), admin_replied_at (timestamp)",
        "",
        "Table: contact_inquiries",
        "  Columns: id (int, PK), name (varchar), phone (varchar), email (varchar), subject (varchar), message (text), status (varchar: NEW, CONTACTED, RESOLVED, CLOSED), admin_notes (text), created_at (timestamp)",
        "",
        "Table: documents",
        "  Columns: id (int, PK), application_id (int, FK -> job_applications.id), uploaded_by_user_id (int, FK -> users.id), document_type (varchar: Aadhaar Card, PAN Card, etc.), status (varchar: PENDING, VERIFIED, REJECTED), uploaded_at (timestamp)",
        "",
        "CRITICAL JOIN RELATIONSHIPS:",
        "- Worker to Deployment: worker_profiles.deployment_id = deployments.id",
        "- Worker to Candidate Name: deployments.application_id = job_applications.id JOIN candidate_profiles ON job_applications.candidate_id = candidate_profiles.id",
        "- Worker to Attendance: attendances.worker_id = worker_profiles.id",
        "- Worker to Payroll: payrolls.worker_id = worker_profiles.id",
        "- Worker to Complaints: complaints.worker_id = worker_profiles.id",
        "- Worker to Assigned Supervisor: deployments.supervisor_id = supervisor_profiles.id",
        "- Active Workers check: deployments.is_active = TRUE",
        f"- Current Reference Date: {date.today().isoformat()}"
    ]
    return "\n".join(schema_lines)


def validate_sql(raw_query: str) -> Tuple[bool, Optional[str], Optional[exp.Expression]]:
    """
    Multi-layer validation pipeline using SQLGlot:
    1. Parse check for syntax errors
    2. Strict DQL-only (SELECT / UNION only, reject INSERT, UPDATE, DELETE, DDL)
    3. AST inspection for forbidden keywords, functions, multiple statements, SELECT INTO
    4. Schema validation: all referenced tables and columns must exist in APPROVED_TABLES
    """
    clean_query = raw_query.strip().strip(";").strip()
    # Check for empty query
    if not clean_query:
        return False, "Empty SQL query provided.", None

    # Check for forbidden words using regex word-boundary first
    for kw in FORBIDDEN_KEYWORDS:
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, clean_query, re.IGNORECASE):
            return False, f"DQL Security Violation: Forbidden SQL statement or keyword '{kw}' detected. Only SELECT queries are permitted.", None

    # 1. SQLGlot Syntax Parsing
    try:
        parsed = parse_one(clean_query, read="postgres")
    except sqlglot.errors.ParseError as e:
        return False, f"SQL Syntax Parse Error: {str(e)}", None
    except Exception as e:
        return False, f"SQL Parsing Failed: {str(e)}", None

    if parsed is None:
        return False, "Failed to parse query into Abstract Syntax Tree.", None

    # 2. Strict DQL-Only AST Check
    if not isinstance(parsed, (exp.Select, exp.Union)):
        return False, f"DQL Security Violation: Expected SELECT query, but encountered {parsed.key.upper()}.", None

    # Disallow SELECT INTO
    if parsed.find(exp.Into):
        return False, "DQL Security Violation: 'SELECT INTO' operations are strictly prohibited.", None

    # Check for data-modifying CTEs
    for with_exp in parsed.find_all(exp.With):
        for cte in with_exp.expressions:
            if not isinstance(cte.this, (exp.Select, exp.Union)):
                return False, "DQL Security Violation: Data-modifying Common Table Expressions (CTEs) are not allowed.", None

    # Check for forbidden functions
    for func_exp in parsed.find_all(exp.Anonymous):
        fname = func_exp.name.lower()
        if fname in FORBIDDEN_FUNCTIONS:
            return False, f"Security Violation: Invocation of unsafe database function '{fname}' is forbidden.", None

    # 3. Database Schema Validation (Tables and Columns)
    referenced_tables = set()
    for table_exp in parsed.find_all(exp.Table):
        tname = table_exp.name.lower()
        if tname:
            referenced_tables.add(tname)
            if tname not in APPROVED_TABLES:
                return False, f"Schema Validation Error: Referenced table '{tname}' does not exist in Prashant Group database. Available tables: {', '.join(sorted(APPROVED_TABLES.keys()))}.", None

    # Validate column references
    # Map all available columns in referenced tables
    available_cols_in_query = set()
    for t in referenced_tables:
        available_cols_in_query.update(APPROVED_TABLES.get(t, []))
    available_cols_in_query.update(["*", "count", "sum", "avg", "min", "max", "null"])

    # If tables were identified, inspect referenced columns
    if referenced_tables:
        for col_exp in parsed.find_all(exp.Column):
            cname = col_exp.name.lower()
            table_qualifier = col_exp.table.lower() if col_exp.table else None

            if table_qualifier and table_qualifier in APPROVED_TABLES:
                # Table-qualified column: verify column exists in that specific table
                if cname not in APPROVED_TABLES[table_qualifier] and cname != "*":
                    return False, f"Schema Validation Error: Column '{cname}' does not exist in table '{table_qualifier}'. Available columns in '{table_qualifier}': {', '.join(APPROVED_TABLES[table_qualifier])}.", None
            elif not table_qualifier and cname not in available_cols_in_query and not cname.isdigit():
                # Unqualified column: check if it matches any column in the referenced tables
                # Ignore common alias outputs or pseudo-columns
                matches = [t for t in referenced_tables if cname in APPROVED_TABLES.get(t, [])]
                if not matches and cname not in ("true", "false", "date", "interval", "null"):
                    # Check if it might be an alias defined in SELECT
                    select_aliases = {s.alias.lower() for s in parsed.find_all(exp.Alias) if s.alias}
                    if cname not in select_aliases:
                        return False, f"Schema Validation Error: Column '{cname}' does not exist in any of the referenced tables ({', '.join(referenced_tables)}).", None

    return True, None, parsed


def execute_readonly_sql(db: Session, query: str, max_rows: int = 100) -> Tuple[List[str], List[Dict[str, Any]], Optional[str]]:
    """
    Execute read-only SQL with strict safety timeouts and limits.
    """
    clean_sql = query.strip().rstrip(";")
    # Ensure LIMIT clause
    if not re.search(r"\bLIMIT\s+\d+\b", clean_sql, re.IGNORECASE):
        clean_sql = f"{clean_sql} LIMIT {max_rows}"

    try:
        # Set session to read-only with 5s timeout
        db.execute(text("SET TRANSACTION READ ONLY;"))
        db.execute(text("SET statement_timeout = 5000;"))
        
        cursor = db.execute(text(clean_sql))
        columns = list(cursor.keys())
        rows = cursor.fetchall()

        results = []
        for r in rows:
            row_dict = {}
            for col, val in zip(columns, r):
                if isinstance(val, (datetime, date)):
                    row_dict[col] = str(val)
                elif hasattr(val, "__float__"):
                    row_dict[col] = float(val) if isinstance(val, int) is False else val
                else:
                    row_dict[col] = val
            results.append(row_dict)

        return columns, results, None
    except Exception as e:
        logger.error(f"SQL Execution Error: {e}")
        return [], [], str(e)
    finally:
        # Reset transaction state
        try:
            db.rollback()
        except Exception:
            pass


def _generate_sql_with_llm(question: str, history: List[Dict[str, str]], error_feedback: Optional[str] = None) -> str:
    """Invoke Groq / LangChain Llama 3.3 to generate PostgreSQL query."""
    groq_key = getattr(settings, "GROQ_API_KEY", "") or os.environ.get("GROQ_API_KEY", "")
    schema_text = get_schema_prompt_text()

    system_prompt = f"""You are a PostgreSQL Text-to-SQL assistant for the Prashant Group Management System.
Your responsibility is to convert natural-language questions into accurate PostgreSQL SELECT queries.

STRICT RULES:
1. Use only the database schema provided to you.
2. Never invent table names.
3. Never invent column names.
4. Never assume relationships that are not present in the schema.
5. Generate SELECT queries only.
6. Never generate INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE, or other modification statements.
7. Never generate multiple SQL statements.
8. Use correct JOIN conditions based on actual database relationships.
9. Handle date filters accurately (e.g. today is {date.today().isoformat()}).
10. Use appropriate aggregate functions (COUNT, SUM, AVG) and GROUP BY.
11. If a column or table is unavailable, do not guess.
12. If the question cannot be answered using the available schema, return: SELECT 'UNSUPPORTED' AS status;
13. Output ONLY the raw SQL query. Do NOT include markdown code blocks, do not include explanations, do not include backticks.

{schema_text}
"""

    messages = [{"role": "system", "content": system_prompt}]

    # Include conversation context
    for turn in history[-3:]:
        messages.append({"role": "user", "content": turn["question"]})
        if turn.get("sql"):
            messages.append({"role": "assistant", "content": turn["sql"]})

    user_msg = f"Question: {question}"
    if error_feedback:
        user_msg += f"\n\nPREVIOUS GENERATION ERROR:\n{error_feedback}\nPlease correct the SQL query using only the approved schema."

    messages.append({"role": "user", "content": user_msg})

    if groq_key:
        models_to_try = [
            getattr(settings, "GROQ_MODEL", None) or "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b"
        ]
        models_to_try = list(dict.fromkeys([m for m in models_to_try if m]))
        
        from groq import Groq
        client = Groq(api_key=groq_key)

        for model_name in models_to_try:
            try:
                logger.info(f"Text-to-SQL trying Groq model: {model_name}")
                completion = client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    temperature=0.0,
                    max_tokens=600,
                )
                raw_sql = completion.choices[0].message.content.strip()
                # Clean markdown codeblocks if present
                raw_sql = re.sub(r"^```(?:sql)?\s*", "", raw_sql, flags=re.IGNORECASE)
                raw_sql = re.sub(r"\s*```$", "", raw_sql)
                # Strip any thinking tags (some models include <think> blocks)
                raw_sql = re.sub(r"<think>.*?</think>", "", raw_sql, flags=re.DOTALL).strip()
                if raw_sql:
                    logger.info(f"LLM ({model_name}) generated SQL: {raw_sql}")
                    return raw_sql.strip()
            except Exception as e:
                logger.warning(f"Groq API call error with {model_name}: {e}")

    # Offline Intelligent Fallback Engine (runs when GROQ_API_KEY is not yet configured or offline)
    return _rule_based_fallback_sql(question)


def _rule_based_fallback_sql(question: str) -> str:
    """Heuristic Text-to-SQL for standard questions when offline or API key pending."""
    q = question.lower()
    today = date.today().isoformat()

    # Worker Analytics
    if "how many workers" in q and "amazon" in q:
        return "SELECT COUNT(*) AS amazon_worker_count FROM deployments d JOIN worker_profiles wp ON d.id = wp.deployment_id WHERE LOWER(d.company) LIKE '%amazon%' AND d.is_active = TRUE;"
    if "workers assigned to amazon" in q or "workers working in amazon" in q or "show the workers assigned to amazon" in q:
        return "SELECT d.worker_id_str, cp.full_name, d.company, d.job_role, d.shift, d.area FROM deployments d JOIN worker_profiles wp ON d.id = wp.deployment_id JOIN job_applications ja ON d.application_id = ja.id JOIN candidate_profiles cp ON ja.candidate_id = cp.id WHERE LOWER(d.company) LIKE '%amazon%' AND d.is_active = TRUE;"
    if "company-wise worker" in q or "company wise worker" in q:
        return "SELECT d.company, COUNT(*) AS active_workers FROM deployments d WHERE d.is_active = TRUE GROUP BY d.company ORDER BY active_workers DESC;"
    if "how many workers are currently active" in q or "active worker" in q:
        return "SELECT COUNT(*) AS active_workers FROM deployments WHERE is_active = TRUE;"
    if "how many workers are registered" in q or "total worker" in q:
        return "SELECT COUNT(*) AS total_registered_workers FROM worker_profiles;"
    if "joined this month" in q:
        return f"SELECT COUNT(*) AS workers_joined_this_month FROM deployments WHERE joining_date >= '{date.today().strftime('%Y-%m-01')}';"

    # Attendance Analytics
    if "present today" in q or "attended today" in q:
        return f"SELECT COUNT(*) AS present_workers_today FROM attendances WHERE date = '{today}' AND status = 'PRESENT';"
    if "absent" in q and ("yesterday" in q or "today" in q):
        return f"SELECT d.worker_id_str, cp.full_name, d.company, a.status, a.date FROM attendances a JOIN worker_profiles wp ON a.worker_id = wp.id JOIN deployments d ON wp.deployment_id = d.id JOIN job_applications ja ON d.application_id = ja.id JOIN candidate_profiles cp ON ja.candidate_id = cp.id WHERE a.status = 'ABSENT' ORDER BY a.date DESC LIMIT 20;"
    if "attendance report" in q or "attendance statistics" in q or "attendance" in q:
        return "SELECT d.company, a.status, COUNT(*) AS count FROM attendances a JOIN worker_profiles wp ON a.worker_id = wp.id JOIN deployments d ON wp.deployment_id = d.id GROUP BY d.company, a.status ORDER BY d.company;"

    # Leave Analytics
    if "on leave" in q:
        return "SELECT d.worker_id_str, cp.full_name, d.company, a.date FROM attendances a JOIN worker_profiles wp ON a.worker_id = wp.id JOIN deployments d ON wp.deployment_id = d.id JOIN job_applications ja ON d.application_id = ja.id JOIN candidate_profiles cp ON ja.candidate_id = cp.id WHERE a.status = 'LEAVE' ORDER BY a.date DESC;"

    # Payroll Analytics
    if "total salary" in q or "salary paid" in q:
        return "SELECT month, year, SUM(basic_salary) AS total_basic, SUM(net_salary) AS total_disbursed, COUNT(*) AS total_payrolls FROM payrolls WHERE status = 'PAID' GROUP BY month, year ORDER BY year DESC, month DESC;"
    if "company-wise salary" in q or "salary expenses" in q:
        return "SELECT d.company, SUM(p.net_salary) AS total_salary_expense, COUNT(p.id) AS workers_paid FROM payrolls p JOIN worker_profiles wp ON p.worker_id = wp.id JOIN deployments d ON wp.deployment_id = d.id GROUP BY d.company ORDER BY total_salary_expense DESC;"
    if "pending salary" in q:
        return "SELECT d.worker_id_str, cp.full_name, d.company, p.month, p.year, p.net_salary, p.status FROM payrolls p JOIN worker_profiles wp ON p.worker_id = wp.id JOIN deployments d ON wp.deployment_id = d.id JOIN job_applications ja ON d.application_id = ja.id JOIN candidate_profiles cp ON ja.candidate_id = cp.id WHERE p.status = 'PENDING';"
    if "salary" in q or "payroll" in q:
        return "SELECT month, year, SUM(net_salary) AS total_disbursed, COUNT(*) AS count FROM payrolls GROUP BY month, year ORDER BY year DESC, month DESC;"

    # Complaints Analytics
    if "how many complaints" in q or "pending complaints" in q:
        return "SELECT status, COUNT(*) AS complaint_count FROM complaints GROUP BY status;"
    if "unresolved complaints" in q or "complaint" in q:
        return "SELECT c.id, c.title, c.description, c.status, d.company, cp.full_name AS worker_name FROM complaints c JOIN worker_profiles wp ON c.worker_id = wp.id JOIN deployments d ON wp.deployment_id = d.id JOIN job_applications ja ON d.application_id = ja.id JOIN candidate_profiles cp ON ja.candidate_id = cp.id WHERE c.status != 'RESOLVED' ORDER BY c.created_at DESC;"

    # Supervisor Analytics
    if "supervisor" in q:
        return "SELECT sp.name AS supervisor_name, sp.area, sp.assigned_company, COUNT(d.id) AS assigned_workers FROM supervisor_profiles sp LEFT JOIN deployments d ON sp.id = d.supervisor_id WHERE sp.is_approved = TRUE GROUP BY sp.id, sp.name, sp.area, sp.assigned_company ORDER BY assigned_workers DESC;"

    # Recruitment & Job Analytics
    if "job" in q or "vacanc" in q or "opening" in q:
        return "SELECT title, company, role, location, vacancies, salary, shift FROM jobs WHERE is_active = TRUE ORDER BY id DESC;"
    if "waiting for approval" in q or "pending candidate" in q:
        return "SELECT COUNT(*) AS pending_candidates FROM candidate_profiles cp LEFT JOIN job_applications ja ON cp.id = ja.candidate_id WHERE ja.status = 'APPLIED' OR ja.id IS NULL;"
    if "how many candidates were selected" in q or "selected candidate" in q:
        return "SELECT COUNT(*) AS selected_candidates FROM job_applications WHERE status = 'SELECTED';"
    if "recruitment statistics" in q or "application statistics" in q or "candidate" in q:
        return "SELECT status, COUNT(*) AS application_count FROM job_applications GROUP BY status ORDER BY application_count DESC;"
    if "user" in q or "admin" in q or "account" in q:
        return "SELECT role, COUNT(*) AS user_count FROM users GROUP BY role;"
    if "worker" in q or "deployment" in q:
        return "SELECT d.company, COUNT(*) AS active_workers FROM deployments d WHERE d.is_active = TRUE GROUP BY d.company ORDER BY active_workers DESC;"

    # Fallback when question is completely ambiguous/unrecognized
    return "SELECT 'UNRECOGNIZED_QUERY' AS status, 'Please ask specifically about workers, attendance, payroll, complaints, jobs, or supervisors' AS guidance;"


def _synthesize_natural_language_answer(question: str, query: str, columns: List[str], rows: List[Dict[str, Any]]) -> str:
    """Convert SQL execution results into a human-readable natural language summary."""
    groq_key = getattr(settings, "GROQ_API_KEY", "") or os.environ.get("GROQ_API_KEY", "")

    if not rows:
        return "According to the database records, no matching data was found for your query."

    # Check if query was unrecognized
    if rows and any(r.get("status") == "UNRECOGNIZED_QUERY" for r in rows):
        return (
            f"I couldn't generate a specific database query for: *\"{question}\"*\n\n"
            "Here are some questions you can ask me:\n"
            "- **Workers:** *\"How many workers are assigned to Amazon?\"* or *\"Show company-wise worker counts\"*\n"
            "- **Attendance:** *\"Who was absent yesterday?\"* or *\"Show attendance statistics\"*\n"
            "- **Payroll:** *\"What is the total salary paid this month?\"* or *\"Show pending salaries\"*\n"
            "- **Complaints:** *\"How many complaints are pending?\"*\n"
            "- **Jobs & Recruitment:** *\"What jobs are currently open?\"* or *\"Show application statistics\"*"
        )

    if groq_key:
        models_to_try = [
            getattr(settings, "GROQ_MODEL", None) or "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b"
        ]
        models_to_try = list(dict.fromkeys([m for m in models_to_try if m]))
        prompt = f"""You are the AI Analytics Assistant for the Prashant Group Management System.
The administrator asked: "{question}"

The SQL query executed:
{query}

The database returned the following records ({len(rows)} rows):
{json.dumps(rows[:30], indent=2)}

Instructions:
1. Provide a direct, professional, natural-language answer to the administrator's question.
2. If the data is tabular, display a clean Markdown table with headers.
3. If there are single summary numbers, highlight them clearly.
4. Do NOT make up any numbers or data not present in the results.
5. Be concise and business-oriented.
6. Do NOT include any thinking tags or internal reasoning.
"""
        from groq import Groq
        client = Groq(api_key=groq_key)

        for model_name in models_to_try:
            try:
                completion = client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                    max_tokens=600,
                )
                answer = completion.choices[0].message.content.strip()
                # Strip any thinking tags
                answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()
                if answer:
                    return answer
            except Exception as e:
                logger.warning(f"Groq response generation fallback with {model_name}: {e}")

    # Fallback formatting when running offline
    if len(rows) == 1 and len(columns) == 1:
        val = list(rows[0].values())[0]
        col_name = columns[0].replace("_", " ").title()
        return f"According to the database records, the **{col_name}** is **{val}**."

    # Format as markdown table
    header = "| " + " | ".join([c.replace("_", " ").title() for c in columns]) + " |"
    divider = "| " + " | ".join(["---" for _ in columns]) + " |"
    row_lines = []
    for r in rows[:15]:
        vals = [str(r.get(c, "—")) for c in columns]
        row_lines.append("| " + " | ".join(vals) + " |")

    table_md = "\n".join([header, divider] + row_lines)
    suffix = f"\n\n*(Showing top {min(len(rows), 15)} of {len(rows)} records)*" if len(rows) > 15 else ""
    return f"Here are the database results for your request:\n\n{table_md}{suffix}"


def process_admin_question(db: Session, user_id: int, question: str, max_retries: int = 3) -> Dict[str, Any]:
    """
    Complete Text-to-SQL Workflow with self-correction retry loop:
    1. Generate SQL with Llama 3.3
    2. Validate with SQLGlot AST & Schema
    3. Auto-retry on error up to max_retries
    4. Execute safely in read-only mode
    5. Generate natural-language answer
    6. Persist to conversational history
    """
    clean_q = question.strip()
    history = get_conversation_history(user_id)
    attempt = 0
    last_error = None
    final_sql = None
    parsed_ast = None

    while attempt < max_retries:
        attempt += 1
        logger.info(f"Text-to-SQL attempt {attempt}/{max_retries} for question: {clean_q}")
        
        # Step 1: Generate SQL query
        raw_sql = _generate_sql_with_llm(clean_q, history, error_feedback=last_error)
        
        # Step 2: Validate SQL syntax, AST, DQL, and Schema
        is_valid, validation_err, ast_tree = validate_sql(raw_sql)
        
        if is_valid:
            final_sql = raw_sql
            parsed_ast = ast_tree
            break
        else:
            logger.warning(f"Validation failed (Attempt {attempt}): {validation_err}")
            last_error = validation_err
            # If critical security violation (non-SELECT), abort without retry
            if "DQL Security Violation" in validation_err:
                return {
                    "success": False,
                    "status": "error",
                    "error": validation_err,
                    "sql": raw_sql,
                    "generated_sql": raw_sql,
                    "answer": f"**Security Error:** {validation_err}",
                    "response": f"**Security Error:** {validation_err}",
                    "attempts": attempt,
                    "execution_time_ms": 0,
                    "columns": [],
                    "rows": []
                }

    if not final_sql:
        return {
            "success": False,
            "status": "error",
            "error": f"Failed to generate valid SQL query after {max_retries} attempts: {last_error}",
            "sql": None,
            "generated_sql": None,
            "answer": f"I couldn't generate a valid database query for that question. Reason: {last_error}",
            "response": f"I couldn't generate a valid database query for that question. Reason: {last_error}",
            "attempts": attempt,
            "execution_time_ms": 0,
            "columns": [],
            "rows": []
        }

    # Step 3: Execute SQL in read-only mode
    start_t = datetime.now()
    cols, rows, exec_err = execute_readonly_sql(db, final_sql)
    exec_time = int((datetime.now() - start_t).total_seconds() * 1000)

    if exec_err:
        return {
            "success": False,
            "status": "error",
            "error": f"Database Execution Error: {exec_err}",
            "sql": final_sql,
            "generated_sql": final_sql,
            "answer": f"The query could not be executed on PostgreSQL: {exec_err}",
            "response": f"The query could not be executed on PostgreSQL: {exec_err}",
            "attempts": attempt,
            "execution_time_ms": exec_time,
            "columns": [],
            "rows": []
        }

    # Step 4: Convert results to Natural Language response
    nl_answer = _synthesize_natural_language_answer(clean_q, final_sql, cols, rows)

    # Step 5: Save turn in conversational memory
    add_conversation_turn(user_id, clean_q, nl_answer, final_sql)

    return {
        "success": True,
        "status": "success",
        "question": clean_q,
        "sql": final_sql,
        "generated_sql": final_sql,
        "answer": nl_answer,
        "response": nl_answer,
        "columns": cols,
        "rows": rows[:50],  # Return up to 50 rows for frontend table rendering
        "total_records": len(rows),
        "execution_time_ms": exec_time,
        "attempts": attempt
    }
