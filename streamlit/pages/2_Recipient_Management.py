# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Braedon Hill

# =============================================================================
# Page 2: Recipient Management - With PGP Key Management
# =============================================================================

import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(page_title="Recipient Management", page_icon="👥", layout="wide")
st.title("👥 Recipient Management")
st.markdown("Manage report recipients and their encryption keys")

session = get_active_session()

# List existing recipients
st.subheader("Configured Recipients")

try:
    recipients_df = session.sql("""
        SELECT 
            RECIPIENT_ID,
            DISPLAY_NAME,
            EMAIL_ADDRESS, 
            ORGANIZATION,
            HAS_PHI_ACCESS,
            REQUIRES_ENCRYPTION,
            CASE WHEN PGP_PUBLIC_KEY IS NOT NULL THEN 'Yes' ELSE 'No' END AS HAS_PGP_KEY,
            IS_ACTIVE,
            CREATED_AT
        FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS
        ORDER BY DISPLAY_NAME
    """).to_pandas()
    
    # Color code based on encryption status
    st.dataframe(recipients_df, use_container_width=True)
    
    # Show encryption warnings
    needs_key = recipients_df[(recipients_df['REQUIRES_ENCRYPTION'] == True) & (recipients_df['HAS_PGP_KEY'] == 'No')]
    if len(needs_key) > 0:
        st.warning(f"⚠️ {len(needs_key)} recipient(s) require encryption but have no PGP key. Add keys below.")
        for _, r in needs_key.iterrows():
            st.caption(f"  - {r['DISPLAY_NAME']} ({r['EMAIL_ADDRESS']})")

except Exception as e:
    st.error(f"Error loading recipients: {e}")

st.markdown("---")

# Tabs for different operations
tab1, tab2, tab3 = st.tabs(["Add Recipient", "Edit PGP Keys", "Manage Assignments"])

