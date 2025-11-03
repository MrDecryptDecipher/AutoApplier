"""
📧 AutoApplier-X Email Manager
Gmail OAuth integration for automated email outreach and tracking
"""

import asyncio
import base64
import json
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import structlog
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from ..shared import get_logger, get_config, SecurityVault

logger = structlog.get_logger(__name__)


@dataclass
class EmailMessage:
    """Email message structure"""
    to: str
    subject: str
    body: str
    from_email: str = ""
    cc: Optional[str] = None
    bcc: Optional[str] = None
    attachments: List[str] = None
    message_id: Optional[str] = None
    thread_id: Optional[str] = None
    sent_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.attachments is None:
            self.attachments = []
        if self.sent_at is None:
            self.sent_at = datetime.utcnow()


@dataclass
class EmailThread:
    """Email thread/conversation"""
    thread_id: str
    subject: str
    participants: List[str]
    message_count: int
    last_message_date: datetime
    labels: List[str]
    snippet: str


class EmailManager:
    """
    Gmail integration for automated email management
    Handles OAuth authentication, sending, receiving, and tracking emails
    """
    
    def __init__(self):
        self.config = get_config()
        self.vault = SecurityVault()
        self.service = None
        self.credentials = None
        
        # Gmail API scopes
        self.scopes = [
            'https://www.googleapis.com/auth/gmail.send',
            'https://www.googleapis.com/auth/gmail.readonly',
            'https://www.googleapis.com/auth/gmail.modify'
        ]
        
        # Email tracking
        self.sent_emails: List[EmailMessage] = []
        self.received_emails: List[EmailMessage] = []
        
        logger.info("Email Manager initialized")
    
    async def authenticate(self, force_refresh: bool = False) -> bool:
        """
        Authenticate with Gmail using OAuth2
        
        Args:
            force_refresh: Force credential refresh
            
        Returns:
            True if authentication successful
        """
        try:
            # Try to load existing credentials
            if not force_refresh:
                creds_data = self.vault.get_credential('gmail', 'oauth_token')
                if creds_data:
                    self.credentials = Credentials.from_authorized_user_info(
                        creds_data, self.scopes
                    )
            
            # Refresh credentials if needed
            if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                self.credentials.refresh(Request())
                
                # Save refreshed credentials
                self.vault.store_credential('gmail', 'oauth_token', 
                                          json.loads(self.credentials.to_json()))
            
            # If no valid credentials, start OAuth flow
            if not self.credentials or not self.credentials.valid:
                success = await self._start_oauth_flow()
                if not success:
                    return False
            
            # Build Gmail service
            self.service = build('gmail', 'v1', credentials=self.credentials)
            
            # Test connection
            profile = self.service.users().getProfile(userId='me').execute()
            
            logger.info("Gmail authentication successful", 
                       email=profile.get('emailAddress'))
            
            return True
            
        except Exception as e:
            logger.error("Gmail authentication failed", error=str(e))
            return False
    
    async def _start_oauth_flow(self) -> bool:
        """Start OAuth2 flow for Gmail authentication"""
        try:
            # Get OAuth credentials from vault
            oauth_config = self.vault.get_credential('gmail', 'oauth_config')
            if not oauth_config:
                logger.error("Gmail OAuth config not found in vault")
                return False
            
            # Create flow
            flow = Flow.from_client_config(
                oauth_config,
                scopes=self.scopes,
                redirect_uri='http://localhost:8080'
            )
            
            # Get authorization URL
            auth_url, _ = flow.authorization_url(prompt='consent')
            
            logger.info("Please visit this URL to authorize the application:", url=auth_url)
            
            # In production, this would be handled by a web interface
            # For now, we'll simulate the flow
            logger.warning("OAuth flow requires manual intervention - implement web callback")
            
            return False
            
        except Exception as e:
            logger.error("OAuth flow failed", error=str(e))
            return False
    
    async def send_email(self, email: EmailMessage) -> bool:
        """
        Send an email via Gmail
        
        Args:
            email: EmailMessage to send
            
        Returns:
            True if email sent successfully
        """
        try:
            if not self.service:
                if not await self.authenticate():
                    return False
            
            # Create message
            message = self._create_message(email)
            
            # Send message
            result = self.service.users().messages().send(
                userId='me', body=message
            ).execute()
            
            # Update email with sent information
            email.message_id = result['id']
            email.thread_id = result.get('threadId')
            email.sent_at = datetime.utcnow()
            
            # Track sent email
            self.sent_emails.append(email)
            
            logger.info("Email sent successfully", 
                       to=email.to,
                       subject=email.subject,
                       message_id=email.message_id)
            
            return True
            
        except HttpError as e:
            logger.error("Gmail API error", error=str(e))
            return False
        except Exception as e:
            logger.error("Email sending failed", error=str(e))
            return False
    
    def _create_message(self, email: EmailMessage) -> Dict[str, str]:
        """Create Gmail API message from EmailMessage"""
        # Create MIME message
        if email.attachments:
            message = MIMEMultipart()
        else:
            message = MIMEText(email.body, 'html')
            
        if isinstance(message, MIMEMultipart):
            message.attach(MIMEText(email.body, 'html'))
        
        message['to'] = email.to
        message['subject'] = email.subject
        
        if email.cc:
            message['cc'] = email.cc
        if email.bcc:
            message['bcc'] = email.bcc
        
        # Add attachments
        for attachment_path in email.attachments:
            try:
                with open(attachment_path, 'rb') as f:
                    attachment = MIMEBase('application', 'octet-stream')
                    attachment.set_payload(f.read())
                    encoders.encode_base64(attachment)
                    
                    filename = attachment_path.split('/')[-1]
                    attachment.add_header(
                        'Content-Disposition',
                        f'attachment; filename= {filename}'
                    )
                    message.attach(attachment)
            except Exception as e:
                logger.warning("Failed to attach file", 
                             file=attachment_path, error=str(e))
        
        # Encode message
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        return {'raw': raw_message}
    
    async def get_inbox_messages(self, query: str = "", max_results: int = 50) -> List[EmailMessage]:
        """
        Get messages from inbox
        
        Args:
            query: Gmail search query
            max_results: Maximum number of messages to retrieve
            
        Returns:
            List of EmailMessage objects
        """
        try:
            if not self.service:
                if not await self.authenticate():
                    return []
            
            # Search messages
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            email_messages = []
            
            for message in messages:
                try:
                    # Get full message
                    msg = self.service.users().messages().get(
                        userId='me',
                        id=message['id'],
                        format='full'
                    ).execute()
                    
                    email_msg = self._parse_gmail_message(msg)
                    if email_msg:
                        email_messages.append(email_msg)
                        
                except Exception as e:
                    logger.warning("Failed to parse message", 
                                 message_id=message['id'], error=str(e))
                    continue
            
            logger.info("Retrieved inbox messages", count=len(email_messages))
            return email_messages
            
        except Exception as e:
            logger.error("Failed to get inbox messages", error=str(e))
            return []
    
    def _parse_gmail_message(self, msg: Dict[str, Any]) -> Optional[EmailMessage]:
        """Parse Gmail API message to EmailMessage"""
        try:
            headers = msg['payload'].get('headers', [])
            
            # Extract headers
            subject = ""
            from_email = ""
            to_email = ""
            
            for header in headers:
                name = header['name'].lower()
                value = header['value']
                
                if name == 'subject':
                    subject = value
                elif name == 'from':
                    from_email = value
                elif name == 'to':
                    to_email = value
            
            # Extract body
            body = self._extract_message_body(msg['payload'])
            
            # Parse date
            internal_date = int(msg['internalDate']) / 1000
            sent_at = datetime.fromtimestamp(internal_date)
            
            return EmailMessage(
                to=to_email,
                subject=subject,
                body=body,
                from_email=from_email,
                message_id=msg['id'],
                thread_id=msg.get('threadId'),
                sent_at=sent_at
            )
            
        except Exception as e:
            logger.warning("Failed to parse Gmail message", error=str(e))
            return None
    
    def _extract_message_body(self, payload: Dict[str, Any]) -> str:
        """Extract message body from Gmail payload"""
        try:
            if 'parts' in payload:
                # Multipart message
                for part in payload['parts']:
                    if part['mimeType'] == 'text/html':
                        data = part['body'].get('data', '')
                        return base64.urlsafe_b64decode(data).decode('utf-8')
                    elif part['mimeType'] == 'text/plain':
                        data = part['body'].get('data', '')
                        return base64.urlsafe_b64decode(data).decode('utf-8')
            else:
                # Single part message
                if payload['mimeType'] in ['text/html', 'text/plain']:
                    data = payload['body'].get('data', '')
                    return base64.urlsafe_b64decode(data).decode('utf-8')
            
            return ""
            
        except Exception as e:
            logger.warning("Failed to extract message body", error=str(e))
            return ""
    
    async def check_for_replies(self, original_message_id: str) -> List[EmailMessage]:
        """Check for replies to a specific message"""
        try:
            # Find the thread for the original message
            original_msg = self.service.users().messages().get(
                userId='me',
                id=original_message_id
            ).execute()
            
            thread_id = original_msg.get('threadId')
            if not thread_id:
                return []
            
            # Get all messages in thread
            thread = self.service.users().threads().get(
                userId='me',
                id=thread_id
            ).execute()
            
            replies = []
            for message in thread['messages']:
                if message['id'] != original_message_id:
                    email_msg = self._parse_gmail_message(message)
                    if email_msg:
                        replies.append(email_msg)
            
            return replies
            
        except Exception as e:
            logger.error("Failed to check for replies", error=str(e))
            return []
    
    async def mark_as_read(self, message_id: str) -> bool:
        """Mark message as read"""
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            
            return True
            
        except Exception as e:
            logger.error("Failed to mark as read", message_id=message_id, error=str(e))
            return False
    
    async def add_label(self, message_id: str, label: str) -> bool:
        """Add label to message"""
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'addLabelIds': [label]}
            ).execute()
            
            return True
            
        except Exception as e:
            logger.error("Failed to add label", message_id=message_id, error=str(e))
            return False
    
    def get_sent_email_stats(self, days: int = 7) -> Dict[str, Any]:
        """Get statistics for sent emails"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        recent_emails = [
            email for email in self.sent_emails
            if email.sent_at and email.sent_at > cutoff_date
        ]
        
        return {
            'total_sent': len(recent_emails),
            'daily_average': len(recent_emails) / days,
            'recipients': list(set(email.to for email in recent_emails)),
            'subjects': [email.subject for email in recent_emails]
        }


if __name__ == "__main__":
    # Example usage
    async def test_email_manager():
        manager = EmailManager()
        
        # Test authentication
        if await manager.authenticate():
            print("✅ Gmail authentication successful")
            
            # Test sending email
            test_email = EmailMessage(
                to="test@example.com",
                subject="Test Email from AutoApplier-X",
                body="<p>This is a test email from the AutoApplier-X system.</p>"
            )
            
            # Note: Don't actually send in test
            print("📧 Email manager ready for use")
        else:
            print("❌ Gmail authentication failed")
    
    # asyncio.run(test_email_manager())
    print("Email Manager ready for use")
