"""
Tests for PRASHANT-SQL Complex Query Engine:
1. CTE (WITH ... AS (...)) validation & alias resolution
2. Window functions (RANK() OVER, SUM() OVER) + 5-table JOINs
3. FK Join-Graph BFS shortest-path resolver
4. Strict DQL-only security enforcement (blocking DML CTEs, DROP, pg_sleep)
5. Live PostgreSQL read-only complex query execution
"""

import pytest
from backend.app.services.text_to_sql_service import (
    validate_sql,
    resolve_join_paths,
    classify_query_complexity,
    execute_readonly_sql,
)
from backend.app.database.session import SessionLocal


def test_cte_and_window_function_validation():
    complex_sql = """
    WITH company_payroll AS (
        SELECT
            d.company,
            cp.full_name,
            p.net_salary,
            RANK() OVER (PARTITION BY d.company ORDER BY p.net_salary DESC) AS salary_rank
        FROM payrolls p
        JOIN worker_profiles wp ON p.worker_id = wp.id
        JOIN deployments d ON wp.deployment_id = d.id
        JOIN job_applications ja ON d.application_id = ja.id
        JOIN candidate_profiles cp ON ja.candidate_id = cp.id
        WHERE d.is_active = TRUE
    )
    SELECT company, full_name, net_salary, salary_rank
    FROM company_payroll
    WHERE salary_rank <= 3
    """
    ok, err, ast = validate_sql(complex_sql)
    assert ok is True, f"CTE + Window SQL failed validation: {err}"
    assert ast is not None


def test_subquery_and_having_validation():
    sub_sql = """
    SELECT sub.company, sub.total_workers
    FROM (
        SELECT d.company, COUNT(wp.id) AS total_workers
        FROM deployments d
        JOIN worker_profiles wp ON d.id = wp.deployment_id
        GROUP BY d.company
        HAVING COUNT(wp.id) >= 1
    ) sub
    ORDER BY sub.total_workers DESC
    """
    ok, err, _ = validate_sql(sub_sql)
    assert ok is True, f"Subquery + HAVING failed validation: {err}"


def test_security_blocks_malicious_queries():
    bad_queries = [
        "DROP TABLE users;",
        "WITH del AS (DELETE FROM users RETURNING id) SELECT * FROM del;",
        "SELECT pg_sleep(5);",
        "SELECT * INTO temp_users FROM users;",
        "SELECT secret_col FROM users;",
    ]
    for q in bad_queries:
        ok, err, _ = validate_sql(q)
        assert ok is False, f"Malicious query unexpectedly passed: {q}"
        assert err is not None


def test_join_graph_bfs_and_complexity():
    q = "Rank the top 3 companies by total salary paid and worker attendance count"
    assert classify_query_complexity(q) == "CTE_WINDOW_ANALYTICAL"
    paths = resolve_join_paths(q)
    assert len(paths) >= 1
    joined_str = " | ".join(paths)
    assert "worker_profiles" in joined_str
    assert "deployments" in joined_str


def test_live_complex_cte_execution_on_postgres():
    db = SessionLocal()
    try:
        sql = """
        WITH job_summary AS (
            SELECT company, COUNT(*) AS active_jobs, COALESCE(SUM(vacancies), 0) AS total_vacancies
            FROM jobs
            WHERE is_active = TRUE
            GROUP BY company
        )
        SELECT company, active_jobs, total_vacancies,
               RANK() OVER (ORDER BY total_vacancies DESC) AS demand_rank
        FROM job_summary
        """
        ok, err, _ = validate_sql(sql)
        assert ok is True, err
        cols, rows, exec_err = execute_readonly_sql(db, sql)
        assert exec_err is None, f"Postgres execution failed: {exec_err}"
        assert "demand_rank" in cols
    finally:
        db.close()
