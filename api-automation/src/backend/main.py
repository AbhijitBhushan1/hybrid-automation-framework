
import os
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request, status,Depends
from pydantic import BaseModel, EmailStr, Field

from api_framework.database.database_manager import DatabaseManager
from api_framework.kafka.kafka_config import KafkaConfig
from api_framework.kafka.kafka_producer import KafkaProducer


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    age: int | None = None


class CreateUserRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    age: int | None = Field(default=None, ge=0)


def initialize_database(database: DatabaseManager) -> None:
    database.execute_write(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(255) NOT NULL UNIQUE,
            age INTEGER
        )
        """
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    database = DatabaseManager()
    initialize_database(database)

    app.state.database = database
    app.state.kafka_producer = None

    kafka_enabled = os.getenv("KAFKA_ENABLED", "false").lower() == "true"

    if kafka_enabled:
        kafka_config = KafkaConfig(
            bootstrap_servers=os.getenv(
                "KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"
            ),
            consumer_group="sample-backend-producer",
            connection_timeout=10,
            event_timeout=30,
            poll_timeout=30,
        )

        app.state.kafka_producer = KafkaProducer(kafka_config)

    yield

    database.close()


app = FastAPI(
    title="Automation Framework Backend",
    description="Sample backend for API and database integration testing",
    version="1.0.0",
    lifespan=lifespan,
)

def get_database(request:Request):
    return request.app.state.database


@app.get("/health")
def health_check(request: Request):
    database = request.app.state.database

    if not database.is_available():
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        )

    return {
        "status": "healthy",
        "database": "connected",
    }


@app.get("/users", response_model=list[UserResponse])
def get_users(database: DatabaseManager = Depends(get_database)):
    users = database.fetch_all(
        """
        SELECT id, name, email, age
        FROM users
        ORDER BY id
        """
    )

    return users


@app.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int, database: DatabaseManager = Depends(get_database)):

    users = database.fetch_all(
        """
        SELECT id, name, email, age
        FROM users
        WHERE id = :user_id
        """,
        {"user_id": user_id},
    )

    if not users:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return users[0]


@app.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    user_request: CreateUserRequest,
    request: Request,
    database: DatabaseManager = Depends(get_database),
):

    try:
        rows_affected = database.execute_write(
            """
            INSERT INTO users (name, email, age)
            VALUES (:name, :email, :age)
            """,
            {
                "name": user_request.name,
                "email": str(user_request.email),
                "age": user_request.age,
            },
        )

        if rows_affected != 1:
            raise HTTPException(
                status_code=500,
                detail="User creation failed",
            )

        created_users = database.fetch_all(
            """
            SELECT id, name, email, age
            FROM users
            WHERE email = :email
            """,
            {"email": str(user_request.email)},
        )

        if not created_users:
            raise HTTPException(
                status_code=500,
                detail="Created user could not be retrieved",
            )

        created_user = created_users[0]

    except HTTPException:
        raise

    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(
                status_code=409,
                detail="A user with this email already exists",
            ) from exc

        raise HTTPException(
            status_code=500,
            detail="Database operation failed",
        ) from exc

    correlation_id = request.headers.get(
        "X-Correlation-ID",
        str(uuid.uuid4()),
    )

    kafka_producer = request.app.state.kafka_producer

    if kafka_producer:
        event: dict[str, Any] = {
            "event_type": "UserCreated",
            "correlation_id": correlation_id,
            "data": created_user,
        }

        topic = os.getenv(
            "KAFKA_USERS_TOPIC",
            "sample-users-events",
        )

        kafka_producer.publish(
            topic=topic,
            payload=event,
            key=str(created_user["id"]),
        )

    return created_user
