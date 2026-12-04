-- Reverses 001_schema.sql. Destroys all application data.
DROP TABLE IF EXISTS audit_events, recommendations, analysis_runs, dataset_columns,
    uploaded_datasets, business_memberships, saved_opportunities, learning_plan_items,
    learning_plans, user_skills, career_profiles, learning_resources,
    role_skill_requirements, career_roles, skills, llm_usage, messages,
    workflow_events, agent_workflows, conversations, business_workspaces,
    password_reset_tokens, user_sessions, users CASCADE;
DROP FUNCTION IF EXISTS set_updated_at();
