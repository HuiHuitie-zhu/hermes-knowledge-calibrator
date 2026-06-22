-- SQLite schema enhancement for knowledge.db
-- Adds field for knowledge calibration: confidence, source_type, decay tracking

ALTER TABLE notes ADD COLUMN confidence REAL DEFAULT 0.8;
ALTER TABLE notes ADD COLUMN last_verified TEXT;
ALTER TABLE notes ADD COLUMN source_type TEXT DEFAULT 'reference';
ALTER TABLE notes ADD COLUMN usage_count INTEGER DEFAULT 0;
ALTER TABLE notes ADD COLUMN success_count INTEGER DEFAULT 0;
ALTER TABLE notes ADD COLUMN fail_count INTEGER DEFAULT 0;

-- source_type taxonomy:
--   rule       → hard constraints, agent must follow
--   checklist  → actionable check items, verify one by one
--   trap       → known failure patterns
--   standard   → quality/review criteria
--   case       → reference cases (success/failure)
--   reference  → general reference material
--   doc/note   → free-form notes

-- Example entry for reference:
-- INSERT INTO notes (title, content_raw, tags_text, source_type, confidence, last_verified)
-- VALUES (
--   'Python delivery checklist',
--   'Before delivering Python code:\n1. pytest all green\n2. mypy --strict no errors\n3. All public functions have docstrings\n4. No side effects in f-strings\n5. Newline at end of file',
--   'python,standard,code-review',
--   'standard',
--   0.9,
--   date('now')
-- );
