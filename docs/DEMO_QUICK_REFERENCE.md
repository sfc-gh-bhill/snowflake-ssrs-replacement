# Snowflake SSRS Demo - Quick Reference Card

## Demo Flow (5 Minutes)

### Step 1: Show the Problem
> "SSRS is legacy, on-prem, doesn't scale. We need cloud-native reporting with PHI protection."

### Step 2: Show Architecture
Open `SSRS_Demo_Guide.html` - scroll to architecture diagram.

### Step 3: PHI Masking Demo (SQL)
```sql
-- As PHI user - see real data
USE ROLE PHI_EXTRACT_ROLE;
SELECT PATIENT_ID, FIRST_NAME, LAST_NAME, SSN, EMAIL 
FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.PATIENTS LIMIT 5;

-- As non-PHI user - see masked data
USE ROLE NOPHI_EXTRACT_ROLE;
SELECT PATIENT_ID, FIRST_NAME, LAST_NAME, SSN, EMAIL 
FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.PATIENTS LIMIT 5;
```

### Step 4: Streamlit App
Open: https://app.snowflake.com/<YOUR_ORG>/<YOUR_ACCOUNT>/#/streamlit-apps/SKI_CO_SSRS_FRAMEWORK.CONFIG.SSRS_ADMIN

Walk through:
1. **Dashboard** - Show metrics, configured reports, PHI demo
2. **Send Reports** - Select report, show recipients, generate & send
3. **Delivery History** - Show tracking

### Step 5: Email Demo
1. Select "Claims Analysis" report
2. Choose "External (SendGrid)" delivery
3. Add your email as additional recipient
4. Click "Generate Report & Send"
5. Show beautiful HTML email with download link

---

## Key Talking Points

| SSRS Problem | Snowflake Solution |
|--------------|-------------------|
| On-premise, hard to scale | Cloud-native, elastic |
| No native PHI protection | Dynamic data masking |
| Complex licensing | Pay-per-use |
| Limited email options | Native + external email |
| No audit trail | Complete delivery tracking |
| Separate from data | Data + reports together |

---

## SQL Quick Commands

```sql
-- Check reports
SELECT REPORT_NAME, OUTPUT_FORMAT, IS_ACTIVE 
FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.REPORT_DEFINITIONS;

-- Check recipients
SELECT DISPLAY_NAME, EMAIL_ADDRESS, HAS_PHI_ACCESS 
FROM SKI_CO_SSRS_FRAMEWORK.CONFIG.RECIPIENTS;

-- Check delivery history
SELECT REPORT_ID, RECIPIENT_EMAIL, STATUS, SENT_AT 
FROM SKI_CO_SSRS_FRAMEWORK.REPORTS.DELIVERY_LOG 
ORDER BY CREATED_AT DESC LIMIT 10;

-- Test email
CALL SYSTEM$SEND_EMAIL(
    'SSRS_EMAIL_INTEGRATION',
    'your.email@snowflake.com',
    'Test Email',
    'This is a test from the SSRS Framework.'
);
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Email not sending | Check ALLOWED_RECIPIENTS in notification integration |
| External email fails | Verify SendGrid API key is set |
| Masking not working | Ensure correct role (PHI_EXTRACT_ROLE vs NOPHI_EXTRACT_ROLE) |
| Streamlit error | Check warehouse is running, role has permissions |
| Download link fails | Verify stage exists and user has READ access |

---

## URLs

- **Streamlit App**: https://app.snowflake.com/<YOUR_ORG>/<YOUR_ACCOUNT>/#/streamlit-apps/SKI_CO_SSRS_FRAMEWORK.CONFIG.SSRS_ADMIN
- **Snowflake Account**: https://<YOUR_ACCOUNT>.snowflakecomputing.com
- **SendGrid Signup**: https://sendgrid.com (free tier)
- **AWS SES Docs**: See `AWS_SES_Integration_Guide.html`