with tab1:
    st.subheader("Add New Recipient")
    
    with st.form("new_recipient_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            display_name = st.text_input("Display Name*", placeholder="John Smith")
            email_address = st.text_input("Email Address*", placeholder="john.smith@company.com")
            organization = st.text_input("Organization", placeholder="Ski Co.")
        
        with col2:
            has_phi_access = st.checkbox("PHI Access Authorized", value=False, 
                                         help="Check if recipient is authorized to view PHI data")
            requires_encryption = st.checkbox("Require Encryption", value=True,
                                             help="Require encryption for this recipient")
            is_active = st.checkbox("Active", value=True)
        
        pgp_key = st.text_area("PGP Public Key (Optional)", height=150, 
                               placeholder="-----BEGIN PGP PUBLIC KEY BLOCK-----\n...\n-----END PGP PUBLIC KEY BLOCK-----",
                               help="Paste the recipient's PGP public key for encrypted deliveries")
        
        submitted = st.form_submit_button("Add Recipient", type="primary")
        
        if submitted:
            if not display_name or not email_address:
                st.error("Display Name and Email Address are required")
            else:
                try:
                    pgp_value = f"$${pgp_key}$$" if pgp_key else "NULL"
                    session.sql(f"""
                        INSERT INTO SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS 
                        (DISPLAY_NAME, EMAIL_ADDRESS, ORGANIZATION, HAS_PHI_ACCESS, 
                         REQUIRES_ENCRYPTION, PGP_PUBLIC_KEY, IS_ACTIVE)
                        VALUES (
                            $${display_name}$$,
                            $${email_address}$$,
                            $${organization}$$,
                            {has_phi_access},
                            {requires_encryption},
                            {pgp_value},
                            {is_active}
                        )
                    """).collect()
                    st.success(f"Recipient '{display_name}' added successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error adding recipient: {e}")

with tab2:
    st.subheader("Manage PGP Encryption Keys")
    st.markdown("Add or update PGP public keys for recipients who require encryption.")
    
    try:
        # Get recipients who need keys or have keys to update
        recipients_for_keys = session.sql("""
            SELECT 
                RECIPIENT_ID,
                DISPLAY_NAME,
                EMAIL_ADDRESS,
                REQUIRES_ENCRYPTION,
                CASE WHEN PGP_PUBLIC_KEY IS NOT NULL THEN TRUE ELSE FALSE END AS HAS_KEY,
                PGP_PUBLIC_KEY
            FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS
            WHERE IS_ACTIVE = TRUE
            ORDER BY REQUIRES_ENCRYPTION DESC, DISPLAY_NAME
        """).to_pandas()
        
        if len(recipients_for_keys) > 0:
            # Select recipient to edit
            selected_recipient_id = st.selectbox(
                "Select Recipient",
                options=recipients_for_keys['RECIPIENT_ID'].tolist(),
                format_func=lambda x: f"{recipients_for_keys[recipients_for_keys['RECIPIENT_ID'] == x]['DISPLAY_NAME'].values[0]} ({recipients_for_keys[recipients_for_keys['RECIPIENT_ID'] == x]['EMAIL_ADDRESS'].values[0]})" + 
                    (" - Has Key" if recipients_for_keys[recipients_for_keys['RECIPIENT_ID'] == x]['HAS_KEY'].values[0] else " - NO KEY")
            )
            
            selected = recipients_for_keys[recipients_for_keys['RECIPIENT_ID'] == selected_recipient_id].iloc[0]
            
            col1, col2 = st.columns(2)
            with col1:
                st.info(f"**Name:** {selected['DISPLAY_NAME']}")
            with col2:
                if selected['HAS_KEY']:
                    st.success("**Status:** Has PGP Key")
                elif selected['REQUIRES_ENCRYPTION']:
                    st.error("**Status:** Requires encryption but NO KEY")
                else:
                    st.warning("**Status:** Encryption not required")
            
            with st.form("update_pgp_key_form"):
                current_key = selected['PGP_PUBLIC_KEY'] if selected['PGP_PUBLIC_KEY'] else ""
                
                new_pgp_key = st.text_area(
                    "PGP Public Key",
                    value=current_key,
                    height=200,
                    placeholder="-----BEGIN PGP PUBLIC KEY BLOCK-----\nVersion: GnuPG v2\n\nmQENBGV0...\n=abcd\n-----END PGP PUBLIC KEY BLOCK-----",
                    help="Paste the recipient's PGP public key. This will be used to encrypt files sent to this recipient."
                )
                
                col1, col2 = st.columns(2)
                with col1:
                    update_encryption_setting = st.checkbox(
                        "Require Encryption",
                        value=selected['REQUIRES_ENCRYPTION'],
                        help="When enabled, files will be encrypted if a key is available"
                    )
                with col2:
                    clear_key = st.checkbox("Clear existing key", value=False, help="Check to remove the PGP key")
                
                update_submitted = st.form_submit_button("Update PGP Settings", type="primary")
                
                if update_submitted:
                    try:
                        if clear_key:
                            session.sql(f"""
                                UPDATE SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS
                                SET 
                                    PGP_PUBLIC_KEY = NULL,
                                    REQUIRES_ENCRYPTION = {update_encryption_setting},
                                    UPDATED_AT = CURRENT_TIMESTAMP()
                                WHERE RECIPIENT_ID = '{selected_recipient_id}'
                            """).collect()
                            st.success(f"PGP key cleared for {selected['DISPLAY_NAME']}")
                        elif new_pgp_key:
                            session.sql(f"""
                                UPDATE SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS
                                SET 
                                    PGP_PUBLIC_KEY = $${new_pgp_key}$$,
                                    REQUIRES_ENCRYPTION = {update_encryption_setting},
                                    UPDATED_AT = CURRENT_TIMESTAMP()
                                WHERE RECIPIENT_ID = '{selected_recipient_id}'
                            """).collect()
                            st.success(f"PGP key updated for {selected['DISPLAY_NAME']}")
                        else:
                            session.sql(f"""
                                UPDATE SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS
                                SET 
                                    REQUIRES_ENCRYPTION = {update_encryption_setting},
                                    UPDATED_AT = CURRENT_TIMESTAMP()
                                WHERE RECIPIENT_ID = '{selected_recipient_id}'
                            """).collect()
                            st.success(f"Encryption settings updated for {selected['DISPLAY_NAME']}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error updating: {e}")
            
            # Test encryption for this recipient
            st.markdown("---")
            st.subheader("Test Encryption")
            
            if selected['HAS_KEY']:
                if st.button("Test Encryption with This Key"):
                    try:
                        test_result = session.sql(f"""
                            CALL SKI_CO_SSRS_FRAMEWORK.CONFIG.ENCRYPT_FILE(
                                'Test,Data,Content
Row1,Value1,123
Row2,Value2,456',
                                $${selected['PGP_PUBLIC_KEY']}$$
                            )
                        """).collect()[0][0]
                        
                        if test_result.get('success'):
                            st.success(f"Encryption test PASSED for {selected['DISPLAY_NAME']}")
                            st.code(f"Method: {test_result.get('encryption_method')}\nEncrypted size: {len(test_result.get('encrypted_content', ''))} chars")
                        else:
                            st.error(f"Encryption test FAILED: {test_result.get('error')}")
                    except Exception as e:
                        st.error(f"Test failed: {e}")
            else:
                st.info("Add a PGP key to test encryption")
        else:
            st.info("No recipients configured yet.")
            
    except Exception as e:
        st.error(f"Error: {e}")

with tab3:
    st.subheader("Report-Recipient Assignments")
    
    try:
        assignments_df = session.sql("""
            SELECT 
                rd.REPORT_NAME,
                r.DISPLAY_NAME,
                r.EMAIL_ADDRESS,
                r.HAS_PHI_ACCESS,
                r.REQUIRES_ENCRYPTION,
                CASE WHEN r.PGP_PUBLIC_KEY IS NOT NULL THEN 'Yes' ELSE 'No' END AS HAS_KEY
            FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_RECIPIENTS rr
            JOIN SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS rd ON rr.REPORT_ID = rd.REPORT_ID
            JOIN SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS r ON rr.RECIPIENT_ID = r.RECIPIENT_ID
            ORDER BY rd.REPORT_NAME, r.DISPLAY_NAME
        """).to_pandas()
        
        if len(assignments_df) > 0:
            st.dataframe(assignments_df, use_container_width=True)
        else:
            st.info("No assignments configured yet.")
        
        st.markdown("---")
        st.subheader("Add Assignment")
        
        col1, col2 = st.columns(2)
        
        with col1:
            reports = session.sql("SELECT REPORT_ID, REPORT_NAME FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS WHERE IS_ACTIVE = TRUE ORDER BY REPORT_NAME").to_pandas()
            if len(reports) > 0:
                selected_report = st.selectbox(
                    "Select Report",
                    options=reports['REPORT_ID'].tolist(),
                    format_func=lambda x: reports[reports['REPORT_ID'] == x]['REPORT_NAME'].values[0],
                    key="assign_report"
                )
        
        with col2:
            recipients = session.sql("SELECT RECIPIENT_ID, DISPLAY_NAME, EMAIL_ADDRESS FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS WHERE IS_ACTIVE = TRUE ORDER BY DISPLAY_NAME").to_pandas()
            if len(recipients) > 0:
                selected_recipient = st.selectbox(
                    "Select Recipient",
                    options=recipients['RECIPIENT_ID'].tolist(),
                    format_func=lambda x: f"{recipients[recipients['RECIPIENT_ID'] == x]['DISPLAY_NAME'].values[0]} ({recipients[recipients['RECIPIENT_ID'] == x]['EMAIL_ADDRESS'].values[0]})",
                    key="assign_recipient"
                )
        
        if st.button("Add Assignment", type="primary"):
            try:
                # Check if assignment exists
                existing = session.sql(f"""
                    SELECT COUNT(*) as cnt FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_RECIPIENTS
                    WHERE REPORT_ID = '{selected_report}' AND RECIPIENT_ID = '{selected_recipient}'
                """).collect()[0][0]
                
                if existing > 0:
                    st.warning("This assignment already exists")
                else:
                    session.sql(f"""
                        INSERT INTO SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_RECIPIENTS (REPORT_ID, RECIPIENT_ID)
                        VALUES ('{selected_report}', '{selected_recipient}')
                    """).collect()
                    st.success("Assignment added successfully!")
                    st.rerun()
            except Exception as e:
                st.error(f"Error adding assignment: {e}")
                
    except Exception as e:
        st.error(f"Error loading assignments: {e}")
