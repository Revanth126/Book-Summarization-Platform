"""
Cloud Storage Integration Module - Task 21
Handles OAuth flows and file operations for Google Drive, Dropbox, and OneDrive
Requirements: US-046, US-047
"""

import os
import requests
from datetime import datetime, timedelta
from urllib.parse import urlencode
import json

# ============================================================================
# Configuration
# ============================================================================

# Google Drive OAuth Configuration
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID', '')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET', '')
GOOGLE_REDIRECT_URI = os.getenv('GOOGLE_REDIRECT_URI', 'http://localhost:5000/cloud/callback/google')
GOOGLE_AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
GOOGLE_TOKEN_URL = 'https://oauth2.googleapis.com/token'
GOOGLE_API_BASE = 'https://www.googleapis.com/drive/v3'

# Dropbox OAuth Configuration
DROPBOX_CLIENT_ID = os.getenv('DROPBOX_CLIENT_ID', '')
DROPBOX_CLIENT_SECRET = os.getenv('DROPBOX_CLIENT_SECRET', '')
DROPBOX_REDIRECT_URI = os.getenv('DROPBOX_REDIRECT_URI', 'http://localhost:5000/cloud/callback/dropbox')
DROPBOX_AUTH_URL = 'https://www.dropbox.com/oauth2/authorize'
DROPBOX_TOKEN_URL = 'https://api.dropboxapi.com/oauth2/token'
DROPBOX_API_BASE = 'https://api.dropboxapi.com/2'

# OneDrive OAuth Configuration
ONEDRIVE_CLIENT_ID = os.getenv('ONEDRIVE_CLIENT_ID', '')
ONEDRIVE_CLIENT_SECRET = os.getenv('ONEDRIVE_CLIENT_SECRET', '')
ONEDRIVE_REDIRECT_URI = os.getenv('ONEDRIVE_REDIRECT_URI', 'http://localhost:5000/cloud/callback/onedrive')
ONEDRIVE_AUTH_URL = 'https://login.microsoftonline.com/common/oauth2/v2.0/authorize'
ONEDRIVE_TOKEN_URL = 'https://login.microsoftonline.com/common/oauth2/v2.0/token'
ONEDRIVE_API_BASE = 'https://graph.microsoft.com/v1.0'

# ============================================================================
# Exception Classes
# ============================================================================

class CloudStorageError(Exception):
    """Base exception for cloud storage operations"""
    pass

class OAuthError(CloudStorageError):
    """OAuth authentication error"""
    pass

class CloudAPIError(CloudStorageError):
    """Cloud API request error"""
    pass

class TokenExpiredError(CloudStorageError):
    """Access token expired"""
    pass

# ============================================================================
# OAuth Flow Functions - Task 21.1
# ============================================================================

def get_google_auth_url(state=None):
    """Generate Google Drive OAuth authorization URL"""
    params = {
        'client_id': GOOGLE_CLIENT_ID,
        'redirect_uri': GOOGLE_REDIRECT_URI,
        'response_type': 'code',
        'scope': 'https://www.googleapis.com/auth/drive.file https://www.googleapis.com/auth/userinfo.email',
        'access_type': 'offline',
        'prompt': 'consent'
    }
    
    if state:
        params['state'] = state
    
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

def get_dropbox_auth_url(state=None):
    """Generate Dropbox OAuth authorization URL"""
    params = {
        'client_id': DROPBOX_CLIENT_ID,
        'redirect_uri': DROPBOX_REDIRECT_URI,
        'response_type': 'code',
        'token_access_type': 'offline'
    }
    
    if state:
        params['state'] = state
    
    return f"{DROPBOX_AUTH_URL}?{urlencode(params)}"

def get_onedrive_auth_url(state=None):
    """Generate OneDrive OAuth authorization URL"""
    params = {
        'client_id': ONEDRIVE_CLIENT_ID,
        'redirect_uri': ONEDRIVE_REDIRECT_URI,
        'response_type': 'code',
        'scope': 'Files.ReadWrite offline_access User.Read'
    }
    
    if state:
        params['state'] = state
    
    return f"{ONEDRIVE_AUTH_URL}?{urlencode(params)}"

