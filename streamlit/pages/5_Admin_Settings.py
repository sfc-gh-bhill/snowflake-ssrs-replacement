# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Braedon Hill

# =============================================================================
# Page 5: Admin Settings
# =============================================================================

import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(page_title="Admin Settings", page_icon="⚙️", layout="wide")
st.title("⚙️ Admin Settings")
st.markdown("System configuration and administration")

session = get_active_session()

# System Status
st.subheader("System Status")

col1, col2, col3 = st.columns(3)

with col1:
    try:
        wh = session.sql("SELECT CURRENT_WAREHOUSE()").collect()[0][0]
        st.success(f"**Warehouse:** {wh}")
    except:
        st.error("Warehouse: Not set")

with col2:
    try:
        role = session.sql("SELECT CURRENT_ROLE()").collect()[0][0]
        st.success(f"**Role:** {role}")
    except:
        st.error("Role: Unknown")

with col3:
    try:
        user = session.sql("SELECT CURRENT_USER()").collect()[0][0]
        st.success(f"**User:** {user}")
    except:
        st.error("User: Unknown")

st.markdown("---")

# System Configuration
st.subheader("System Configuration")

try:
    config_df = session.sql("""
        SELECT CONFIG_KEY, CONFIG_VALUE, DESCRIPTION, UPDATED_AT
        FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.SYSTEM_CONFIG
        ORDER BY CONFIG_KEY
    """).to_pandas()
    
    st.dataframe(config_df, use_container_width=True)
    
    # Edit configuration
    with st.expander("Edit Configuration"):
        config_key = st.selectbox("Select Setting", config_df['CONFIG_KEY'].tolist())
        current_value = config_df[config_df['CONFIG_KEY'] == config_key]['CONFIG_VALUE'].values[0]
        new_value = st.text_input("New Value", value=current_value)
        
        if st.button("Update Setting"):
            try:
                session.sql(f"""
                    UPDATE SKI_CO_SSRS_FRAMEWORK.CONFIG.SYSTEM_CONFIG
                    SET CONFIG_VALUE = $${new_value}$$, UPDATED_AT = CURRENT_TIMESTAMP()
                    WHERE CONFIG_KEY = '{config_key}'
                """).collect()
                st.success("Configuration updated!")
                st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")
except Exception as e:
    st.warning(f"Could not load configuration: {e}")

st.markdown("---")

# Email Integration Status
st.subheader("Email Integration")

try:
    email_status = session.sql("""
        SHOW NOTIFICATION INTEGRATIONS LIKE 'SSRS_EMAIL_INTEGRATION'
    """).to_pandas()
    
    if len(email_status) > 0:
        st.success("Email Integration: Active")
        st.json({
            "name": "SSRS_EMAIL_INTEGRATION",
            "type": "EMAIL",
            "enabled": True
        })
    else:
        st.error("Email Integration: Not configured")
except Exception as e:
    st.warning(f"Could not check email integration: {e}")

st.markdown("---")

# Database Statistics
st.subheader("Database Statistics")

try:
    stats = session.sql("""
        SELECT 
            (SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS) AS reports,
            (SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS) AS recipients,
            (SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_RECIPIENTS) AS assignments,
            (SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.PATIENTS) AS patients,
            (SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.CLAIMS) AS claims,
            (SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG) AS deliveries
    """).collect()[0]
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Reports", stats['REPORTS'])
    col1.metric("Recipients", stats['RECIPIENTS'])
    col2.metric("Assignments", stats['ASSIGNMENTS'])
    col2.metric("Deliveries", stats['DELIVERIES'])
    col3.metric("Patients", stats['PATIENTS'])
    col3.metric("Claims", stats['CLAIMS'])
except Exception as e:
    st.warning(f"Could not load statistics: {e}")

st.markdown("---")

# Masking Policies
st.subheader("Data Masking Policies")

try:
    policies_df = session.sql("""
        SELECT POLICY_NAME, POLICY_KIND, POLICY_BODY
        FROM SKI_CO_SSRS_FRAMEWORK.INFORMATION_SCHEMA.MASKING_POLICIES
        ORDER BY POLICY_NAME
    """).to_pandas()
    
    if len(policies_df) > 0:
        st.dataframe(policies_df, use_container_width=True)
    else:
        st.info("No masking policies found in this schema")
except Exception as e:
    # Try alternate query
    try:
        policies = session.sql("""
            SHOW MASKING POLICIES IN DATABASE SKI_CO_SSRS_FRAMEWORK
        """).to_pandas()
        st.dataframe(policies[['name', 'schema_name', 'kind']], use_container_width=True)
    except:
        st.info("Masking policies configured at database level")

st.markdown("---")
st.caption("SSRS Admin Panel | Powered by Snowflake")
