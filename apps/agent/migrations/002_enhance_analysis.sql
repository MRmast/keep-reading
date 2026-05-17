-- Enhance paper analysis schema

ALTER TABLE papers ADD COLUMN topics TEXT DEFAULT '[]';
ALTER TABLE papers ADD COLUMN innovation_score REAL;
ALTER TABLE papers ADD COLUMN relevance_score REAL;
ALTER TABLE papers ADD COLUMN user_direction TEXT;

ALTER TABLE paper_analyses ADD COLUMN innovation_points TEXT DEFAULT '[]';
ALTER TABLE paper_analyses ADD COLUMN relevance_analysis TEXT;
ALTER TABLE paper_analyses ADD COLUMN reference_value TEXT;