def exchange_google_code(code):
    """Exchange Google authorization code for access token"""
    data = {
        'code': code,
        'client_id': GOOGLE_CLIENT_ID,
        'client_secret': GOOGLE_CLIENT_SECRET,
        'redirect_uri': GOOGLE_REDIRECT_URI,
        'grant_type': 'authorization_code'
    }
    
    try:
        response = requests.post(GOOGLE_TOKEN_URL, data=data)
        response.raise_for_status()
        token_data = response.json()
        
        # Calculate token expiration
        expires_in = token_data.get('expires_in', 3600)
        expires_at = datetime.now() + timedelta(seconds=expires_in)
        
        # Get user info
        user_info = get_google_user_info(token_data['access_token'])
        
        return {
            'access_token': token_data['access_token'],
            'refresh_token': token_data.get('refresh_token'),
            'expires_at': expires_at,
            'account_email': user_info.get('email'),
            'account_name': user_info.get('name')
        }
    except requests.RequestException as e:
        raise OAuthError(f"Failed to exchange Google code: {str(e)}")

def exchange_dropbox_code(code):
    """Exchange Dropbox authorization code for access token"""
    data = {
        'code': code,
        'client_id': DROPBOX_CLIENT_ID,
        'client_secret': DROPBOX_CLIENT_SECRET,
        'redirect_uri': DROPBOX_REDIRECT_URI,
        'grant_type': 'authorization_code'
    }
    
    try:
        response = requests.post(DROPBOX_TOKEN_URL, data=data)
        response.raise_for_status()
        token_data = response.json()
        
        # Dropbox tokens don't expire by default with offline access
        # Get user info
        user_info = get_dropbox_user_info(token_data['access_token'])
        
        return {
            'access_token': token_data['access_token'],
            'refresh_token': token_data.get('refresh_token'),
            'expires_at': None,  # Dropbox tokens don't expire
            'account_email': user_info.get('email'),
            'account_name': user_info.get('name')
        }
    except requests.RequestException as e:
        raise OAuthError(f"Failed to exchange Dropbox code: {str(e)}")

def exchange_onedrive_code(code):
    """Exchange OneDrive authorization code for access token"""
    data = {
        'code': code,
        'client_id': ONEDRIVE_CLIENT_ID,
        'client_secret': ONEDRIVE_CLIENT_SECRET,
        'redirect_uri': ONEDRIVE_REDIRECT_URI,
        'grant_type': 'authorization_code'
    }
    
    try:
        response = requests.post(ONEDRIVE_TOKEN_URL, data=data)
        response.raise_for_status()
        token_data = response.json()
        
        # Calculate token expiration
        expires_in = token_data.get('expires_in', 3600)
        expires_at = datetime.now() + timedelta(seconds=expires_in)
        
        # Get user info
        user_info = get_onedrive_user_info(token_data['access_token'])
        
        return {
            'access_token': token_data['access_token'],
            'refresh_token': token_data.get('refresh_token'),
            'expires_at': expires_at,
            'account_email': user_info.get('email'),
            'account_name': user_info.get('name')
        }
    except requests.RequestException as e:
        raise OAuthError(f"Failed to exchange OneDrive code: {str(e)}")

def refresh_google_token(refresh_token):
    """Refresh Google access token"""
    data = {
        'refresh_token': refresh_token,
        'client_id': GOOGLE_CLIENT_ID,
        'client_secret': GOOGLE_CLIENT_SECRET,
        'grant_type': 'refresh_token'
    }
    
    try:
        response = requests.post(GOOGLE_TOKEN_URL, data=data)
        response.raise_for_status()
        token_data = response.json()
        
        expires_in = token_data.get('expires_in', 3600)
        expires_at = datetime.now() + timedelta(seconds=expires_in)
        
        return {
            'access_token': token_data['access_token'],
            'expires_at': expires_at
        }
    except requests.RequestException as e:
        raise OAuthError(f"Failed to refresh Google token: {str(e)}")

def refresh_onedrive_token(refresh_token):
    """Refresh OneDrive access token"""
    data = {
        'refresh_token': refresh_token,
        'client_id': ONEDRIVE_CLIENT_ID,
        'client_secret': ONEDRIVE_CLIENT_SECRET,
        'grant_type': 'refresh_token'
    }
    
    try:
        response = requests.post(ONEDRIVE_TOKEN_URL, data=data)
        response.raise_for_status()
        token_data = response.json()
        
        expires_in = token_data.get('expires_in', 3600)
        expires_at = datetime.now() + timedelta(seconds=expires_in)
        
        return {
            'access_token': token_data['access_token'],
            'refresh_token': token_data.get('refresh_token'),
            'expires_at': expires_at
        }
    except requests.RequestException as e:
        raise OAuthError(f"Failed to refresh OneDrive token: {str(e)}")

