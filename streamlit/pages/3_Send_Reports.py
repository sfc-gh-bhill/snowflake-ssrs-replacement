# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Braedon Hill

# =============================================================================
# Page 3: Send Reports - With Encryption & External Email Support
# =============================================================================

import streamlit as st
from snowflake.snowpark.context import get_active_session
from datetime import datetime

st.set_page_config(page_title="Send Reports", page_icon="📧", layout="wide")
st.title("📧 Send Reports")
st.markdown("Execute reports and send to recipients")

session = get_active_session()

# Show current context
col1, col2 = st.columns(2)
with col1:
    try:
        role = session.sql("SELECT CURRENT_ROLE()").collect()[0][0]
        st.info(f"Current Role: **{role}**")
    except:
        pass

# Select report to send
st.subheader("Select Report")

try:
    reports = session.sql("""
        SELECT REPORT_ID, REPORT_NAME, REPORT_DESCRIPTION, OUTPUT_FORMAT, REQUIRES_PHI, REPORT_QUERY
        FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS 
        WHERE IS_ACTIVE = TRUE 
        ORDER BY REPORT_NAME
    """).to_pandas()
    
    if len(reports) > 0:
        selected_report_id = st.selectbox(
            "Choose Report",
            options=reports['REPORT_ID'].tolist(),
            format_func=lambda x: reports[reports['REPORT_ID'] == x]['REPORT_NAME'].values[0]
        )
        
        # Show report details
        report_info = reports[reports['REPORT_ID'] == selected_report_id].iloc[0]
        col1, col2, col3 = st.columns(3)
        col1.info(f"**Format:** {report_info['OUTPUT_FORMAT']}")
        col2.info(f"**Contains PHI:** {'Yes' if report_info['REQUIRES_PHI'] else 'No'}")
        col3.info(f"**Description:** {report_info['REPORT_DESCRIPTION'] or 'N/A'}")
        
        st.markdown("---")
        
        # Show assigned recipients with encryption status
        st.subheader("Recipients")
        
        recipients = session.sql(f"""
            SELECT 
                r.RECIPIENT_ID,
                r.DISPLAY_NAME,
                r.EMAIL_ADDRESS,
                r.HAS_PHI_ACCESS,
                r.REQUIRES_ENCRYPTION,
                CASE WHEN r.PGP_PUBLIC_KEY IS NOT NULL THEN 'Yes' ELSE 'No' END AS HAS_KEY,
                r.PGP_PUBLIC_KEY
            FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_RECIPIENTS rr
            JOIN SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS r ON rr.RECIPIENT_ID = r.RECIPIENT_ID
            WHERE rr.REPORT_ID = '{selected_report_id}' AND r.IS_ACTIVE = TRUE
        """).to_pandas()
        
        if len(recipients) > 0:
            # Display recipients with encryption status
            display_df = recipients[['DISPLAY_NAME', 'EMAIL_ADDRESS', 'HAS_PHI_ACCESS', 'REQUIRES_ENCRYPTION', 'HAS_KEY']].copy()
            display_df.columns = ['Name', 'Email', 'PHI Access', 'Requires Encryption', 'Has PGP Key']
            st.dataframe(display_df, use_container_width=True)
            
            # Check for encryption warnings
            needs_key = recipients[(recipients['REQUIRES_ENCRYPTION'] == True) & (recipients['HAS_KEY'] == 'No')]
            if len(needs_key) > 0:
                st.warning(f"⚠️ {len(needs_key)} recipient(s) require encryption but have no PGP key configured. They will receive unencrypted files.")
            
            # Preview report data
            st.markdown("---")
            st.subheader("Preview Report Data")
            
            try:
                report_query = report_info['REPORT_QUERY']
                preview_query = f"SELECT * FROM ({report_query}) LIMIT 10"
                preview_df = session.sql(preview_query).to_pandas()
                st.dataframe(preview_df, use_container_width=True)
                
                # Get total count
                count_result = session.sql(f"SELECT COUNT(*) FROM ({report_query})").collect()[0][0]
                st.caption(f"Showing first 10 rows of {count_result} total")
            except Exception as e:
                st.warning(f"Could not preview: {e}")
            
            st.markdown("---")
            
            # Send options
            st.subheader("Send Options")
            
            # Get current user info
            current_user = session.sql("SELECT CURRENT_USER()").collect()[0][0]
            
            col1, col2 = st.columns(2)
            with col1:
                sender_name = st.text_input("Sent By (Name)", value="Ski Co. Data Services")
                email_method = st.selectbox(
                    "Email Delivery Method",
                    ["Internal (Snowflake Users Only)", "External (SendGrid - Any Email)"],
                    help="Internal only works for verified Snowflake account users"
                )
            with col2:
                sender_email = st.text_input("Reply-To Email", value="data.services@skicodata.com", 
                                            help="Displayed as contact email in the message")
                link_expiry_hours = st.selectbox("Download link expires in (hours)", [24, 48, 72, 168], index=0)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                send_test = st.checkbox("Log delivery only (no email)", value=False)
            with col2:
                force_encryption = st.checkbox("Force encryption for all", value=False, 
                                              help="Encrypt files for all recipients regardless of settings")
            with col3:
                send_adhoc = st.checkbox("Send to additional email", value=False)
            
            adhoc_email = ""
            adhoc_name = ""
            if send_adhoc:
                col1, col2 = st.columns(2)
                with col1:
                    adhoc_email = st.text_input("Additional Email Address", placeholder="user@gmail.com")
                with col2:
                    adhoc_name = st.text_input("Recipient Name", placeholder="John Doe")
            
            if st.button("Generate Report & Send", type="primary", use_container_width=True):
                with st.spinner("Generating report file..."):
                    try:
                        # Generate unique file name
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        report_name_clean = report_info['REPORT_NAME'].replace(' ', '_').replace("'", "")
                        base_file_name = f"{report_name_clean}_{timestamp}"
                        file_name = f"{base_file_name}.csv"
                        stage_path = f"@SKI_CO_SSRS_FRAMEWORK.STAGING.REPORT_OUTPUT/{file_name}"
                        
                        # Export report to stage as CSV
                        export_sql = f"""
                            COPY INTO {stage_path}
                            FROM ({report_info['REPORT_QUERY']})
                            FILE_FORMAT = (TYPE = CSV FIELD_OPTIONALLY_ENCLOSED_BY = '"')
                            HEADER = TRUE
                            OVERWRITE = TRUE
                            SINGLE = TRUE
                        """
                        session.sql(export_sql).collect()
                        st.success(f"Report generated: {file_name}")
                        
                        # Get file info
                        file_info = session.sql(f"LIST {stage_path}").collect()
                        file_size = file_info[0][1] if file_info else 0
                        
                        # Read the file content for encryption if needed
                        file_content = None
                        if force_encryption or any(recipients['REQUIRES_ENCRYPTION']):
                            try:
                                # Read file content for encryption
                                content_result = session.sql(f"""
                                    SELECT $1 as content FROM {stage_path}
                                """).collect()
                                # For CSV, we need to reconstruct
                                file_content = session.sql(f"SELECT * FROM ({report_info['REPORT_QUERY']})").to_pandas().to_csv(index=False)
                            except:
                                file_content = None
                        
                    except Exception as e:
                        st.error(f"Error generating report: {e}")
                        st.stop()
                
                st.markdown("---")
                
                # Build recipient list
                all_recipients = []
                for _, r in recipients.iterrows():
                    all_recipients.append({
                        'email': r['EMAIL_ADDRESS'],
                        'name': r['DISPLAY_NAME'],
                        'requires_encryption': r['REQUIRES_ENCRYPTION'] or force_encryption,
                        'has_key': r['HAS_KEY'] == 'Yes',
                        'pgp_key': r['PGP_PUBLIC_KEY'] if r['PGP_PUBLIC_KEY'] else None
                    })
                
                # Add ad-hoc recipient if specified
                if send_adhoc and adhoc_email:
                    all_recipients.append({
                        'email': adhoc_email,
                        'name': adhoc_name or 'Recipient',
                        'requires_encryption': force_encryption,
                        'has_key': False,
                        'pgp_key': None
                    })
                
                with st.spinner("Sending to recipients..."):
                    success_count = 0
                    error_count = 0
                    encrypted_count = 0
                    
                    for recipient in all_recipients:
                        try:
                            exec_id = session.sql("SELECT UUID_STRING()").collect()[0][0]
                            gen_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            
                            # Determine if we should encrypt for this recipient
                            should_encrypt = recipient['requires_encryption'] and recipient['has_key'] and recipient['pgp_key']
                            actual_file_name = file_name
                            download_url = ""
                            encryption_status = "Not Required"
                            
                            if should_encrypt and file_content:
                                # Encrypt the file for this recipient
                                try:
                                    encrypt_result = session.sql(f"""
                                        CALL SKI_CO_SSRS_FRAMEWORK.CONFIG.ENCRYPT_FILE(
                                            $${file_content}$$,
                                            $${recipient['pgp_key']}$$
                                        )
                                    """).collect()[0][0]
                                    
                                    if encrypt_result.get('success'):
                                        # Save encrypted content to stage
                                        encrypted_file_name = f"{base_file_name}_{recipient['email'].split('@')[0]}_encrypted.csv.enc"
                                        encrypted_content = encrypt_result['encrypted_content']
                                        
                                        # Write encrypted content to stage
                                        session.sql(f"""
                                            CREATE OR REPLACE TEMPORARY TABLE _temp_encrypted (content VARCHAR);
                                            INSERT INTO _temp_encrypted VALUES ($${encrypted_content}$$);
                                            COPY INTO @SKI_CO_SSRS_FRAMEWORK.STAGING.REPORT_OUTPUT/{encrypted_file_name}
                                            FROM _temp_encrypted
                                            FILE_FORMAT = (TYPE = CSV FIELD_OPTIONALLY_ENCLOSED_BY = NONE)
                                            OVERWRITE = TRUE
                                            SINGLE = TRUE
                                            HEADER = FALSE;
                                        """).collect()
                                        
                                        actual_file_name = encrypted_file_name
                                        encryption_status = "Encrypted (AES-256)"
                                        encrypted_count += 1
                                        
                                        # Generate URL for encrypted file
                                        download_url = session.sql(f"""
                                            SELECT GET_PRESIGNED_URL(
                                                @SKI_CO_SSRS_FRAMEWORK.STAGING.REPORT_OUTPUT, 
                                                '{encrypted_file_name}', 
                                                {link_expiry_hours * 3600}
                                            )
                                        """).collect()[0][0]
                                    else:
                                        # Encryption failed, fall back to unencrypted
                                        encryption_status = f"Failed: {encrypt_result.get('error', 'Unknown')[:50]}"
                                        download_url = session.sql(f"""
                                            SELECT GET_PRESIGNED_URL(
                                                @SKI_CO_SSRS_FRAMEWORK.STAGING.REPORT_OUTPUT, 
                                                '{file_name}', 
                                                {link_expiry_hours * 3600}
                                            )
                                        """).collect()[0][0]
                                except Exception as enc_error:
                                    encryption_status = f"Error: {str(enc_error)[:50]}"
                                    download_url = session.sql(f"""
                                        SELECT GET_PRESIGNED_URL(
                                            @SKI_CO_SSRS_FRAMEWORK.STAGING.REPORT_OUTPUT, 
                                            '{file_name}', 
                                            {link_expiry_hours * 3600}
                                        )
                                    """).collect()[0][0]
                            else:
                                # No encryption needed or no key available
                                if recipient['requires_encryption'] and not recipient['has_key']:
                                    encryption_status = "Required but No Key"
                                download_url = session.sql(f"""
                                    SELECT GET_PRESIGNED_URL(
                                        @SKI_CO_SSRS_FRAMEWORK.STAGING.REPORT_OUTPUT, 
                                        '{file_name}', 
                                        {link_expiry_hours * 3600}
                                    )
                                """).collect()[0][0]
                            
                            # Build HTML email
                            encryption_badge = ""
                            if "Encrypted" in encryption_status:
                                encryption_badge = '<span style="background: #28a745; color: white; padding: 3px 8px; border-radius: 4px; font-size: 12px;">🔒 ENCRYPTED</span>'
                            elif "Required but No Key" in encryption_status:
                                encryption_badge = '<span style="background: #ffc107; color: black; padding: 3px 8px; border-radius: 4px; font-size: 12px;">⚠️ NOT ENCRYPTED - No Key</span>'
                            
                            email_html = f"""
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px; }}
        .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, #1e3a5f 0%, #2d5a87 100%); color: white; padding: 30px; text-align: center; }}
        .header h1 {{ margin: 0; font-size: 24px; }}
        .content {{ padding: 30px; }}
        .greeting {{ font-size: 16px; color: #333; margin-bottom: 20px; }}
        .report-details {{ background: #f8f9fa; border-radius: 6px; padding: 20px; margin: 20px 0; }}
        .report-details table {{ width: 100%; border-collapse: collapse; }}
        .report-details td {{ padding: 8px 0; color: #555; }}
        .report-details td:first-child {{ font-weight: bold; color: #333; width: 40%; }}
        .download-btn {{ display: inline-block; background: linear-gradient(135deg, #28a745 0%, #20c997 100%); color: white; padding: 15px 40px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px; margin: 20px 0; }}
        .warning {{ background: #fff3cd; border: 1px solid #ffc107; border-radius: 6px; padding: 15px; margin: 20px 0; color: #856404; font-size: 14px; }}
        .encryption-notice {{ background: #d4edda; border: 1px solid #28a745; border-radius: 6px; padding: 15px; margin: 20px 0; color: #155724; font-size: 14px; }}
        .sender-info {{ background: #e8f4fd; border: 1px solid #bee5eb; border-radius: 6px; padding: 15px; margin: 20px 0; color: #0c5460; font-size: 14px; }}
        .footer {{ background: #f8f9fa; padding: 20px; text-align: center; color: #6c757d; font-size: 12px; border-top: 1px solid #e9ecef; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div style="font-size: 20px; font-weight: bold;">Ski Co.</div>
            <h1>Report Delivery</h1>
            <p>{report_info['REPORT_NAME']}</p>
        </div>
        <div class="content">
            <p class="greeting">Dear {recipient['name']},</p>
            <p>Your scheduled report has been generated and is ready for download. {encryption_badge}</p>
            
            <div class="sender-info">
                <strong>Sent By:</strong> {sender_name}<br>
                <strong>Contact:</strong> <a href="mailto:{sender_email}">{sender_email}</a>
            </div>
            
            <div class="report-details">
                <table>
                    <tr><td>Report Name</td><td>{report_info['REPORT_NAME']}</td></tr>
                    <tr><td>Generated</td><td>{gen_timestamp}</td></tr>
                    <tr><td>Format</td><td>{report_info['OUTPUT_FORMAT']}</td></tr>
                    <tr><td>File Name</td><td>{actual_file_name}</td></tr>
                    <tr><td>Encryption</td><td>{encryption_status}</td></tr>
                    <tr><td>Records</td><td>{count_result:,} rows</td></tr>
                </table>
            </div>
            
            {"<div class='encryption-notice'><strong>🔒 Security Notice:</strong> This file has been encrypted with your PGP public key. Use your private key to decrypt.</div>" if "Encrypted" in encryption_status else ""}
            
            <center>
                <a href="{download_url}" class="download-btn">Download Report</a>
            </center>
            
            <div class="warning">
                <strong>Note:</strong> This download link will expire in {link_expiry_hours} hours.
            </div>
        </div>
        <div class="footer">
            <p><strong>{sender_name}</strong></p>
            <p>Questions? Contact <a href="mailto:{sender_email}">{sender_email}</a></p>
            <p style="margin-top: 15px; color: #aaa;">Powered by Snowflake | Ski Co. Data Services</p>
        </div>
    </div>
</body>
</html>
"""
                            
                            # Log delivery attempt
                            is_encrypted = "Encrypted" in encryption_status
                            session.sql(f"""
                                INSERT INTO SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG 
                                (REPORT_ID, EXECUTION_ID, RECIPIENT_EMAIL, STATUS, FILE_NAME, FILE_SIZE_BYTES, ROW_COUNT, IS_ENCRYPTED, SENT_AT)
                                VALUES (
                                    '{selected_report_id}',
                                    '{exec_id}',
                                    '{recipient['email']}',
                                    'PENDING',
                                    '{actual_file_name}',
                                    {file_size},
                                    {count_result},
                                    {is_encrypted},
                                    CURRENT_TIMESTAMP()
                                )
                            """).collect()
                            
                            if not send_test:
                                use_external = "External" in email_method
                                
                                if use_external:
                                    # Use SendGrid for external emails
                                    result = session.sql(f"""
                                        CALL SKI_CO_SSRS_FRAMEWORK.CONFIG.SEND_EXTERNAL_EMAIL(
                                            '{recipient['email']}',
                                            '{recipient['name']}',
                                            'Report Ready: {report_info['REPORT_NAME']}',
                                            $${email_html}$$,
                                            '{sender_email}',
                                            '{sender_name}'
                                        )
                                    """).collect()[0][0]
                                    
                                    if result.get('success'):
                                        session.sql(f"""
                                            UPDATE SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG
                                            SET STATUS = 'SENT', DELIVERED_AT = CURRENT_TIMESTAMP()
                                            WHERE EXECUTION_ID = '{exec_id}'
                                        """).collect()
                                        status_msg = f"{'🔒 ' if is_encrypted else ''}Sent to {recipient['name']} ({recipient['email']})"
                                        st.success(status_msg)
                                        success_count += 1
                                    elif result.get('mode') == 'DEMO':
                                        session.sql(f"""
                                            UPDATE SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG
                                            SET STATUS = 'DEMO', LAST_ERROR = 'SendGrid API key not configured'
                                            WHERE EXECUTION_ID = '{exec_id}'
                                        """).collect()
                                        st.warning(f"{'🔒 ' if is_encrypted else ''}DEMO MODE: {recipient['name']} - Configure SendGrid for actual delivery")
                                        success_count += 1
                                    else:
                                        raise Exception(result.get('error', 'Unknown error'))
                                else:
                                    # Use Snowflake internal email
                                    session.sql(f"""
                                        CALL SYSTEM$SEND_EMAIL(
                                            'SSRS_EMAIL_INTEGRATION',
                                            '{recipient['email']}',
                                            'Report Ready: {report_info['REPORT_NAME']}',
                                            $${email_html}$$,
                                            'text/html'
                                        )
                                    """).collect()
                                    
                                    session.sql(f"""
                                        UPDATE SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG
                                        SET STATUS = 'SENT', DELIVERED_AT = CURRENT_TIMESTAMP()
                                        WHERE EXECUTION_ID = '{exec_id}'
                                    """).collect()
                                    
                                    status_msg = f"{'🔒 ' if is_encrypted else ''}Sent to {recipient['name']} ({recipient['email']})"
                                    st.success(status_msg)
                                    success_count += 1
                            else:
                                session.sql(f"""
                                    UPDATE SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG
                                    SET STATUS = 'LOGGED', LAST_ERROR = 'Test mode - email not sent'
                                    WHERE EXECUTION_ID = '{exec_id}'
                                """).collect()
                                st.info(f"{'🔒 ' if is_encrypted else ''}Logged for {recipient['name']} (test mode)")
                                success_count += 1
                            
                        except Exception as e:
                            error_count += 1
                            error_msg = str(e)[:200]
                            try:
                                session.sql(f"""
                                    UPDATE SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG
                                    SET STATUS = 'FAILED', LAST_ERROR = $${error_msg}$$
                                    WHERE EXECUTION_ID = '{exec_id}'
                                """).collect()
                            except:
                                pass
                            st.error(f"Failed: {recipient['name']} - {error_msg[:100]}")
                    
                    st.markdown("---")
                    if success_count > 0:
                        st.balloons()
                        summary = f"Completed: {success_count} successful, {error_count} failed"
                        if encrypted_count > 0:
                            summary += f", 🔒 {encrypted_count} encrypted"
                        st.success(summary)
                    
                    if error_count > 0 and "Internal" in email_method:
                        st.info("Tip: External recipients require 'External (SendGrid)' delivery method")
        else:
            st.warning("No recipients assigned. Go to Recipient Management to assign recipients.")
    else:
        st.info("No active reports found. Create a report first.")
except Exception as e:
    st.error(f"Error: {e}")
