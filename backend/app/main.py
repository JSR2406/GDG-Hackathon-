from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from app.routers import users, items, barter, matches, lost_found, eco_credits
from app.database import engine, Base

# Create Tables on Startup (Essential for Vercel/Mock DB)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Eco-Sync Synthetic Barter Demo API",
    description="Synthetic campus barter workflow; no image provider, real accounts or physical trades",
    version="1.0.0"
)

# CORS middleware - allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def safe_validation_error(request, exc):
    # Do not echo submitted text, image metadata or other potentially sensitive input.
    return JSONResponse({"detail": "Invalid synthetic demo input; review allowed fields and consent."}, status_code=422)

@app.middleware("http")
async def bound_demo_request(request: Request, call_next):
    if request.method in ("POST", "PUT", "PATCH"):
        content_type = request.headers.get("content-type", "")
        content_length = request.headers.get("content-length")
        maximum = 2 * 1024 * 1024 + 16 * 1024 if content_type.startswith("multipart/form-data") else 32 * 1024
        if content_length is None:
            return JSONResponse({"detail": "Content-Length required for demo input"}, status_code=411)
        try:
            length = int(content_length)
        except ValueError:
            return JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)
        if length < 0 or length > maximum:
            return JSONResponse({"detail": "Demo request exceeds size limit"}, status_code=413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response

# Include routers
app.include_router(users.router, prefix="/api/v1")
app.include_router(items.router, prefix="/api/v1")
app.include_router(barter.router, prefix="/api/v1")
app.include_router(matches.router, prefix="/api/v1")
app.include_router(lost_found.router, prefix="/api/v1")
app.include_router(eco_credits.router, prefix="/api/v1")

@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "🌍 Eco-Sync MVP",
        "status": "demo_only",
        "image_provider": "disabled",
        "docs": "/docs",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "eco-sync-api"}