# ============================================================================
# User Info Functions
# ============================================================================

def get_google_user_info(access_token):
    """Get Google user information"""
    headers = {'Authorization': f'Bearer {access_token}'}
    
    try:
        response = requests.get('https://www.googleapis.com/oauth2/v2/userinfo', headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return {'email': None, 'name': None}

def get_dropbox_user_info(access_token):
    """Get Dropbox user information"""
    headers = {'Authorization': f'Bearer {access_token}'}
    
    try:
        response = requests.post(f'{DROPBOX_API_BASE}/users/get_current_account', headers=headers)
        response.raise_for_status()
        data = response.json()
        return {
            'email': data.get('email'),
            'name': data.get('name', {}).get('display_name')
        }
    except requests.RequestException:
        return {'email': None, 'name': None}

def get_onedrive_user_info(access_token):
    """Get OneDrive user information"""
    headers = {'Authorization': f'Bearer {access_token}'}
    
    try:
        response = requests.get(f'{ONEDRIVE_API_BASE}/me', headers=headers)
        response.raise_for_status()
        data = response.json()
        return {
            'email': data.get('mail') or data.get('userPrincipalName'),
            'name': data.get('displayName')
        }
    except requests.RequestException:
        return {'email': None, 'name': None}

# ============================================================================
# File Upload Functions - Task 21.2
# ============================================================================

def upload_to_google_drive(access_token, file_path, file_name, folder_id=None):
    """Upload file to Google Drive"""
    headers = {'Authorization': f'Bearer {access_token}'}
    
    # Prepare metadata
    metadata = {
        'name': file_name
    }
    
    if folder_id:
        metadata['parents'] = [folder_id]
    
    # Upload file
    files = {
        'data': ('metadata', json.dumps(metadata), 'application/json'),
        'file': (file_name, open(file_path, 'rb'))
    }
    
    try:
        response = requests.post(
            f'{GOOGLE_API_BASE}/files?uploadType=multipart',
            headers=headers,
            files=files
        )
        response.raise_for_status()
        file_data = response.json()
        
        # Generate shareable link
        file_id = file_data['id']
        link = f"https://drive.google.com/file/d/{file_id}/view"
        
        return {
            'file_id': file_id,
            'file_name': file_name,
            'link': link
        }
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to upload to Google Drive: {str(e)}")
    finally:
        files['file'][1].close()

def upload_to_dropbox(access_token, file_path, file_name, folder_path=''):
    """Upload file to Dropbox"""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/octet-stream',
        'Dropbox-API-Arg': json.dumps({
            'path': f'{folder_path}/{file_name}' if folder_path else f'/{file_name}',
            'mode': 'add',
            'autorename': True
        })
    }
    
    try:
        with open(file_path, 'rb') as f:
            response = requests.post(
                'https://content.dropboxapi.com/2/files/upload',
                headers=headers,
                data=f
            )
        response.raise_for_status()
        file_data = response.json()
        
        # Create shared link
        share_headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        share_data = {
            'path': file_data['path_display'],
            'settings': {'requested_visibility': 'public'}
        }
        
        share_response = requests.post(
            f'{DROPBOX_API_BASE}/sharing/create_shared_link_with_settings',
            headers=share_headers,
            json=share_data
        )
        
        link = None
        if share_response.status_code == 200:
            link = share_response.json().get('url')
        
        return {
            'file_id': file_data['id'],
            'file_name': file_data['name'],
            'link': link or file_data['path_display']
        }
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to upload to Dropbox: {str(e)}")

def upload_to_onedrive(access_token, file_path, file_name, folder_id=None):
    """Upload file to OneDrive"""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/octet-stream'
    }
    
    # Determine upload URL
    if folder_id:
        upload_url = f'{ONEDRIVE_API_BASE}/me/drive/items/{folder_id}:/{file_name}:/content'
    else:
        upload_url = f'{ONEDRIVE_API_BASE}/me/drive/root:/{file_name}:/content'
    
    try:
        with open(file_path, 'rb') as f:
            response = requests.put(upload_url, headers=headers, data=f)
        response.raise_for_status()
        file_data = response.json()
        
        # Get shareable link
        file_id = file_data['id']
        link = file_data.get('webUrl', f"https://onedrive.live.com/?cid={file_id}")
        
        return {
            'file_id': file_id,
            'file_name': file_data['name'],
            'link': link
        }
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to upload to OneDrive: {str(e)}")

