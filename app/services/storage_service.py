"""
AI CFO - Storage Service Abstraction

Supports local and S3 storage backends.
MVP uses local storage, S3 ready for production.
"""
import os
import uuid
import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO

from app.config import get_settings

settings = get_settings()


class StorageService(ABC):
    """Abstract base class for storage."""
    
    @abstractmethod
    async def upload(self, file: BinaryIO, filename: str, folder: str = "") -> str:
        """Upload a file and return its URL/path."""
        pass
    
    @abstractmethod
    async def download(self, file_path: str) -> bytes:
        """Download a file and return its contents."""
        pass
    
    @abstractmethod
    async def delete(self, file_path: str) -> bool:
        """Delete a file."""
        pass
    
    @abstractmethod
    async def exists(self, file_path: str) -> bool:
        """Check if a file exists."""
        pass


class LocalStorage(StorageService):
    """Local filesystem storage implementation."""
    
    def __init__(self, base_dir: str = None):
        self.base_dir = Path(base_dir or settings.upload_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
    
    async def upload(self, file: BinaryIO, filename: str, folder: str = "") -> str:
        """Upload file to local storage."""
        # Generate unique filename
        ext = Path(filename).suffix
        unique_name = f"{uuid.uuid4()}{ext}"
        
        # Create folder if needed
        target_dir = self.base_dir / folder
        target_dir.mkdir(parents=True, exist_ok=True)
        
        # Save file
        target_path = target_dir / unique_name
        with open(target_path, "wb") as f:
            # Handle both async and sync file objects
            content = file.read()
            f.write(content)
        
        # Return relative path
        return str(target_path.relative_to(self.base_dir))
    
    async def download(self, file_path: str) -> bytes:
        """Download file from local storage."""
        full_path = self.base_dir / file_path
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        with open(full_path, "rb") as f:
            return f.read()
    
    async def delete(self, file_path: str) -> bool:
        """Delete file from local storage."""
        full_path = self.base_dir / file_path
        if full_path.exists():
            os.remove(full_path)
            return True
        return False
    
    async def exists(self, file_path: str) -> bool:
        """Check if file exists in local storage."""
        full_path = self.base_dir / file_path
        return full_path.exists()
    
    def get_full_path(self, file_path: str) -> Path:
        """Get full filesystem path."""
        return self.base_dir / file_path


class S3Storage(StorageService):
    """
    AWS S3 storage implementation.
    
    TODO: Implement when moving to production.
    Requires: boto3, AWS credentials
    """
    
    def __init__(self, bucket: str = None, region: str = None):
        self.bucket = bucket or settings.s3_bucket
        self.region = region or settings.s3_region
        # TODO: Initialize boto3 client
        # self.client = boto3.client('s3', region_name=self.region)
    
    async def upload(self, file: BinaryIO, filename: str, folder: str = "") -> str:
        """Upload file to S3."""
        raise NotImplementedError("S3 storage not yet implemented")
    
    async def download(self, file_path: str) -> bytes:
        """Download file from S3."""
        raise NotImplementedError("S3 storage not yet implemented")
    
    async def delete(self, file_path: str) -> bool:
        """Delete file from S3."""
        raise NotImplementedError("S3 storage not yet implemented")
    
    async def exists(self, file_path: str) -> bool:
        """Check if file exists in S3."""
        raise NotImplementedError("S3 storage not yet implemented")


def get_storage_service() -> StorageService:
    """Get storage service based on configuration."""
    if settings.storage_backend == "s3":
        return S3Storage()
    return LocalStorage()
