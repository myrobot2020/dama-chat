from fastapi import FastAPI
from .routes import query, items, conversations
from .settings import settings

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.BUILD_ID,
    description="Refactored modular damachat API"
)

# Include Routers
app.include_router(query.router, prefix="/api", tags=["RAG"])
# app.include_router(items.router, prefix="/api", tags=["Data"])
# app.include_router(conversations.router, prefix="/api", tags=["History"])

@app.get("/health")
def health_check():
    return {"status": "ok", "build": settings.BUILD_ID}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
