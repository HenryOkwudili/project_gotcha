import os

# Settings are read at import time; give tests a fake project before app imports.
os.environ.setdefault("SUPABASE_URL", "https://test-project.supabase.co")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test-service-key")
os.environ.setdefault("ALLOWED_ORIGINS", "http://localhost:3000")