# ============================================================================
# File Listing Functions - Task 21.3
# ============================================================================

def list_google_drive_files(access_token, folder_id=None, page_size=100):
    """List files from Google Drive"""
    headers = {'Authorization': f'Bearer {access_token}'}
    
    params = {
        'pageSize': page_size,
        'fields': 'files(id, name, mimeType, size, modifiedTime, webViewLink)'
    }
    
    if folder_id:
        params['q'] = f"'{folder_id}' in parents"
    
    try:
        response = requests.get(f'{GOOGLE_API_BASE}/files', headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        
        files = []
        for file in data.get('files', []):
            files.append({
                'id': file['id'],
                'name': file['name'],
                'mime_type': file.get('mimeType'),
                'size': int(file.get('size', 0)),
                'modified': file.get('modifiedTime'),
                'link': file.get('webViewLink')
            })
        
        return files
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to list Google Drive files: {str(e)}")

def list_dropbox_files(access_token, folder_path=''):
    """List files from Dropbox"""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    data = {
        'path': folder_path or '',
        'recursive': False,
        'include_media_info': False,
        'include_deleted': False
    }
    
    try:
        response = requests.post(
            f'{DROPBOX_API_BASE}/files/list_folder',
            headers=headers,
            json=data
        )
        response.raise_for_status()
        data = response.json()
        
        files = []
        for entry in data.get('entries', []):
            if entry['.tag'] == 'file':
                files.append({
                    'id': entry['id'],
                    'name': entry['name'],
                    'path': entry['path_display'],
                    'size': entry.get('size', 0),
                    'modified': entry.get('client_modified')
                })
        
        return files
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to list Dropbox files: {str(e)}")

def list_onedrive_files(access_token, folder_id=None):
    """List files from OneDrive"""
    headers = {'Authorization': f'Bearer {access_token}'}
    
    if folder_id:
        url = f'{ONEDRIVE_API_BASE}/me/drive/items/{folder_id}/children'
    else:
        url = f'{ONEDRIVE_API_BASE}/me/drive/root/children'
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        files = []
        for item in data.get('value', []):
            if 'file' in item:  # Only files, not folders
                files.append({
                    'id': item['id'],
                    'name': item['name'],
                    'size': item.get('size', 0),
                    'modified': item.get('lastModifiedDateTime'),
                    'link': item.get('webUrl')
                })
        
        return files
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to list OneDrive files: {str(e)}")

# ============================================================================
# File Download Functions - Task 21.3
# ============================================================================

def download_from_google_drive(access_token, file_id, destination_path):
    """Download file from Google Drive"""
    headers = {'Authorization': f'Bearer {access_token}'}
    
    try:
        response = requests.get(
            f'{GOOGLE_API_BASE}/files/{file_id}?alt=media',
            headers=headers,
            stream=True
        )
        response.raise_for_status()
        
        with open(destination_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return destination_path
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to download from Google Drive: {str(e)}")

def download_from_dropbox(access_token, file_path, destination_path):
    """Download file from Dropbox"""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Dropbox-API-Arg': json.dumps({'path': file_path})
    }
    
    try:
        response = requests.post(
            'https://content.dropboxapi.com/2/files/download',
            headers=headers,
            stream=True
        )
        response.raise_for_status()
        
        with open(destination_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return destination_path
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to download from Dropbox: {str(e)}")

def download_from_onedrive(access_token, file_id, destination_path):
    """Download file from OneDrive"""
    headers = {'Authorization': f'Bearer {access_token}'}
    
    try:
        # Get download URL
        response = requests.get(
            f'{ONEDRIVE_API_BASE}/me/drive/items/{file_id}',
            headers=headers
        )
        response.raise_for_status()
        download_url = response.json().get('@microsoft.graph.downloadUrl')
        
        if not download_url:
            raise CloudAPIError("No download URL available")
        
        # Download file
        download_response = requests.get(download_url, stream=True)
        download_response.raise_for_status()
        
        with open(destination_path, 'wb') as f:
            for chunk in download_response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return destination_path
    except requests.RequestException as e:
        raise CloudAPIError(f"Failed to download from OneDrive: {str(e)}")
