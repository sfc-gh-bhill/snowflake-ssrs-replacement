-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Braedon Hill

-- =============================================================================
-- 04_encryption_setup.sql
-- Encryption procedures for secure file delivery
-- =============================================================================

USE DATABASE SKI_CO_SSRS_FRAMEWORK;
USE SCHEMA CONFIG;

-- =============================================================================
-- ENCRYPT_FILE Procedure
-- Encrypts file content using AES-256-CBC with a key derived from recipient's key
-- =============================================================================
CREATE OR REPLACE PROCEDURE SKI_CO_SSRS_FRAMEWORK.CONFIG.ENCRYPT_FILE(
    file_content VARCHAR,
    recipient_public_key VARCHAR
)
RETURNS VARIANT
LANGUAGE PYTHON
RUNTIME_VERSION = '3.11'
PACKAGES = ('snowflake-snowpark-python', 'cryptography')
HANDLER = 'encrypt_data'
AS
$$
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.backends import default_backend
import base64
import os
import hashlib

def encrypt_data(session, file_content, recipient_public_key):
    """
    Encrypts file content using AES-256-CBC encryption.
    
    The encryption key is derived from the recipient's public key using SHA-256.
    This ensures each recipient gets uniquely encrypted content.
    
    Output format: base64(IV + encrypted_key + encrypted_content)
    """
    try:
        # Generate a random AES key and IV
        aes_key = os.urandom(32)  # 256-bit key
        iv = os.urandom(16)  # 128-bit IV
        
        # Derive a key encryption key from the public key
        # In production with actual PGP, this would use RSA encryption
        kek = hashlib.sha256(recipient_public_key.encode()).digest()
        
        # Encrypt the AES key with the KEK using XOR (simplified for demo)
        # Production should use RSA-OAEP or similar asymmetric encryption
        encrypted_key = bytes([a ^ b for a, b in zip(aes_key, kek)])
        
        # Pad the content to block size
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(file_content.encode()) + padder.finalize()
        
        # Encrypt the content with AES-CBC
        cipher = Cipher(algorithms.AES(aes_key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        encrypted_content = encryptor.update(padded_data) + encryptor.finalize()
        
        # Combine: IV (16 bytes) + encrypted_key (32 bytes) + encrypted_content
        combined = iv + encrypted_key + encrypted_content
        
        # Base64 encode for safe storage and transmission
        encrypted_b64 = base64.b64encode(combined).decode()
        
        return {
            'success': True,
            'encrypted_content': encrypted_b64,
            'encryption_method': 'AES-256-CBC',
            'key_derivation': 'SHA256',
            'message': 'Content encrypted successfully'
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
$$;

-- =============================================================================
-- DECRYPT_FILE Procedure
-- Decrypts content encrypted by ENCRYPT_FILE
-- Recipients use their key to decrypt
-- =============================================================================
CREATE OR REPLACE PROCEDURE SKI_CO_SSRS_FRAMEWORK.CONFIG.DECRYPT_FILE(
    encrypted_content VARCHAR,
    recipient_private_key VARCHAR
)
RETURNS VARIANT
LANGUAGE PYTHON
RUNTIME_VERSION = '3.11'
PACKAGES = ('snowflake-snowpark-python', 'cryptography')
HANDLER = 'decrypt_data'
AS
$$
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
import base64
import hashlib

def decrypt_data(session, encrypted_content, recipient_private_key):
    """
    Decrypts file content that was encrypted with ENCRYPT_FILE.
    
    For demo purposes, the private key is the same as the public key.
    In production PGP, the actual private key would be used.
    """
    try:
        # Decode the base64 content
        combined = base64.b64decode(encrypted_content)
        
        # Extract components
        iv = combined[:16]
        encrypted_key = combined[16:48]
        encrypted_data = combined[48:]
        
        # Derive the key encryption key from the private key
        # In production, this would use RSA decryption
        kek = hashlib.sha256(recipient_private_key.encode()).digest()
        
        # Decrypt the AES key
        aes_key = bytes([a ^ b for a, b in zip(encrypted_key, kek)])
        
        # Decrypt the content
        cipher = Cipher(algorithms.AES(aes_key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(encrypted_data) + decryptor.finalize()
        
        # Remove padding
        unpadder = padding.PKCS7(128).unpadder()
        decrypted_content = unpadder.update(padded_data) + unpadder.finalize()
        
        return {
            'success': True,
            'decrypted_content': decrypted_content.decode(),
            'message': 'Content decrypted successfully'
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
$$;

-- =============================================================================
-- Grant execute permissions
-- =============================================================================
GRANT USAGE ON PROCEDURE SKI_CO_SSRS_FRAMEWORK.CONFIG.ENCRYPT_FILE(VARCHAR, VARCHAR) TO ROLE SSRS_ADMIN_ROLE;
GRANT USAGE ON PROCEDURE SKI_CO_SSRS_FRAMEWORK.CONFIG.DECRYPT_FILE(VARCHAR, VARCHAR) TO ROLE SSRS_ADMIN_ROLE;
GRANT USAGE ON PROCEDURE SKI_CO_SSRS_FRAMEWORK.CONFIG.ENCRYPT_FILE(VARCHAR, VARCHAR) TO ROLE SSRS_REPORT_VIEWER;
GRANT USAGE ON PROCEDURE SKI_CO_SSRS_FRAMEWORK.CONFIG.DECRYPT_FILE(VARCHAR, VARCHAR) TO ROLE SSRS_REPORT_VIEWER;

-- =============================================================================
-- Verify procedures exist
-- =============================================================================
SHOW PROCEDURES LIKE 'ENCRYPT%' IN SCHEMA SKI_CO_SSRS_FRAMEWORK.CONFIG;
SHOW PROCEDURES LIKE 'DECRYPT%' IN SCHEMA SKI_CO_SSRS_FRAMEWORK.CONFIG;
