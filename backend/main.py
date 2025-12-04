#!/usr/bin/env python3
"""
WordPress Command Center - Main FastAPI Application
Multi-site WordPress management, security, and analytics platform
"""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
import uvicorn
from dotenv import load_dotenv

# Import our modules
from api.sites import router as sites_router
from api.security import router as security_router
from api.analytics import router as analytics_router
from api.auth import router as auth_router
from services.database import init_db, get_db
from services.wordpress_client import WordPressClient
from services.security_scanner import SecurityScanner
from services.analytics_processor import AnalyticsProcessor

# Load environment variables
load_dotenv()

# Security
security = HTTPBearer()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("🚀 Starting WordPress Command Center...")
    await init_db()
    print("✅ Database initialized")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down WordPress Command Center...")

# Create FastAPI app
app = FastAPI(
    title="WordPress Command Center",
    description="Multi-site WordPress management, security, and analytics platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(sites_router, prefix="/api/sites", tags=["Site Management"])
app.include_router(security_router, prefix="/api/security", tags=["Security"])
app.include_router(analytics_router, prefix="/api/analytics", tags=["Analytics"])

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "WordPress Command Center API",
        "version": "1.0.0",
        "docs": "/api/docs"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint for Docker"""
    return {
        "status": "healthy",
        "service": "wordpress-command-center",
        "version": "1.0.0"
    }

@app.get("/api/dashboard/summary")
async def dashboard_summary(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db = Depends(get_db)
):
    """Get dashboard summary statistics"""
    try:
        # This would normally verify the JWT token
        # For demo purposes, we'll return mock data
        
        return {
            "total_sites": 12,
            "active_sites": 11,
            "sites_with_issues": 2,
            "total_uptime": 99.2,
            "security_alerts": 3,
            "pending_updates": 8,
            "backup_status": "healthy",
            "performance_score": 87.5,
            "recent_activities": [
                {
                    "id": 1,
                    "site": "client-website.com",
                    "action": "Security scan completed",
                    "status": "success",
                    "timestamp": "2024-01-15T10:30:00Z"
                },
                {
                    "id": 2,
                    "site": "another-site.com", 
                    "action": "Plugin updated",
                    "status": "success",
                    "timestamp": "2024-01-15T09:15:00Z"
                },
                {
                    "id": 3,
                    "site": "problem-site.com",
                    "action": "Malware detected",
                    "status": "warning",
                    "timestamp": "2024-01-15T08:45:00Z"
                }
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/sites/{site_id}/scan")
async def trigger_security_scan(
    site_id: int,
    background_tasks: BackgroundTasks,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db = Depends(get_db)
):
    """Trigger security scan for a specific site"""
    try:
        # Add background task for security scanning
        background_tasks.add_task(run_security_scan, site_id)
        
        return {
            "message": f"Security scan initiated for site {site_id}",
            "scan_id": f"scan_{site_id}_{int(time.time())}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def run_security_scan(site_id: int):
    """Background task to run security scan"""
    try:
        scanner = SecurityScanner()
        # This would perform actual security scanning
        print(f"Running security scan for site {site_id}")
        # Simulate scan time
        import asyncio
        await asyncio.sleep(30)
        print(f"Security scan completed for site {site_id}")
    except Exception as e:
        print(f"Security scan failed for site {site_id}: {e}")

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.detail,
            "status_code": exc.status_code
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler"""
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "message": "Internal server error",
            "status_code": 500
        }
    )

if __name__ == "__main__":
    # For development
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )