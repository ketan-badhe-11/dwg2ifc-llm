-- Database initialization for dwg2ifc-llm
-- This script sets up the PostGIS extension and creates initial tables

-- Enable PostGIS extension for spatial operations
CREATE EXTENSION IF NOT EXISTS postgis;

-- Create projects table
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    units VARCHAR(10) CHECK (units IN ('mm', 'm', 'inches')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create members table (structural elements)
CREATE TABLE IF NOT EXISTS members (
    id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    type VARCHAR(50) CHECK (type IN ('column', 'beam', 'slab', 'wall', 'foundation', 'grid', 'opening', 'unknown')),
    geometry_raw JSONB,
    geom GEOMETRY(GEOMETRY, 4326),
    attributes JSONB,
    source_refs TEXT[],
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create spatial index on geometry
CREATE INDEX IF NOT EXISTS members_geom_idx ON members USING GIST (geom);

-- Create index on project_id for faster joins
CREATE INDEX IF NOT EXISTS members_project_idx ON members(project_id);

-- Create clashes table
CREATE TABLE IF NOT EXISTS clashes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    member_a_id UUID REFERENCES members(id) ON DELETE CASCADE,
    member_b_id UUID REFERENCES members(id) ON DELETE CASCADE,
    clash_geom GEOMETRY(GEOMETRY, 4326),
    intersection_type VARCHAR(50),
    severity VARCHAR(20) DEFAULT 'medium',
    resolved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create spatial index on clash geometry
CREATE INDEX IF NOT EXISTS clashes_geom_idx ON clashes USING GIST (clash_geom);

-- Create rules_violations table (optional for tracking rule checks)
CREATE TABLE IF NOT EXISTS rules_violations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    member_id UUID REFERENCES members(id) ON DELETE CASCADE,
    rule_name VARCHAR(100),
    severity VARCHAR(20) CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    message TEXT,
    resolved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index for faster queries
CREATE INDEX IF NOT EXISTS violations_member_idx ON rules_violations(member_id);
CREATE INDEX IF NOT EXISTS violations_project_idx ON rules_violations(project_id);

-- Insert sample project (optional, for testing)
-- Uncomment to pre-populate:
-- INSERT INTO projects (id, name, units) 
-- VALUES ('00000000-0000-0000-0000-000000000001', 'Sample Project', 'mm')
-- ON CONFLICT DO NOTHING;

-- Grant permissions (adjust as needed for your setup)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO user;

-- Print confirmation
DO $$ 
BEGIN 
    RAISE NOTICE 'Database initialized successfully!';
    RAISE NOTICE 'PostGIS extension enabled';
    RAISE NOTICE 'Tables created: projects, members, clashes, rules_violations';
END $$;

