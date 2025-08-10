# main.py
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import List, Optional
import sqlite3
import bcrypt
import jwt
from datetime import datetime, timedelta
import os
from contextlib import contextmanager

# Configuration
SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Pydantic Models
class UserCreate(BaseModel):
    """Model for user registration data"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    """Model for user login data"""
    username: str
    password: str

class TodoCreate(BaseModel):
    """Model for creating a new todo"""
    task: str = Field(..., min_length=1, max_length=200)

class TodoUpdate(BaseModel):
    """Model for updating a todo"""
    task: Optional[str] = Field(None, min_length=1, max_length=200)
    completed: Optional[bool] = None

class Todo(BaseModel):
    """Model for todo response"""
    id: int
    user_id: int
    task: str
    completed: bool

class Token(BaseModel):
    """Model for JWT token response"""
    access_token: str
    token_type: str

# Database setup
@contextmanager
def get_db():
    """Context manager for database connections"""
    conn = sqlite3.connect("todo.db")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    """Initialize database tables"""
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                hashed_pw TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task TEXT NOT NULL,
                completed BOOLEAN NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        conn.commit()

# Security utilities
def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create a JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> dict:
    """Decode a JWT access token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Authentication dependency
security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Dependency to get current user from JWT token"""
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id: int = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user_id

# FastAPI app
app = FastAPI(title="Todo API", version="1.0.0")

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    init_db()

# Authentication endpoints
@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate):
    """
    Register a new user
    
    Args:
        user: User registration data
        
    Returns:
        Success message
        
    Raises:
        HTTPException: If username already exists
    """
    with get_db() as conn:
        try:
            conn.execute(
                "INSERT INTO users (username, hashed_pw) VALUES (?, ?)",
                (user.username, hash_password(user.password))
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered"
            )
    return {"message": "User created successfully"}

@app.post("/login", response_model=Token)
async def login(user: UserLogin):
    """
    Authenticate user and return JWT token
    
    Args:
        user: User login credentials
        
    Returns:
        JWT access token
        
    Raises:
        HTTPException: If credentials are invalid
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, hashed_pw FROM users WHERE username = ?", 
            (user.username,)
        ).fetchone()
        
        if not row or not verify_password(user.password, row["hashed_pw"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": row["id"]}, expires_delta=access_token_expires
        )
        return {"access_token": access_token, "token_type": "bearer"}

# Todo endpoints
@app.post("/todos", response_model=Todo, status_code=status.HTTP_201_CREATED)
async def create_todo(
    todo: TodoCreate, 
    user_id: int = Depends(get_current_user)
):
    """
    Create a new todo for the authenticated user
    
    Args:
        todo: Todo creation data
        user_id: Authenticated user ID (from JWT)
        
    Returns:
        Created todo object
    """
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO todos (user_id, task) VALUES (?, ?)",
            (user_id, todo.task)
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM todos WHERE id = ?", 
            (cursor.lastrowid,)
        ).fetchone()
        return Todo(
            id=row["id"],
            user_id=row["user_id"],
            task=row["task"],
            completed=bool(row["completed"])
        )

@app.get("/todos", response_model=List[Todo])
async def get_todos(user_id: int = Depends(get_current_user)):
    """
    Get all todos for the authenticated user
    
    Args:
        user_id: Authenticated user ID (from JWT)
        
    Returns:
        List of user's todos
    """
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM todos WHERE user_id = ?", 
            (user_id,)
        ).fetchall()
        return [
            Todo(
                id=row["id"],
                user_id=row["user_id"],
                task=row["task"],
                completed=bool(row["completed"])
            ) for row in rows
        ]

@app.get("/todos/{todo_id}", response_model=Todo)
async def get_todo(
    todo_id: int, 
    user_id: int = Depends(get_current_user)
):
    """
    Get a specific todo by ID for the authenticated user
    
    Args:
        todo_id: ID of the todo to retrieve
        user_id: Authenticated user ID (from JWT)
        
    Returns:
        Requested todo object
        
    Raises:
        HTTPException: If todo not found or doesn't belong to user
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM todos WHERE id = ? AND user_id = ?", 
            (todo_id, user_id)
        ).fetchone()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found"
            )
        return Todo(
            id=row["id"],
            user_id=row["user_id"],
            task=row["task"],
            completed=bool(row["completed"])
        )

@app.put("/todos/{todo_id}", response_model=Todo)
async def update_todo(
    todo_id: int, 
    todo_update: TodoUpdate,
    user_id: int = Depends(get_current_user)
):
    """
    Update a specific todo for the authenticated user
    
    Args:
        todo_id: ID of the todo to update
        todo_update: Updated todo data
        user_id: Authenticated user ID (from JWT)
        
    Returns:
        Updated todo object
        
    Raises:
        HTTPException: If todo not found or doesn't belong to user
    """
    # Build dynamic update query
    fields = []
    values = []
    if todo_update.task is not None:
        fields.append("task = ?")
        values.append(todo_update.task)
    if todo_update.completed is not None:
        fields.append("completed = ?")
        values.append(todo_update.completed)
    
    if not fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update"
        )
    
    values.extend([todo_id, user_id])
    
    with get_db() as conn:
        conn.execute(
            f"UPDATE todos SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
            values
        )
        conn.commit()
        
        if conn.total_changes == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found"
            )
        
        row = conn.execute(
            "SELECT * FROM todos WHERE id = ?", 
            (todo_id,)
        ).fetchone()
        return Todo(
            id=row["id"],
            user_id=row["user_id"],
            task=row["task"],
            completed=bool(row["completed"])
        )

@app.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(
    todo_id: int, 
    user_id: int = Depends(get_current_user)
):
    """
    Delete a specific todo for the authenticated user
    
    Args:
        todo_id: ID of the todo to delete
        user_id: Authenticated user ID (from JWT)
        
    Raises:
        HTTPException: If todo not found or doesn't belong to user
    """
    with get_db() as conn:
        conn.execute(
            "DELETE FROM todos WHERE id = ? AND user_id = ?", 
            (todo_id, user_id)
        )
        conn.commit()
        
        if conn.total_changes == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found"
            )

def main():
    """Run the FastAPI application"""
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

if __name__ == "__main__":
    main()