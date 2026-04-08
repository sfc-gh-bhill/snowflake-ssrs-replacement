-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Braedon Hill

-- =============================================================================
-- Snowflake SSRS Framework - UPDATE EMAIL CONFIGURATION
-- =============================================================================
-- Use this script to update email settings for production
-- =============================================================================

USE ROLE ACCOUNTADMIN;

-- =====================================================
-- UPDATE SENDGRID API KEY (for external emails)
-- =====================================================

-- Replace 'YOUR_SENDGRID_API_KEY' with your actual SendGrid API key
-- Get one free at: https://sendgrid.com (100 emails/day free)

ALTER SECRET SKI_CO_SSRS_FRAMEWORK.CONFIG.SENDGRID_API_KEY
SET SECRET_STRING = 'YOUR_SENDGRID_API_KEY';

-- =====================================================
-- UPDATE INTERNAL EMAIL ALLOWED RECIPIENTS
-- =====================================================

-- Add email addresses that can receive internal Snowflake emails
-- Only works for emails belonging to Snowflake users in the account

ALTER NOTIFICATION INTEGRATION SSRS_EMAIL_INTEGRATION
SET ALLOWED_RECIPIENTS = (
    'user1@company.com',
    'user2@company.com',
    'user3@company.com'
);

-- =====================================================
-- UPDATE AWS SES CREDENTIALS (for production)
-- =====================================================

-- Uncomment and update when ready for AWS SES
/*
ALTER SECRET SKI_CO_SSRS_FRAMEWORK.CONFIG.AWS_SES_CREDENTIALS
SET SECRET_STRING = '{
    "access_key": "YOUR_AWS_ACCESS_KEY",
    "secret_key": "YOUR_AWS_SECRET_KEY",
    "region": "us-west-2"
}';

-- Create AWS SES External Access Integration
CREATE OR REPLACE EXTERNAL ACCESS INTEGRATION AWS_SES_ACCESS_INTEGRATION
    ALLOWED_NETWORK_RULES = (SKI_CO_SSRS_FRAMEWORK.CONFIG.AWS_SES_NETWORK_RULE)
    ALLOWED_AUTHENTICATION_SECRETS = (SKI_CO_SSRS_FRAMEWORK.CONFIG.AWS_SES_CREDENTIALS)
    ENABLED = TRUE;
*/

-- =====================================================
-- VERIFY CONFIGURATION
-- =====================================================

-- Check secrets (values are hidden)
SHOW SECRETS IN SCHEMA SKI_CO_SSRS_FRAMEWORK.CONFIG;

-- Check notification integration
DESCRIBE NOTIFICATION INTEGRATION SSRS_EMAIL_INTEGRATION;

-- Check external access integration
DESCRIBE EXTERNAL ACCESS INTEGRATION SENDGRID_ACCESS_INTEGRATION;

PRINT '=== EMAIL CONFIGURATION UPDATED ===';
