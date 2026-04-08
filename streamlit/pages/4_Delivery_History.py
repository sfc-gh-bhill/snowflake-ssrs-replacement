# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Braedon Hill

# =============================================================================
# Page 4: Delivery History
# =============================================================================

import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(page_title="Delivery History", page_icon="📜", layout="wide")
st.title("📜 Delivery History")
st.markdown("Track report deliveries and monitor status")

session = get_active_session()

# Summary metrics
st.subheader("Delivery Summary")

try:
    metrics = session.sql("""
        SELECT 
            COUNT(*) AS total,
            SUM(CASE WHEN STATUS = 'SENT' THEN 1 ELSE 0 END) AS sent,
            SUM(CASE WHEN STATUS = 'FAILED' THEN 1 ELSE 0 END) AS failed,
            SUM(CASE WHEN STATUS = 'PENDING' THEN 1 ELSE 0 END) AS pending
        FROM SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG
        WHERE CREATED_AT >= DATEADD('day', -30, CURRENT_TIMESTAMP())
    """).collect()[0]
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total (30 days)", metrics['TOTAL'])
    col2.metric("Sent", metrics['SENT'])
    col3.metric("Failed", metrics['FAILED'])
    col4.metric("Pending", metrics['PENDING'])
except Exception as e:
    st.warning(f"Could not load metrics: {e}")

st.markdown("---")

# Delivery log table
st.subheader("Recent Deliveries")

try:
    # Check if table has data
    count = session.sql("SELECT COUNT(*) FROM SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG").collect()[0][0]
    
    if count > 0:
        deliveries_df = session.sql("""
            SELECT 
                dl.DELIVERY_ID,
                rd.REPORT_NAME,
                dl.RECIPIENT_EMAIL,
                dl.STATUS,
                dl.FILE_NAME,
                dl.FILE_SIZE_BYTES,
                dl.IS_ENCRYPTED,
                dl.SENT_AT,
                dl.LAST_ERROR,
                dl.CREATED_AT
            FROM SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG dl
            LEFT JOIN SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS rd ON dl.REPORT_ID = rd.REPORT_ID
            ORDER BY dl.CREATED_AT DESC
            LIMIT 100
        """).to_pandas()
        
        # Filter options
        col1, col2 = st.columns(2)
        with col1:
            status_filter = st.multiselect("Filter by Status", 
                                           ["SENT", "FAILED", "PENDING", "RETRY"],
                                           default=["SENT", "FAILED", "PENDING", "RETRY"])
        with col2:
            search = st.text_input("Search by email or report name")
        
        # Apply filters
        if status_filter:
            deliveries_df = deliveries_df[deliveries_df['STATUS'].isin(status_filter)]
        if search:
            deliveries_df = deliveries_df[
                deliveries_df['RECIPIENT_EMAIL'].str.contains(search, case=False, na=False) |
                deliveries_df['REPORT_NAME'].str.contains(search, case=False, na=False)
            ]
        
        st.dataframe(deliveries_df, use_container_width=True)
    else:
        st.info("No delivery history yet. Send a report to see delivery logs here.")
except Exception as e:
    st.error(f"Error loading delivery history: {e}")

st.markdown("---")

# Failed deliveries section
st.subheader("Failed Deliveries (Retry Queue)")

try:
    failed_df = session.sql("""
        SELECT 
            dl.DELIVERY_ID,
            rd.REPORT_NAME,
            dl.RECIPIENT_EMAIL,
            dl.RETRY_COUNT,
            dl.LAST_ERROR,
            dl.CREATED_AT
        FROM SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG dl
        LEFT JOIN SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS rd ON dl.REPORT_ID = rd.REPORT_ID
        WHERE dl.STATUS = 'FAILED' AND dl.RETRY_COUNT < dl.MAX_RETRIES
        ORDER BY dl.CREATED_AT DESC
    """).to_pandas()
    
    if len(failed_df) > 0:
        st.dataframe(failed_df, use_container_width=True)
        
        if st.button("Retry All Failed", type="primary"):
            st.info("Retry functionality - deliveries will be retried automatically by the scheduled task")
    else:
        st.success("No failed deliveries in retry queue")
except Exception as e:
    st.error(f"Error: {e}")
