-- Phase 1: Read-only database discovery for the campaign AI project
-- Run these statements in DBeaver after selecting the Main connection/database.
-- These are SELECT-only queries; they do not modify data.

-- 1) Confirm the active database.
SELECT DATABASE() AS current_database, VERSION() AS mysql_version;

-- 2) Inventory all tables and approximate row counts in the selected database.
SELECT
    TABLE_SCHEMA,
    TABLE_NAME,
    TABLE_TYPE,
    ENGINE,
    TABLE_ROWS AS approximate_rows
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE()
ORDER BY TABLE_NAME;

-- 3) Inventory every column, including type and nullability.
SELECT
    TABLE_NAME,
    ORDINAL_POSITION,
    COLUMN_NAME,
    COLUMN_TYPE,
    IS_NULLABLE,
    COLUMN_KEY,
    EXTRA
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = DATABASE()
ORDER BY TABLE_NAME, ORDINAL_POSITION;

-- 4) Find likely campaign/template/message tables by table name.
SELECT
    TABLE_NAME,
    TABLE_ROWS AS approximate_rows
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE()
  AND (
      LOWER(TABLE_NAME) LIKE '%campaign%'
      OR LOWER(TABLE_NAME) LIKE '%template%'
      OR LOWER(TABLE_NAME) LIKE '%message%'
      OR LOWER(TABLE_NAME) LIKE '%channel%'
      OR LOWER(TABLE_NAME) LIKE '%rcs%'
      OR LOWER(TABLE_NAME) LIKE '%whatsapp%'
      OR LOWER(TABLE_NAME) LIKE '%email%'
      OR LOWER(TABLE_NAME) LIKE '%sms%'
  )
ORDER BY TABLE_NAME;

-- 5) Find likely campaign/content columns by column name.
SELECT
    TABLE_NAME,
    COLUMN_NAME,
    COLUMN_TYPE,
    IS_NULLABLE
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = DATABASE()
  AND (
      LOWER(COLUMN_NAME) LIKE '%campaign%'
      OR LOWER(COLUMN_NAME) LIKE '%template%'
      OR LOWER(COLUMN_NAME) LIKE '%message%'
      OR LOWER(COLUMN_NAME) LIKE '%content%'
      OR LOWER(COLUMN_NAME) LIKE '%body%'
      OR LOWER(COLUMN_NAME) LIKE '%text%'
      OR LOWER(COLUMN_NAME) LIKE '%param%'
      OR LOWER(COLUMN_NAME) LIKE '%variable%'
      OR LOWER(COLUMN_NAME) LIKE '%channel%'
  )
ORDER BY TABLE_NAME, ORDINAL_POSITION;
