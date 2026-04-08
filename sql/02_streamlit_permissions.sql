-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Braedon Hill

-- =============================================================================
-- Snowflake SSRS Framework - STREAMLIT DEPLOYMENT SCRIPT
-- =============================================================================
-- Run this script after deploying the Streamlit app via Snow CLI
-- =============================================================================

USE ROLE ACCOUNTADMIN;
USE DATABASE SKI_CO_SSRS_FRAMEWORK;
USE SCHEMA CONFIG;

-- =====================================================
-- GRANT STREAMLIT PERMISSIONS
-- =====================================================

-- Grant usage on the Streamlit app to relevant roles
GRANT USAGE ON STREAMLIT SKI_CO_SSRS_FRAMEWORK.CONFIG.SSRS_ADMIN TO ROLE PHI_EXTRACT_ROLE;
GRANT USAGE ON STREAMLIT SKI_CO_SSRS_FRAMEWORK.CONFIG.SSRS_ADMIN TO ROLE NOPHI_EXTRACT_ROLE;

-- Grant necessary permissions for the app to function
GRANT INSERT, UPDATE, DELETE ON TABLE CONFIG.REPORT_DEFINITIONS TO ROLE PHI_EXTRACT_ROLE;
GRANT INSERT, UPDATE, DELETE ON TABLE CONFIG.RECIPIENTS TO ROLE PHI_EXTRACT_ROLE;
GRANT INSERT, UPDATE, DELETE ON TABLE CONFIG.REPORT_RECIPIENTS TO ROLE PHI_EXTRACT_ROLE;
GRANT INSERT ON TABLE REPORTS.DELIVERY_LOG TO ROLE PHI_EXTRACT_ROLE;
GRANT UPDATE ON TABLE REPORTS.DELIVERY_LOG TO ROLE PHI_EXTRACT_ROLE;

-- Grant stage permissions
GRANT READ, WRITE ON STAGE STAGING.REPORT_OUTPUT TO ROLE PHI_EXTRACT_ROLE;

-- Grant execute on procedures
GRANT USAGE ON PROCEDURE CONFIG.SEND_EXTERNAL_EMAIL(VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR) TO ROLE PHI_EXTRACT_ROLE;

-- =====================================================
-- VERIFY STREAMLIT DEPLOYMENT
-- =====================================================

SHOW STREAMLITS IN SCHEMA SKI_CO_SSRS_FRAMEWORK.CONFIG;

-- Get the Streamlit URL
SELECT 
    'https://app.snowflake.com/' || CURRENT_ORGANIZATION_NAME() || '/' || CURRENT_ACCOUNT_NAME() || 
    '/#/streamlit-apps/SKI_CO_SSRS_FRAMEWORK.CONFIG.SSRS_ADMIN' AS STREAMLIT_URL;

PRINT '=== STREAMLIT PERMISSIONS CONFIGURED ===';
