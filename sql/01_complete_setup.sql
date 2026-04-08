-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Braedon Hill

-- =============================================================================
-- Snowflake SSRS Replacement Framework - COMPLETE SETUP SCRIPT
-- =============================================================================
-- Version: 1.0
-- Date: February 2026
-- Description: Complete Snowflake setup for SSRS replacement framework
-- =============================================================================

-- =====================================================
-- SECTION 1: DATABASE AND SCHEMA SETUP
-- =====================================================

USE ROLE ACCOUNTADMIN;

-- Create main database
CREATE DATABASE IF NOT EXISTS SKI_CO_SSRS_FRAMEWORK
    COMMENT = 'SSRS Replacement Framework for Ski Co.';

-- Create schemas
CREATE SCHEMA IF NOT EXISTS SKI_CO_SSRS_FRAMEWORK.CONFIG
    COMMENT = 'Configuration tables for reports, recipients, and system settings';

CREATE SCHEMA IF NOT EXISTS SKI_CO_SSRS_FRAMEWORK.ANALYTICS
    COMMENT = 'Analytics data tables (patients, claims, providers)';

CREATE SCHEMA IF NOT EXISTS SKI_CO_SSRS_FRAMEWORK.REPORTS
    COMMENT = 'Report execution logs, delivery tracking, and archives';

CREATE SCHEMA IF NOT EXISTS SKI_CO_SSRS_FRAMEWORK.STAGING
    COMMENT = 'Staging area for report generation and file output';

-- =====================================================
-- SECTION 2: WAREHOUSE SETUP
-- =====================================================

CREATE WAREHOUSE IF NOT EXISTS SSRS_REPORTING_WH
    WAREHOUSE_SIZE = 'X-SMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    COMMENT = 'Warehouse for SSRS report generation and Streamlit app';

-- =====================================================
-- SECTION 3: CONFIG SCHEMA TABLES
-- =====================================================

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.CONFIG;

