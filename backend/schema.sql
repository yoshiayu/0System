BEGIN;

-- users table
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(512) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_username ON users (username);

-- proposals table
CREATE TABLE IF NOT EXISTS proposals (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
    input_hash VARCHAR(64) NOT NULL,
    project_name VARCHAR(255) NOT NULL,
    company_name VARCHAR(255) NOT NULL,
    product_name VARCHAR(255) NOT NULL,
    product_description TEXT NOT NULL,
    target_customer TEXT NOT NULL,
    competitors JSONB NOT NULL,
    goal TEXT NOT NULL,
    notes TEXT NOT NULL,
    product_summary TEXT NOT NULL,
    market_hypothesis TEXT NOT NULL,
    customer_problem_hypothesis TEXT NOT NULL,
    persona TEXT NOT NULL,
    customer_journey JSONB NOT NULL,
    recommended_actions JSONB NOT NULL,
    proposal_draft TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_proposals_project_name_not_blank CHECK (LENGTH(BTRIM(project_name)) > 0),
    CONSTRAINT ck_proposals_company_name_not_blank CHECK (LENGTH(BTRIM(company_name)) > 0),
    CONSTRAINT ck_proposals_product_name_not_blank CHECK (LENGTH(BTRIM(product_name)) > 0)
);

CREATE INDEX IF NOT EXISTS idx_proposals_created_at ON proposals (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_proposals_input_hash ON proposals (input_hash);
CREATE INDEX IF NOT EXISTS idx_proposals_user_id ON proposals (user_id);
CREATE INDEX IF NOT EXISTS idx_proposals_project_name ON proposals (project_name);
CREATE INDEX IF NOT EXISTS idx_proposals_company_name ON proposals (company_name);

-- updated_at auto update trigger
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_set_updated_at_on_proposals ON proposals;
CREATE TRIGGER trg_set_updated_at_on_proposals
BEFORE UPDATE ON proposals
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMIT;
