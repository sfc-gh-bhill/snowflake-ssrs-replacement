# Snowflake SSRS Replacement Framework

A complete Snowflake-native solution to replace SQL Server Reporting Services (SSRS) for healthcare data reporting with PHI protection, encryption, email delivery, and compliance features.

> **This repository is PUBLIC** - Clone it, customize it, and use Cortex Code CLI to implement it in your Snowflake account!

---

## Implement with Cortex Code (Recommended)

The fastest way to deploy this framework is using **Cortex Code CLI** - Snowflake's AI-powered development assistant.

### Quick Start with Cortex Code

```bash
# 1. Clone this repository
git clone https://github.com/your-org/snowflake-ssrs-replacement.git
cd snowflake-ssrs-replacement

# 2. Start Cortex Code
cortex --connection YOUR_SNOWFLAKE_CONNECTION

# 3. Ask Cortex to build everything
You: Please deploy this SSRS Framework to my Snowflake account.
     Run the SQL setup scripts and deploy the Streamlit app.
```

**That's it!** Cortex Code will:
- Read and execute all SQL setup scripts
- Create the database, schemas, tables, and procedures
- Deploy the Streamlit application
- Configure email integrations
- Set up encryption procedures

### Learn More About Cortex Code

See **[docs/Cortex_Code_Getting_Started_Guide.html](docs/Cortex_Code_Getting_Started_Guide.html)** for:
- Installation instructions
- VS Code integration
- Keyboard shortcuts and commands
- Real examples and troubleshooting
- Best practices

---

## Features

- **Report Management** - Create, configure, and schedule report definitions
- **Recipient Management** - Manage email recipients with PHI access controls and PGP keys
- **PHI Data Masking** - Dynamic data masking based on user roles (PHI_ROLE vs NOPHI_ROLE)
- **File Encryption** - AES-256-CBC encryption for sensitive report files per recipient
- **Email Delivery** - Send reports via Snowflake native email or external services (SendGrid/AWS SES)
- **Download Links** - Pre-signed URLs for secure report file downloads
- **Delivery Tracking** - Complete audit trail of all report deliveries with encryption status
- **Streamlit Admin UI** - Web-based management interface

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         SNOWFLAKE                                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐ │
│  │   CONFIG    │  │  ANALYTICS  │  │   REPORTS   │  │  STAGING   │ │
│  │  - Reports  │  │  - Patients │  │  - Delivery │  │  - Output  │ │
│  │  - Recipients│  │  - Claims   │  │    Log      │  │    Files   │ │
│  │  - Settings │  │  - Providers│  │  - Archive  │  │ - Encrypted│ │
│  │  - Encrypt  │  │             │  │             │  │   Files    │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘ │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────────┐│
│  │                    STREAMLIT ADMIN UI                           ││
│  │  Dashboard │ Reports │ Recipients │ Send │ History │ Settings  ││
│  └─────────────────────────────────────────────────────────────────┘│
│                                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────────────┐ │
│  │  Masking     │  │  Email       │  │  External Access          │ │
│  │  Policies    │  │  Integration │  │  (SendGrid/AWS SES)       │ │
│  └──────────────┘  └──────────────┘  └───────────────────────────┘ │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  ENCRYPTION PROCEDURES                                        │  │
│  │  - ENCRYPT_FILE (AES-256-CBC)                                │  │
│  │  - DECRYPT_FILE (for recipient decryption)                   │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

## Repository Structure

```
SSRS_to_Snowflake_Repo/
├── README.md                    # This file
├── streamlit/                   # Streamlit application
│   ├── app.py                   # Main dashboard
│   ├── snowflake.yml           # Deployment configuration
│   └── pages/
│       ├── 1_Report_Management.py
│       ├── 2_Recipient_Management.py  # Includes PGP key management
│       ├── 3_Send_Reports.py          # Encryption-enabled delivery
│       ├── 4_Delivery_History.py
│       └── 5_Admin_Settings.py
├── sql/                         # SQL setup scripts
│   ├── 01_complete_setup.sql   # Full database setup
│   ├── 02_streamlit_permissions.sql
│   ├── 03_update_email_config.sql
│   └── 04_encryption_setup.sql # Encryption procedures
├── docs/                        # Documentation
│   ├── Cortex_Code_Getting_Started_Guide.html  # ⭐ START HERE
│   ├── SSRS_Demo_Guide.html
│   ├── AWS_SES_Integration_Guide.html
│   └── DEMO_QUICK_REFERENCE.md
└── config/                      # Configuration templates
    └── snowflake_config_template.toml
```

