
from backend.agent import conversation_contents
from backend.app.database import Base, engine
from backend.app import models

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")
contents = conversation_contents
