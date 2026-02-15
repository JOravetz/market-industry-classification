CREATE TABLE sic_codes (
    sic_code TEXT PRIMARY KEY CHECK (LENGTH(sic_code) = 4 AND sic_code GLOB '[0-9][0-9][0-9][0-9]'),
    sic_name TEXT NOT NULL,
    group_code TEXT NOT NULL CHECK (LENGTH(group_code) = 2 AND group_code GLOB '[0-9][0-9]'),
    group_name TEXT NOT NULL,
    division_code CHAR(1) NOT NULL,
    division_name TEXT NOT NULL,
    url TEXT CHECK (url LIKE 'https://%'),
    sic_description TEXT NOT NULL,
    sic_examples TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for common lookups
CREATE INDEX idx_group_code ON sic_codes(group_code);
CREATE INDEX idx_division_code ON sic_codes(division_code);
CREATE INDEX idx_sic_name ON sic_codes(sic_name COLLATE NOCASE);  -- Case-insensitive search