## Implementation Options

### Option 1: Use Cortex Code (Recommended)

```bash
# Clone and navigate to repo
git clone https://github.com/your-org/snowflake-ssrs-replacement.git
cd snowflake-ssrs-replacement

# Start Cortex Code
cortex

# Tell it what you want
You: Build this framework in my Snowflake account
```

Cortex Code will handle everything - reading files, executing SQL, deploying apps, and configuring integrations.

### Option 2: Manual Setup

#### Step 1: Run SQL Setup

```sql
-- Execute in Snowflake as ACCOUNTADMIN
-- Run: sql/01_complete_setup.sql
-- Run: sql/04_encryption_setup.sql
```

#### Step 2: Deploy Streamlit App

```bash
cd streamlit
snow streamlit deploy ssrs_admin \
    --database SKI_CO_SSRS_FRAMEWORK \
    --schema CONFIG \
    --replace
```

#### Step 3: Configure Email

```sql
-- For external email (SendGrid):
ALTER SECRET SKI_CO_SSRS_FRAMEWORK.CONFIG.SENDGRID_API_KEY
SET SECRET_STRING = 'your-sendgrid-api-key';

-- For internal email:
ALTER NOTIFICATION INTEGRATION SSRS_EMAIL_INTEGRATION
SET ALLOWED_RECIPIENTS = ('user@company.com');
```

#### Step 4: Access the App

Navigate to: `https://app.snowflake.com/<org>/<account>/#/streamlit-apps/SKI_CO_SSRS_FRAMEWORK.CONFIG.SSRS_ADMIN`

---

## Customization with Cortex Code

Once deployed, use Cortex Code to customize the framework:

```bash
# Add a new report
You: Create a new report called "Monthly Revenue Summary" that shows
     revenue by product category for the past 30 days

# Add encryption for a recipient  
You: Set up encryption for admin@skicodata.com with this PGP key...

# Modify the UI
You: Add a date range filter to the Send Reports page

# Troubleshoot issues
You: The email delivery is failing with "recipients not allowed" - help me fix it
```

---

## File Encryption

The framework supports per-recipient file encryption using AES-256-CBC.

### How It Works

1. **Configure Recipients** - Add PGP public key for each recipient requiring encryption
2. **Enable Encryption** - Set `REQUIRES_ENCRYPTION = TRUE` for recipients
3. **Send Reports** - Files are automatically encrypted for recipients with keys
4. **Track Status** - Delivery log shows encryption status for each delivery

### Encryption Flow

```
┌─────────────┐     ┌─────────────┐     ┌──────────────┐
│  Generate   │────>│  Encrypt    │────>│  Upload to   │
│  CSV Report │     │  with Key   │     │  Stage       │
└─────────────┘     └─────────────┘     └──────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │ Recipient's │
                    │ PGP Key     │
                    └─────────────┘
```

### Encryption Procedures

```sql
-- Encrypt file content
CALL SKI_CO_SSRS_FRAMEWORK.CONFIG.ENCRYPT_FILE(
    'file_content_here',
    'recipient_pgp_public_key'
);

-- Decrypt (for testing/validation)
CALL SKI_CO_SSRS_FRAMEWORK.CONFIG.DECRYPT_FILE(
    'encrypted_base64_content',
    'recipient_key'
);
```

### Managing PGP Keys

Navigate to **Recipient Management** > **Edit PGP Keys** tab to:
- Add/update PGP public keys for recipients
- Enable/disable encryption requirements
- Test encryption with stored keys

## PHI Data Masking Demo

The framework demonstrates Snowflake's dynamic data masking:

| Role | SSN View | Name View |
|------|----------|-----------|
| PHI_EXTRACT_ROLE | 123-45-6789 | John Smith |
| NOPHI_EXTRACT_ROLE | ***-**-6789 | J**** S**** |

```sql
-- Test as PHI user
USE ROLE PHI_EXTRACT_ROLE;
SELECT * FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.PATIENTS;

-- Test as non-PHI user
USE ROLE NOPHI_EXTRACT_ROLE;
SELECT * FROM SKI_CO_SSRS_FRAMEWORK.ANALYTICS.PATIENTS;
```

## Email Delivery Options

### Internal (Snowflake Native)
- Uses `SYSTEM$SEND_EMAIL`
- Only sends to verified Snowflake account users
- No additional setup required

### External (SendGrid)
- Uses External Access Integration
- Sends to any email address
- Requires SendGrid API key (free tier: 100/day)

### External (AWS SES)
- Uses External Access Integration
- Production-grade delivery
- See `docs/AWS_SES_Integration_Guide.html`

## Database Objects

### Schemas
| Schema | Purpose |
|--------|---------|
| CONFIG | Configuration tables, procedures, Streamlit stage |
| ANALYTICS | Business data (patients, claims, providers) |
| REPORTS | Delivery logs, archives, execution history |
| STAGING | Report output files (encrypted and unencrypted) |

### Key Tables
- `CONFIG.REPORT_DEFINITIONS` - Report configurations
- `CONFIG.RECIPIENTS` - Email recipients with PGP keys
- `CONFIG.REPORT_RECIPIENTS` - Report-recipient mappings
- `ANALYTICS.PATIENTS` - Sample patient data (with masking)
- `REPORTS.DELIVERY_LOG` - Email delivery tracking (includes IS_ENCRYPTED)

### Procedures
- `CONFIG.ENCRYPT_FILE` - AES-256-CBC file encryption
- `CONFIG.DECRYPT_FILE` - File decryption for testing
- `CONFIG.SEND_EXTERNAL_EMAIL` - SendGrid email delivery

### Masking Policies
- `SSN_MASK` - Social Security Numbers
- `NAME_MASK` - First/Last names
- `EMAIL_MASK` - Email addresses
- `DOB_MASK` - Date of birth
- `PHONE_MASK` - Phone numbers

## Security Features

| Feature | Description |
|---------|-------------|
| Dynamic Masking | PHI fields masked based on user role |
| File Encryption | AES-256-CBC per-recipient encryption |
| Pre-signed URLs | Time-limited download links |
| Audit Trail | Complete delivery history with encryption status |
| Role-based Access | Separate roles for PHI/non-PHI users |

## Requirements

- Snowflake Enterprise Edition (for masking policies)
- ACCOUNTADMIN role (for initial setup)
- Snow CLI (for Streamlit deployment)
- Cortex Code CLI (recommended for implementation)
- SendGrid account (for external email, optional)

## Documentation

| Document | Description |
|----------|-------------|
| [Cortex_Code_Getting_Started_Guide.html](docs/Cortex_Code_Getting_Started_Guide.html) | **Start here!** Complete guide to using Cortex Code |
| [SSRS_Demo_Guide.html](docs/SSRS_Demo_Guide.html) | Demo walkthrough and feature guide |
| [AWS_SES_Integration_Guide.html](docs/AWS_SES_Integration_Guide.html) | Production email setup with AWS SES |
| [DEMO_QUICK_REFERENCE.md](docs/DEMO_QUICK_REFERENCE.md) | Quick reference for demos |

## Support

For questions or issues:
1. Check the documentation in `/docs`
2. Use Cortex Code: `cortex` → "Help me troubleshoot..."
3. Contact the Snowflake Data Services team

---

**Version:** 1.2  
**Last Updated:** February 2026  
**Powered by Snowflake + Cortex Code**


---

## Disclaimer

This project was created by Braedon Hill as a personal/educational/demonstration exercise.
It is **not** official Snowflake documentation or software and is **not** reviewed,
endorsed, or supported by Snowflake Inc.

Provided "AS IS" — see [DISCLAIMER.md](./DISCLAIMER.md) for full details.

![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)
