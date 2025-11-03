"""
🔐 AutoApplier-X Security Credential Vault
AES-encrypted local storage for OAuth2 tokens, API keys, and sensitive credentials
"""

import os
import json
import base64
import hashlib
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import structlog

logger = structlog.get_logger(__name__)


class SecurityVault:
    """
    AES-encrypted credential vault for secure storage of sensitive data
    """
    
    def __init__(self, vault_path: str = "data/vault.enc", master_password: Optional[str] = None):
        self.vault_path = vault_path
        self.master_password = master_password or os.getenv("AUTOAPPLIER_MASTER_PASSWORD", "default_secure_key")
        self._fernet = None
        self._credentials = {}
        
        # Ensure vault directory exists
        vault_dir = os.path.dirname(vault_path)
        if vault_dir:  # Only create directory if path has a directory component
            os.makedirs(vault_dir, exist_ok=True)
        
        # Initialize encryption
        self._init_encryption()
        
        # Load existing vault if it exists
        self._load_vault()
        
        logger.info("Security vault initialized", vault_path=vault_path)
    
    def _init_encryption(self):
        """Initialize Fernet encryption with PBKDF2 key derivation"""
        # Use a fixed salt for consistency (in production, use random salt stored separately)
        salt = b'autoapplier_salt_2024'
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(self.master_password.encode()))
        self._fernet = Fernet(key)
    
    def _load_vault(self):
        """Load and decrypt existing vault file"""
        if os.path.exists(self.vault_path):
            try:
                with open(self.vault_path, 'rb') as f:
                    encrypted_data = f.read()
                
                decrypted_data = self._fernet.decrypt(encrypted_data)
                self._credentials = json.loads(decrypted_data.decode())
                
                logger.info("Vault loaded successfully", credential_count=len(self._credentials))
            except Exception as e:
                logger.error("Failed to load vault", error=str(e))
                self._credentials = {}
        else:
            logger.info("No existing vault found, creating new one")
    
    def _save_vault(self):
        """Encrypt and save vault to file"""
        try:
            # Convert credentials to JSON
            json_data = json.dumps(self._credentials, indent=2)
            
            # Encrypt the data
            encrypted_data = self._fernet.encrypt(json_data.encode())
            
            # Write to file
            with open(self.vault_path, 'wb') as f:
                f.write(encrypted_data)
            
            logger.info("Vault saved successfully", credential_count=len(self._credentials))
        except Exception as e:
            logger.error("Failed to save vault", error=str(e))
            raise
    
    def store_credential(self, service: str, credential_type: str, data: Dict[str, Any]):
        """
        Store a credential in the vault
        
        Args:
            service: Service name (e.g., 'openai', 'gmail', 'linkedin')
            credential_type: Type of credential (e.g., 'api_key', 'oauth_token', 'password')
            data: Credential data dictionary
        """
        if service not in self._credentials:
            self._credentials[service] = {}
        
        self._credentials[service][credential_type] = {
            'data': data,
            'created_at': self._get_timestamp(),
            'updated_at': self._get_timestamp()
        }
        
        self._save_vault()
        logger.info("Credential stored", service=service, type=credential_type)
    
    def get_credential(self, service: str, credential_type: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a credential from the vault
        
        Args:
            service: Service name
            credential_type: Type of credential
            
        Returns:
            Credential data or None if not found
        """
        try:
            return self._credentials[service][credential_type]['data']
        except KeyError:
            logger.warning("Credential not found", service=service, type=credential_type)
            return None
    
    def update_credential(self, service: str, credential_type: str, data: Dict[str, Any]):
        """Update an existing credential"""
        if service in self._credentials and credential_type in self._credentials[service]:
            self._credentials[service][credential_type]['data'] = data
            self._credentials[service][credential_type]['updated_at'] = self._get_timestamp()
            self._save_vault()
            logger.info("Credential updated", service=service, type=credential_type)
        else:
            logger.warning("Credential not found for update", service=service, type=credential_type)
    
    def delete_credential(self, service: str, credential_type: str):
        """Delete a credential from the vault"""
        try:
            del self._credentials[service][credential_type]
            if not self._credentials[service]:  # Remove service if no credentials left
                del self._credentials[service]
            self._save_vault()
            logger.info("Credential deleted", service=service, type=credential_type)
        except KeyError:
            logger.warning("Credential not found for deletion", service=service, type=credential_type)
    
    def list_services(self) -> list:
        """List all services with stored credentials"""
        return list(self._credentials.keys())
    
    def list_credential_types(self, service: str) -> list:
        """List all credential types for a service"""
        return list(self._credentials.get(service, {}).keys())
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.utcnow().isoformat()
    
    def export_vault(self, export_path: str, include_sensitive: bool = False):
        """
        Export vault contents (for backup or migration)
        
        Args:
            export_path: Path to export file
            include_sensitive: Whether to include actual credential data
        """
        export_data = {}
        
        for service, credentials in self._credentials.items():
            export_data[service] = {}
            for cred_type, cred_info in credentials.items():
                if include_sensitive:
                    export_data[service][cred_type] = cred_info
                else:
                    # Export metadata only
                    export_data[service][cred_type] = {
                        'created_at': cred_info['created_at'],
                        'updated_at': cred_info['updated_at'],
                        'has_data': bool(cred_info['data'])
                    }
        
        with open(export_path, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        logger.info("Vault exported", export_path=export_path, include_sensitive=include_sensitive)


# Convenience functions for common credential types
def store_api_key(service: str, api_key: str, additional_data: Dict[str, Any] = None):
    """Store an API key"""
    vault = SecurityVault()
    data = {'api_key': api_key}
    if additional_data:
        data.update(additional_data)
    vault.store_credential(service, 'api_key', data)


def get_api_key(service: str) -> Optional[str]:
    """Get an API key"""
    vault = SecurityVault()
    cred = vault.get_credential(service, 'api_key')
    return cred.get('api_key') if cred else None


def store_oauth_token(service: str, access_token: str, refresh_token: str = None, 
                     expires_at: str = None, additional_data: Dict[str, Any] = None):
    """Store OAuth tokens"""
    vault = SecurityVault()
    data = {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'expires_at': expires_at
    }
    if additional_data:
        data.update(additional_data)
    vault.store_credential(service, 'oauth_token', data)


def get_oauth_token(service: str) -> Optional[Dict[str, Any]]:
    """Get OAuth tokens"""
    vault = SecurityVault()
    return vault.get_credential(service, 'oauth_token')


if __name__ == "__main__":
    # Example usage
    vault = SecurityVault()
    
    # Store some example credentials
    store_api_key('openai', 'sk-example-key-123')
    store_oauth_token('gmail', 'access_token_123', 'refresh_token_456', '2024-12-31T23:59:59Z')
    
    # Retrieve credentials
    openai_key = get_api_key('openai')
    gmail_tokens = get_oauth_token('gmail')
    
    print(f"OpenAI API Key: {openai_key}")
    print(f"Gmail Tokens: {gmail_tokens}")
    
    # List services
    print(f"Services: {vault.list_services()}")
