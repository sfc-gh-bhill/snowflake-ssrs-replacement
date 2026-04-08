# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Braedon Hill

# =============================================================================
# Page 1: Report Management
# =============================================================================

import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(page_title="Report Management", page_icon="📋", layout="wide")
st.title("📋 Report Management")
st.markdown("Create and manage report definitions")

session = get_active_session()

# List existing reports
st.subheader("Existing Reports")

try:
    reports_df = session.sql("""
        SELECT 
            REPORT_ID,
            REPORT_NAME, 
            REPORT_DESCRIPTION,
            REPORT_CATEGORY, 
            OUTPUT_FORMAT, 
            SCHEDULE_CRON,
            REQUIRES_PHI,
            REQUIRES_ENCRYPTION,
            IS_ACTIVE,
            CREATED_AT
        FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS
        ORDER BY REPORT_NAME
    """).to_pandas()
    
    st.dataframe(reports_df, use_container_width=True)
except Exception as e:
    st.error(f"Error loading reports: {e}")

st.markdown("---")

# Create new report
st.subheader("Create New Report")

with st.form("new_report_form"):
    col1, col2 = st.columns(2)
    
    with col1:
        report_name = st.text_input("Report Name*", placeholder="Daily Claims Summary")
        report_category = st.selectbox("Category", ["Claims", "Patient", "Financial", "Operational", "Custom"])
        output_format = st.selectbox("Output Format", ["CSV", "XLSX", "JSON", "PARQUET"])
        schedule_cron = st.text_input("Schedule (CRON)", placeholder="0 8 * * * (8 AM daily)", help="Leave blank for manual only")
    
    with col2:
        report_description = st.text_area("Description", placeholder="Describe what this report contains...")
        requires_phi = st.checkbox("Contains PHI Data", value=False)
        requires_encryption = st.checkbox("Require PGP Encryption", value=True)
        is_active = st.checkbox("Active", value=True)
    
    report_query = st.text_area("SQL Query*", height=150, placeholder="SELECT * FROM ...", 
                                help="The SQL query that generates this report")
    
    submitted = st.form_submit_button("Create Report", type="primary")
    
    if submitted:
        if not report_name or not report_query:
            st.error("Report Name and SQL Query are required")
        else:
            try:
                session.sql(f"""
                    INSERT INTO SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS 
                    (REPORT_NAME, REPORT_DESCRIPTION, REPORT_CATEGORY, REPORT_QUERY, 
                     OUTPUT_FORMAT, SCHEDULE_CRON, IS_ACTIVE, REQUIRES_ENCRYPTION, REQUIRES_PHI)
                    VALUES (
                        '{report_name.replace("'", "''")}',
                        '{report_description.replace("'", "''")}',
                        '{report_category}',
                        '{report_query.replace("'", "''")}',
                        '{output_format}',
                        {f"'{schedule_cron}'" if schedule_cron else 'NULL'},
                        {is_active},
                        {requires_encryption},
                        {requires_phi}
                    )
                """).collect()
                st.success(f"Report '{report_name}' created successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Error creating report: {e}")

st.markdown("---")

# Edit/Delete existing report
st.subheader("Edit or Delete Report")

try:
    report_list = session.sql("""
        SELECT REPORT_ID, REPORT_NAME 
        FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS 
        ORDER BY REPORT_NAME
    """).to_pandas()
    
    if len(report_list) > 0:
        selected_report = st.selectbox(
            "Select Report to Edit/Delete",
            options=report_list['REPORT_ID'].tolist(),
            format_func=lambda x: report_list[report_list['REPORT_ID'] == x]['REPORT_NAME'].values[0]
        )
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Toggle Active Status", type="secondary"):
                session.sql(f"""
                    UPDATE SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS 
                    SET IS_ACTIVE = NOT IS_ACTIVE, UPDATED_AT = CURRENT_TIMESTAMP()
                    WHERE REPORT_ID = '{selected_report}'
                """).collect()
                st.success("Status toggled!")
                st.rerun()
        
        with col2:
            if st.button("Delete Report", type="primary"):
                session.sql(f"""
                    DELETE FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS 
                    WHERE REPORT_ID = '{selected_report}'
                """).collect()
                st.success("Report deleted!")
                st.rerun()
    else:
        st.info("No reports configured yet")
except Exception as e:
    st.error(f"Error: {e}")