-- Report Definitions Table
CREATE TABLE IF NOT EXISTS REPORT_DEFINITIONS (
    REPORT_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    REPORT_NAME VARCHAR(200) NOT NULL,
    REPORT_DESCRIPTION VARCHAR(2000),
    REPORT_CATEGORY VARCHAR(100),
    REPORT_QUERY TEXT NOT NULL,
    OUTPUT_FORMAT VARCHAR(20) DEFAULT 'CSV',
    SCHEDULE_CRON VARCHAR(100),
    IS_ACTIVE BOOLEAN DEFAULT TRUE,
    REQUIRES_ENCRYPTION BOOLEAN DEFAULT TRUE,
    REQUIRES_PHI BOOLEAN DEFAULT FALSE,
    CREATED_BY VARCHAR(100) DEFAULT CURRENT_USER(),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Recipients Table
CREATE TABLE IF NOT EXISTS RECIPIENTS (
    RECIPIENT_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    EMAIL_ADDRESS VARCHAR(320) NOT NULL,
    DISPLAY_NAME VARCHAR(200) NOT NULL,
    ORGANIZATION VARCHAR(200),
    IS_ACTIVE BOOLEAN DEFAULT TRUE,
    HAS_PHI_ACCESS BOOLEAN DEFAULT FALSE,
    REQUIRES_ENCRYPTION BOOLEAN DEFAULT TRUE,
    PGP_PUBLIC_KEY TEXT,
    CREATED_BY VARCHAR(100) DEFAULT CURRENT_USER(),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Report-Recipient Mapping Table
CREATE TABLE IF NOT EXISTS REPORT_RECIPIENTS (
    MAPPING_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    REPORT_ID VARCHAR(36) NOT NULL REFERENCES REPORT_DEFINITIONS(REPORT_ID),
    RECIPIENT_ID VARCHAR(36) NOT NULL REFERENCES RECIPIENTS(RECIPIENT_ID),
    RECIPIENT_TYPE VARCHAR(10) DEFAULT 'TO',  -- TO, CC, BCC
    IS_ACTIVE BOOLEAN DEFAULT TRUE,
    CREATED_BY VARCHAR(100) DEFAULT CURRENT_USER(),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- System Configuration Table
CREATE TABLE IF NOT EXISTS SYSTEM_CONFIG (
    CONFIG_KEY VARCHAR(100) PRIMARY KEY,
    CONFIG_VALUE VARCHAR(4000),
    DESCRIPTION VARCHAR(1000),
    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Insert default configuration
INSERT INTO SYSTEM_CONFIG (CONFIG_KEY, CONFIG_VALUE, DESCRIPTION) VALUES
    ('EMAIL_INTEGRATION', 'SSRS_EMAIL_INTEGRATION', 'Notification integration for email delivery'),
    ('DEFAULT_OUTPUT_FORMAT', 'CSV', 'Default report output format'),
    ('MAX_RETRY_ATTEMPTS', '3', 'Maximum retry attempts for failed deliveries'),
    ('ARCHIVE_RETENTION_DAYS', '365', 'Days to retain archived reports'),
    ('LINK_EXPIRY_HOURS', '24', 'Default hours before download links expire')
ON CONFLICT (CONFIG_KEY) DO NOTHING;

-- Audit Log Table
CREATE TABLE IF NOT EXISTS AUDIT_LOG (
    LOG_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    ACTION_TYPE VARCHAR(50),
    TABLE_NAME VARCHAR(100),
    RECORD_ID VARCHAR(36),
    OLD_VALUES VARIANT,
    NEW_VALUES VARIANT,
    PERFORMED_BY VARCHAR(100) DEFAULT CURRENT_USER(),
    PERFORMED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- =====================================================
-- SECTION 4: ANALYTICS SCHEMA TABLES (Sample Data)
-- =====================================================

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.ANALYTICS;

-- Patients Table (with PHI columns for masking demo)
CREATE TABLE IF NOT EXISTS PATIENTS (
    PATIENT_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    FIRST_NAME VARCHAR(100),
    LAST_NAME VARCHAR(100),
    DATE_OF_BIRTH DATE,
    SSN VARCHAR(11),
    EMAIL VARCHAR(320),
    PHONE VARCHAR(20),
    ADDRESS VARCHAR(500),
    CITY VARCHAR(100),
    STATE VARCHAR(2),
    ZIP_CODE VARCHAR(10),
    INSURANCE_ID VARCHAR(50),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Claims Table
CREATE TABLE IF NOT EXISTS CLAIMS (
    CLAIM_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    PATIENT_ID VARCHAR(36) REFERENCES PATIENTS(PATIENT_ID),
    CLAIM_DATE DATE,
    SERVICE_DATE DATE,
    PROCEDURE_CODE VARCHAR(20),
    DIAGNOSIS_CODE VARCHAR(20),
    PROVIDER_ID VARCHAR(36),
    BILLED_AMOUNT DECIMAL(12,2),
    ALLOWED_AMOUNT DECIMAL(12,2),
    PAID_AMOUNT DECIMAL(12,2),
    PAYER_NAME VARCHAR(200),
    CLAIM_STATUS VARCHAR(50),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Providers Table
CREATE TABLE IF NOT EXISTS PROVIDERS (
    PROVIDER_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    PROVIDER_NAME VARCHAR(200),
    SPECIALTY VARCHAR(100),
    NPI VARCHAR(20),
    TAX_ID VARCHAR(20),
    ADDRESS VARCHAR(500),
    CITY VARCHAR(100),
    STATE VARCHAR(2),
    PHONE VARCHAR(20),
    IS_ACTIVE BOOLEAN DEFAULT TRUE,
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- =====================================================
-- SECTION 5: REPORTS SCHEMA TABLES
-- =====================================================

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.REPORTS;

-- Delivery Log Table
CREATE TABLE IF NOT EXISTS DELIVERY_LOG (
    DELIVERY_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    REPORT_ID VARCHAR(36) NOT NULL,
    EXECUTION_ID VARCHAR(36) NOT NULL,
    RECIPIENT_EMAIL VARCHAR(320) NOT NULL,
    RECIPIENT_TYPE VARCHAR(10) DEFAULT 'TO',
    STATUS VARCHAR(50) DEFAULT 'PENDING',
    SENT_AT TIMESTAMP_NTZ,
    DELIVERED_AT TIMESTAMP_NTZ,
    FILE_NAME VARCHAR(500),
    FILE_SIZE_BYTES NUMBER(38,0),
    ROW_COUNT NUMBER(38,0),
    IS_ENCRYPTED BOOLEAN DEFAULT FALSE,
    IS_PHI_DATA BOOLEAN DEFAULT FALSE,
    ARCHIVE_PATH VARCHAR(1000),
    RETRY_COUNT NUMBER(38,0) DEFAULT 0,
    MAX_RETRIES NUMBER(38,0) DEFAULT 3,
    LAST_ERROR VARCHAR(4000),
    EMAIL_MESSAGE_ID VARCHAR(200),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Archive Catalog Table
CREATE TABLE IF NOT EXISTS ARCHIVE_CATALOG (
    ARCHIVE_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    REPORT_ID VARCHAR(36),
    EXECUTION_ID VARCHAR(36),
    FILE_NAME VARCHAR(500),
    FILE_PATH VARCHAR(1000),
    FILE_SIZE_BYTES NUMBER(38,0),
    ROW_COUNT NUMBER(38,0),
    FILE_HASH VARCHAR(64),
    IS_ENCRYPTED BOOLEAN DEFAULT FALSE,
    ENCRYPTION_KEY_ID VARCHAR(100),
    RETENTION_DATE DATE,
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Execution History Table
CREATE TABLE IF NOT EXISTS EXECUTION_HISTORY (
    EXECUTION_ID VARCHAR(36) DEFAULT UUID_STRING() PRIMARY KEY,
    REPORT_ID VARCHAR(36),
    STARTED_AT TIMESTAMP_NTZ,
    COMPLETED_AT TIMESTAMP_NTZ,
    STATUS VARCHAR(50),
    ROW_COUNT NUMBER(38,0),
    EXECUTION_TIME_MS NUMBER(38,0),
    ERROR_MESSAGE VARCHAR(4000),
    TRIGGERED_BY VARCHAR(100),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- =====================================================
-- SECTION 6: STAGES
-- =====================================================

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.STAGING;

-- Create internal stage for report output
CREATE STAGE IF NOT EXISTS REPORT_OUTPUT
    DIRECTORY = (ENABLE = TRUE)
    COMMENT = 'Stage for generated report files';

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.CONFIG;

-- Create stage for Streamlit app
CREATE STAGE IF NOT EXISTS STREAMLIT_STAGE
    DIRECTORY = (ENABLE = TRUE)
    COMMENT = 'Stage for Streamlit application files';

-- =====================================================
-- SECTION 7: DATA MASKING POLICIES
-- =====================================================

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.ANALYTICS;

-- Create masking policy for SSN
CREATE OR REPLACE MASKING POLICY SSN_MASK AS (val STRING) 
RETURNS STRING ->
    CASE 
        WHEN IS_ROLE_IN_SESSION('PHI_EXTRACT_ROLE') THEN val
        WHEN IS_ROLE_IN_SESSION('ACCOUNTADMIN') THEN val
        ELSE '***-**-' || RIGHT(val, 4)
    END;

-- Create masking policy for names
CREATE OR REPLACE MASKING POLICY NAME_MASK AS (val STRING) 
RETURNS STRING ->
    CASE 
        WHEN IS_ROLE_IN_SESSION('PHI_EXTRACT_ROLE') THEN val
        WHEN IS_ROLE_IN_SESSION('ACCOUNTADMIN') THEN val
        ELSE CONCAT(LEFT(val, 1), '****')
    END;

-- Create masking policy for email
CREATE OR REPLACE MASKING POLICY EMAIL_MASK AS (val STRING) 
RETURNS STRING ->
    CASE 
        WHEN IS_ROLE_IN_SESSION('PHI_EXTRACT_ROLE') THEN val
        WHEN IS_ROLE_IN_SESSION('ACCOUNTADMIN') THEN val
        ELSE CONCAT(LEFT(SPLIT_PART(val, '@', 1), 2), '****@', SPLIT_PART(val, '@', 2))
    END;

-- Create masking policy for date of birth
CREATE OR REPLACE MASKING POLICY DOB_MASK AS (val DATE) 
RETURNS DATE ->
    CASE 
        WHEN IS_ROLE_IN_SESSION('PHI_EXTRACT_ROLE') THEN val
        WHEN IS_ROLE_IN_SESSION('ACCOUNTADMIN') THEN val
        ELSE DATE_FROM_PARTS(YEAR(val), 1, 1)
    END;

-- Create masking policy for phone
CREATE OR REPLACE MASKING POLICY PHONE_MASK AS (val STRING) 
RETURNS STRING ->
    CASE 
        WHEN IS_ROLE_IN_SESSION('PHI_EXTRACT_ROLE') THEN val
        WHEN IS_ROLE_IN_SESSION('ACCOUNTADMIN') THEN val
        ELSE CONCAT('(***) ***-', RIGHT(val, 4))
    END;

-- Apply masking policies to PATIENTS table
ALTER TABLE PATIENTS MODIFY COLUMN SSN SET MASKING POLICY SSN_MASK;
ALTER TABLE PATIENTS MODIFY COLUMN FIRST_NAME SET MASKING POLICY NAME_MASK;
ALTER TABLE PATIENTS MODIFY COLUMN LAST_NAME SET MASKING POLICY NAME_MASK;
ALTER TABLE PATIENTS MODIFY COLUMN EMAIL SET MASKING POLICY EMAIL_MASK;
ALTER TABLE PATIENTS MODIFY COLUMN DATE_OF_BIRTH SET MASKING POLICY DOB_MASK;
ALTER TABLE PATIENTS MODIFY COLUMN PHONE SET MASKING POLICY PHONE_MASK;

-- =====================================================
-- SECTION 8: ROLES
-- =====================================================

USE ROLE ACCOUNTADMIN;

-- Create PHI access role
CREATE ROLE IF NOT EXISTS PHI_EXTRACT_ROLE
    COMMENT = 'Role with access to unmasked PHI data';

-- Create non-PHI role
CREATE ROLE IF NOT EXISTS NOPHI_EXTRACT_ROLE
    COMMENT = 'Role with only masked data access';

-- Grant permissions
GRANT USAGE ON DATABASE SKI_CO_SSRS_FRAMEWORK TO ROLE PHI_EXTRACT_ROLE;
GRANT USAGE ON DATABASE SKI_CO_SSRS_FRAMEWORK TO ROLE NOPHI_EXTRACT_ROLE;

GRANT USAGE ON ALL SCHEMAS IN DATABASE SKI_CO_SSRS_FRAMEWORK TO ROLE PHI_EXTRACT_ROLE;
GRANT USAGE ON ALL SCHEMAS IN DATABASE SKI_CO_SSRS_FRAMEWORK TO ROLE NOPHI_EXTRACT_ROLE;

GRANT SELECT ON ALL TABLES IN DATABASE SKI_CO_SSRS_FRAMEWORK TO ROLE PHI_EXTRACT_ROLE;
GRANT SELECT ON ALL TABLES IN DATABASE SKI_CO_SSRS_FRAMEWORK TO ROLE NOPHI_EXTRACT_ROLE;

GRANT USAGE ON WAREHOUSE SSRS_REPORTING_WH TO ROLE PHI_EXTRACT_ROLE;
GRANT USAGE ON WAREHOUSE SSRS_REPORTING_WH TO ROLE NOPHI_EXTRACT_ROLE;

-- =====================================================
-- SECTION 9: EMAIL NOTIFICATION INTEGRATION
-- =====================================================

-- Create notification integration for internal emails
CREATE OR REPLACE NOTIFICATION INTEGRATION SSRS_EMAIL_INTEGRATION
    TYPE = EMAIL
    ENABLED = TRUE
    ALLOWED_RECIPIENTS = ('your.email@company.com')  -- Update with actual allowed emails
    COMMENT = 'Email integration for SSRS report delivery';

-- =====================================================
-- SECTION 10: EXTERNAL ACCESS FOR SENDGRID
-- =====================================================

-- Network rule for SendGrid API
CREATE OR REPLACE NETWORK RULE SKI_CO_SSRS_FRAMEWORK.CONFIG.SENDGRID_NETWORK_RULE
    TYPE = HOST_PORT
    MODE = EGRESS
    VALUE_LIST = ('api.sendgrid.com:443');

-- Network rule for AWS SES (future use)
CREATE OR REPLACE NETWORK RULE SKI_CO_SSRS_FRAMEWORK.CONFIG.AWS_SES_NETWORK_RULE
    TYPE = HOST_PORT
    MODE = EGRESS
    VALUE_LIST = ('email.us-west-2.amazonaws.com:443', 'email.us-east-1.amazonaws.com:443');

-- Secret for SendGrid API key
CREATE OR REPLACE SECRET SKI_CO_SSRS_FRAMEWORK.CONFIG.SENDGRID_API_KEY
    TYPE = GENERIC_STRING
    SECRET_STRING = 'PLACEHOLDER_API_KEY';  -- Replace with actual API key

-- Secret for AWS SES credentials (future use)
CREATE OR REPLACE SECRET SKI_CO_SSRS_FRAMEWORK.CONFIG.AWS_SES_CREDENTIALS
    TYPE = GENERIC_STRING
    SECRET_STRING = '{"access_key": "PLACEHOLDER", "secret_key": "PLACEHOLDER", "region": "us-west-2"}';

-- External access integration for SendGrid
CREATE OR REPLACE EXTERNAL ACCESS INTEGRATION SENDGRID_ACCESS_INTEGRATION
    ALLOWED_NETWORK_RULES = (SKI_CO_SSRS_FRAMEWORK.CONFIG.SENDGRID_NETWORK_RULE)
    ALLOWED_AUTHENTICATION_SECRETS = (SKI_CO_SSRS_FRAMEWORK.CONFIG.SENDGRID_API_KEY)
    ENABLED = TRUE;

-- =====================================================
-- SECTION 11: STORED PROCEDURES
-- =====================================================

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.CONFIG;

-- External email procedure (SendGrid)
CREATE OR REPLACE PROCEDURE SEND_EXTERNAL_EMAIL(
    recipient_email VARCHAR,
    recipient_name VARCHAR,
    subject VARCHAR,
    html_content VARCHAR,
    sender_email VARCHAR DEFAULT 'reports@skicodata.com',
    sender_name VARCHAR DEFAULT 'Ski Co. Data Services'
)
RETURNS VARIANT
LANGUAGE PYTHON
RUNTIME_VERSION = '3.11'
PACKAGES = ('requests', 'snowflake-snowpark-python')
HANDLER = 'send_email'
EXTERNAL_ACCESS_INTEGRATIONS = (SENDGRID_ACCESS_INTEGRATION)
SECRETS = ('sendgrid_key' = SKI_CO_SSRS_FRAMEWORK.CONFIG.SENDGRID_API_KEY)
AS
$$
import requests
import json
import _snowflake

def send_email(session, recipient_email, recipient_name, subject, html_content, sender_email, sender_name):
    api_key = _snowflake.get_generic_secret_string('sendgrid_key')
    
    # If placeholder, return demo mode message
    if api_key == 'PLACEHOLDER_API_KEY':
        return {
            'success': False,
            'mode': 'DEMO',
            'message': 'SendGrid API key not configured. Email would be sent to: ' + recipient_email,
            'recipient': recipient_email
        }
    
    url = 'https://api.sendgrid.com/v3/mail/send'
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    data = {
        'personalizations': [{
            'to': [{'email': recipient_email, 'name': recipient_name}]
        }],
        'from': {'email': sender_email, 'name': sender_name},
        'subject': subject,
        'content': [{'type': 'text/html', 'value': html_content}]
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        
        if response.status_code in [200, 202]:
            return {
                'success': True,
                'status_code': response.status_code,
                'recipient': recipient_email,
                'message': 'Email sent successfully'
            }
        else:
            return {
                'success': False,
                'status_code': response.status_code,
                'recipient': recipient_email,
                'error': response.text
            }
    except Exception as e:
        return {
            'success': False,
            'recipient': recipient_email,
            'error': str(e)
        }
$$;

-- =====================================================
-- SECTION 12: SAMPLE DATA
-- =====================================================

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.ANALYTICS;

-- Insert sample patients
INSERT INTO PATIENTS (FIRST_NAME, LAST_NAME, DATE_OF_BIRTH, SSN, EMAIL, PHONE, ADDRESS, CITY, STATE, ZIP_CODE, INSURANCE_ID)
SELECT * FROM VALUES
    ('John', 'Smith', '1985-03-15', '123-45-6789', 'john.smith@email.com', '(555) 123-4567', '123 Main St', 'Boston', 'MA', '02101', 'INS001'),
    ('Sarah', 'Johnson', '1990-07-22', '234-56-7890', 'sarah.j@email.com', '(555) 234-5678', '456 Oak Ave', 'Cambridge', 'MA', '02139', 'INS002'),
    ('Michael', 'Williams', '1978-11-08', '345-67-8901', 'mwilliams@email.com', '(555) 345-6789', '789 Elm St', 'Somerville', 'MA', '02143', 'INS003'),
    ('Emily', 'Brown', '1995-01-30', '456-78-9012', 'emily.b@email.com', '(555) 456-7890', '321 Pine Rd', 'Brookline', 'MA', '02445', 'INS004'),
    ('David', 'Davis', '1982-09-14', '567-89-0123', 'ddavis@email.com', '(555) 567-8901', '654 Maple Dr', 'Newton', 'MA', '02458', 'INS005')
WHERE NOT EXISTS (SELECT 1 FROM PATIENTS LIMIT 1);

-- Insert sample claims
INSERT INTO CLAIMS (PATIENT_ID, CLAIM_DATE, SERVICE_DATE, PROCEDURE_CODE, DIAGNOSIS_CODE, BILLED_AMOUNT, ALLOWED_AMOUNT, PAID_AMOUNT, PAYER_NAME, CLAIM_STATUS)
SELECT 
    p.PATIENT_ID,
    DATEADD('day', -seq4() * 7, CURRENT_DATE()),
    DATEADD('day', -seq4() * 7 - 2, CURRENT_DATE()),
    CASE MOD(seq4(), 4) WHEN 0 THEN '99213' WHEN 1 THEN '99214' WHEN 2 THEN '99215' ELSE '99212' END,
    CASE MOD(seq4(), 3) WHEN 0 THEN 'J06.9' WHEN 1 THEN 'M54.5' ELSE 'E11.9' END,
    ROUND(UNIFORM(100, 500, RANDOM()), 2),
    ROUND(UNIFORM(80, 400, RANDOM()), 2),
    ROUND(UNIFORM(60, 350, RANDOM()), 2),
    CASE MOD(seq4(), 3) WHEN 0 THEN 'Blue Cross' WHEN 1 THEN 'Aetna' ELSE 'United Health' END,
    CASE MOD(seq4(), 4) WHEN 0 THEN 'PAID' WHEN 1 THEN 'PENDING' WHEN 2 THEN 'DENIED' ELSE 'PAID' END
FROM PATIENTS p, TABLE(GENERATOR(ROWCOUNT => 3))
WHERE NOT EXISTS (SELECT 1 FROM CLAIMS LIMIT 1);

-- Insert sample providers
INSERT INTO PROVIDERS (PROVIDER_NAME, SPECIALTY, NPI, TAX_ID, ADDRESS, CITY, STATE, PHONE)
SELECT * FROM VALUES
    ('Dr. Robert Chen', 'Internal Medicine', '1234567890', '12-3456789', '100 Health Plan Co.l Plaza', 'Boston', 'MA', '(617) 555-1000'),
    ('Dr. Lisa Park', 'Family Medicine', '2345678901', '23-4567890', '200 Health Center', 'Cambridge', 'MA', '(617) 555-2000'),
    ('Dr. James Wilson', 'Cardiology', '3456789012', '34-5678901', '300 Heart Institute', 'Boston', 'MA', '(617) 555-3000')
WHERE NOT EXISTS (SELECT 1 FROM PROVIDERS LIMIT 1);

-- =====================================================
-- SECTION 13: SAMPLE REPORT DEFINITIONS
-- =====================================================

USE SCHEMA SKI_CO_SSRS_FRAMEWORK.CONFIG;

INSERT INTO REPORT_DEFINITIONS (REPORT_NAME, REPORT_DESCRIPTION, REPORT_CATEGORY, REPORT_QUERY, OUTPUT_FORMAT, REQUIRES_PHI)
SELECT * FROM VALUES
    ('Daily Patient Summary', 'Summary of patient demographics', 'Patient', 
     'SELECT PATIENT_ID, FIRST_NAME, LAST_NAME, DATE_OF_BIRTH, CITY, STATE FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.PATIENTS', 
     'CSV', TRUE),
    ('Claims Analysis', 'Claims summary by payer', 'Claims',
     'SELECT CLAIM_ID, CLAIM_DATE, PROCEDURE_CODE, DIAGNOSIS_CODE, BILLED_AMOUNT, PAID_AMOUNT, PAYER_NAME, CLAIM_STATUS FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.CLAIMS',
     'CSV', FALSE),
    ('Provider Performance', 'Provider activity metrics', 'Operational',
     'SELECT PROVIDER_NAME, SPECIALTY, NPI, CITY, STATE FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.PROVIDERS',
     'CSV', FALSE)
WHERE NOT EXISTS (SELECT 1 FROM REPORT_DEFINITIONS LIMIT 1);

-- =====================================================
-- SECTION 14: SAMPLE RECIPIENTS
-- =====================================================

INSERT INTO RECIPIENTS (DISPLAY_NAME, EMAIL_ADDRESS, ORGANIZATION, HAS_PHI_ACCESS)
SELECT * FROM VALUES
    ('Data Admin', 'admin@skicodata.com', 'Ski Co.', TRUE),
    ('Compliance Team', 'compliance@skicodata.com', 'Ski Co.', TRUE),
    ('Operations', 'operations@skicodata.com', 'Ski Co.', FALSE)
WHERE NOT EXISTS (SELECT 1 FROM RECIPIENTS LIMIT 1);

-- =====================================================
-- VERIFICATION QUERIES
-- =====================================================

-- Verify setup
SELECT 'DATABASE' as OBJECT_TYPE, DATABASE_NAME as NAME FROM INFORMATION_SCHEMA.DATABASES WHERE DATABASE_NAME = 'SKI_CO_SSRS_FRAMEWORK'
UNION ALL
SELECT 'SCHEMA', SCHEMA_NAME FROM SKI_CO_SSRS_FRAMEWORK.INFORMATION_SCHEMA.SCHEMATA
UNION ALL
SELECT 'TABLE', TABLE_NAME FROM SKI_CO_SSRS_FRAMEWORK.INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA IN ('CONFIG', 'ANALYTICS', 'REPORTS');

PRINT '=== Snowflake SSRS Framework SETUP COMPLETE ===';
