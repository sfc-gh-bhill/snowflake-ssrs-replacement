# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Braedon Hill

# =============================================================================
# Snowflake SSRS Replacement Framework
# =============================================================================

import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(
    page_title="SSRS Report Distribution",
    page_icon="📊",
    layout="wide"
)

st.title("📊 SSRS Report Distribution System")
st.markdown("Enterprise-grade automated report delivery with encryption and compliance features")

# Get session
try:
    session = get_active_session()
    st.success("Connected to Snowflake")
except Exception as e:
    st.error(f"Connection error: {e}")
    st.stop()

# Show current context
st.markdown("---")
st.subheader("Current Session")

col1, col2 = st.columns(2)
with col1:
    try:
        role = session.sql("SELECT CURRENT_ROLE()").collect()[0][0]
        st.write(f"**Role:** {role}")
    except Exception as e:
        st.write(f"**Role:** Error - {e}")

with col2:
    try:
        wh = session.sql("SELECT CURRENT_WAREHOUSE()").collect()[0][0]
        st.write(f"**Warehouse:** {wh}")
    except Exception as e:
        st.write(f"**Warehouse:** Error - {e}")

# Dashboard Metrics
st.markdown("---")
st.subheader("Dashboard Metrics")

try:
    report_count = session.sql("SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS").collect()[0][0]
    recipient_count = session.sql("SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS").collect()[0][0]
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Reports", report_count)
    col2.metric("Recipients", recipient_count)
    col3.metric("Sent (7d)", 0)
    col4.metric("Failed (7d)", 0)
except Exception as e:
    st.warning(f"Could not load metrics: {e}")

# Show reports table
st.markdown("---")
st.subheader("Configured Reports")

try:
    reports_df = session.sql("""
        SELECT 
            REPORT_NAME, 
            REPORT_CATEGORY, 
            OUTPUT_FORMAT, 
            SCHEDULE_CRON,
            REQUIRES_PHI,
            IS_ACTIVE 
        FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS
        ORDER BY REPORT_NAME
    """).to_pandas()
    st.dataframe(reports_df, use_container_width=True)
except Exception as e:
    st.error(f"Could not load reports: {e}")

# Show recipients table  
st.markdown("---")
st.subheader("Configured Recipients")

try:
    recipients_df = session.sql("""
        SELECT 
            DISPLAY_NAME,
            EMAIL_ADDRESS, 
            ORGANIZATION,
            HAS_PHI_ACCESS, 
            REQUIRES_ENCRYPTION,
            IS_ACTIVE
        FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS
        ORDER BY DISPLAY_NAME
    """).to_pandas()
    st.dataframe(recipients_df, use_container_width=True)
except Exception as e:
    st.error(f"Could not load recipients: {e}")

# PHI Masking Demo Section
st.markdown("---")
st.subheader("🔐 PHI Masking Demo")

try:
    # Check if user has PHI access
    phi_check = session.sql("""
        SELECT CASE 
            WHEN IS_ROLE_IN_SESSION('PHI_EXTRACT_ROLE') OR IS_ROLE_IN_SESSION('SSRS_ADMIN_ROLE') 
            THEN 'YES' ELSE 'NO' 
        END AS HAS_PHI_ACCESS
    """).collect()[0][0]
    
    if phi_check == 'YES':
        st.success("✅ You have PHI access - viewing unmasked data")
    else:
        st.info("🔒 PHI is masked - you are viewing de-identified data")
    
    # Show sample patient data (will be masked based on role)
    patient_df = session.sql("""
        SELECT 
            PATIENT_ID,
            FIRST_NAME,
            LAST_NAME,
            SSN,
            DATE_OF_BIRTH,
            EMAIL,
            PHONE
        FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.PATIENTS
        LIMIT 5
    """).to_pandas()
    st.dataframe(patient_df, use_container_width=True)
except Exception as e:
    st.warning(f"Could not load PHI demo: {e}")

st.markdown("---")
st.caption("SSRS Replacement Framework | Powered by Snowflake + Streamlit | © 2026 Ski Co.")
